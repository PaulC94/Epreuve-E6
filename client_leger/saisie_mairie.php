<?php
require_once 'config.php';
exigerConnexion();

$pdo = getConnexion();
$erreur = '';
$id_utilisateur = $_SESSION['id_utilisateur'];
$id_commune = intval($_GET['id'] ?? $_POST['id_commune'] ?? 0);

if ($id_commune === 0) {
    header('Location: index.php');
    exit;
}

// ---------------------------------------------------------------
// VERROU ANTI-CONCURRENCE
// ---------------------------------------------------------------
$pdo->beginTransaction();
try {
    $stmt = $pdo->prepare("SELECT * FROM communes WHERE id_commune = :id FOR UPDATE");
    $stmt->execute([':id' => $id_commune]);
    $commune = $stmt->fetch();

    if (!$commune) {
        $pdo->rollBack();
        header('Location: index.php');
        exit;
    }

    if (in_array($commune['statut_traitement'], ['saisie', 'validee'])) {
        $pdo->rollBack();
        $erreur = "Cette commune a deja ete saisie ou validee. Impossible de la modifier.";
    } elseif (
        $commune['statut_traitement'] === 'en_cours'
        && $commune['id_utilisateur_lock'] != $id_utilisateur
        && $commune['date_lock'] > date('Y-m-d H:i:s', strtotime('-' . LOCK_TIMEOUT . ' minutes'))
    ) {
        $pdo->rollBack();
        $erreur = "Cette commune est en cours de saisie par un autre poste. Reessayez plus tard.";
    } else {
        $stmt = $pdo->prepare("UPDATE communes SET statut_traitement = 'en_cours',
                               id_utilisateur_lock = :uid, date_lock = NOW()
                               WHERE id_commune = :id");
        $stmt->execute([':uid' => $id_utilisateur, ':id' => $id_commune]);
        $pdo->commit();
    }
} catch (Exception $e) {
    $pdo->rollBack();
    $erreur = "Erreur technique : " . $e->getMessage();
}

// ---------------------------------------------------------------
// TRAITEMENT DU FORMULAIRE
// ---------------------------------------------------------------
$succes = false;
if ($_SERVER['REQUEST_METHOD'] === 'POST' && $erreur === '') {
    $mandat_annee = intval($_POST['mandat_annee'] ?? 0);

    if ($mandat_annee < 2026) {
        $erreur = "L'annee du mandat doit etre 2026 ou ulterieure. Vous ne pouvez pas saisir des elus d'un ancien mandat.";
    } else {
        // Collecter les elus
        $elus = [];
        $i = 0;
        while (isset($_POST["nom_$i"])) {
            $nom = trim($_POST["nom_$i"]);
            $prenom = trim($_POST["prenom_$i"]);
            if ($nom !== '' && $prenom !== '') {
                $elus[] = [
                    'civilite'  => $_POST["civilite_$i"],
                    'nom'       => $nom,
                    'prenom'    => $prenom,
                    'fonction'  => $_POST["fonction_$i"],
                    'email'     => trim($_POST["email_$i"] ?? ''),
                    'telephone' => trim($_POST["telephone_$i"] ?? ''),
                ];
            }
            $i++;
        }

        if (empty($elus)) {
            $erreur = "Vous devez saisir au moins un elu (le maire).";
        } else {
            $a_un_maire = false;
            foreach ($elus as $e) {
                if ($e['fonction'] === 'Maire') {
                    $a_un_maire = true;
                }
            }
            if (!$a_un_maire) {
                $erreur = "Le maire est obligatoire. Verifiez que le premier elu a bien la fonction 'Maire'.";
            }
        }

        if ($erreur === '') {
            try {
                $pdo->beginTransaction();

                $stmt = $pdo->prepare("INSERT INTO elus
                    (id_commune, civilite, nom, prenom, fonction, email, telephone, mandat_annee, saisi_par)
                    VALUES (:commune, :civ, :nom, :prenom, :fonction, :email, :tel, :mandat, :uid)");

                foreach ($elus as $e) {
                    $stmt->execute([
                        ':commune'  => $id_commune,
                        ':civ'      => $e['civilite'],
                        ':nom'      => $e['nom'],
                        ':prenom'   => $e['prenom'],
                        ':fonction' => $e['fonction'],
                        ':email'    => $e['email'] ?: null,
                        ':tel'      => $e['telephone'] ?: null,
                        ':mandat'   => $mandat_annee,
                        ':uid'      => $id_utilisateur,
                    ]);
                }

                $stmt = $pdo->prepare("UPDATE communes
                    SET statut_traitement = 'saisie', date_derniere_modif = NOW(),
                        id_utilisateur_lock = NULL, date_lock = NULL
                    WHERE id_commune = :id");
                $stmt->execute([':id' => $id_commune]);

                $stmt = $pdo->prepare("INSERT INTO journal_activite
                    (id_utilisateur, action, table_cible, id_enregistrement, details)
                    VALUES (:uid, 'saisie_elus', 'communes', :id, :det)");
                $stmt->execute([
                    ':uid' => $id_utilisateur,
                    ':id'  => $id_commune,
                    ':det' => count($elus) . ' elu(s) pour ' . $commune['nom_commune']
                             . ' - par ' . $_SESSION['nom_complet'],
                ]);

                $pdo->commit();
                header('Location: index.php?succes=1');
                exit;
            } catch (Exception $e) {
                $pdo->rollBack();
                $erreur = "Erreur lors de l'enregistrement : " . $e->getMessage();
            }
        }
    }
}
?>
<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Saisie - <?= htmlspecialchars($commune['nom_commune'] ?? 'Commune') ?> | LAcarel</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css" rel="stylesheet">
    <style>
        .elu-block { border-left: 4px solid #0d6efd; }
        .elu-block.maire { border-left-color: #dc3545; }
        .mandat-alert {
            border: 2px solid #ffc107;
            background: #fff8e1;
        }
    </style>
</head>
<body class="bg-light">

    <!-- NAVBAR -->
    <nav class="navbar navbar-dark" style="background: linear-gradient(135deg, #1a237e, #283593);">
        <div class="container">
            <a class="navbar-brand fw-bold" href="index.php">
                <i class="bi bi-building"></i> LAcarel &mdash; Espace Saisie 2026
            </a>
            <div class="d-flex align-items-center gap-3">
                <span class="badge bg-warning text-dark">
                    <i class="bi bi-calendar-check"></i> Mandat 2026-2032
                </span>
                <span class="text-white-50 small d-none d-md-inline">
                    <i class="bi bi-person-fill"></i> <?= htmlspecialchars($_SESSION['nom_complet']) ?>
                </span>
            </div>
        </div>
    </nav>

    <div class="container py-4" style="max-width: 900px;">

        <!-- RETOUR -->
        <a href="index.php" class="btn btn-outline-secondary btn-sm mb-3">
            <i class="bi bi-arrow-left"></i> Retour au tableau de bord
        </a>

        <?php if ($erreur): ?>
            <!-- ERREUR BLOQUANTE -->
            <div class="alert alert-danger d-flex align-items-start" role="alert">
                <i class="bi bi-exclamation-octagon-fill me-3 fs-4"></i>
                <div>
                    <h6 class="alert-heading mb-1">Saisie impossible</h6>
                    <?= htmlspecialchars($erreur) ?>
                </div>
            </div>
        <?php else: ?>

            <!-- INFOS COMMUNE -->
            <div class="card shadow-sm mb-4">
                <div class="card-body">
                    <div class="d-flex justify-content-between align-items-start">
                        <div>
                            <h3 class="mb-1">
                                <i class="bi bi-geo-alt-fill text-primary"></i>
                                <?= htmlspecialchars($commune['nom_commune']) ?>
                            </h3>
                            <div class="text-muted">
                                <span class="me-3"><i class="bi bi-hash"></i> INSEE : <?= htmlspecialchars($commune['code_insee']) ?></span>
                                <span class="me-3"><i class="bi bi-mailbox"></i> <?= htmlspecialchars($commune['code_postal']) ?></span>
                                <span class="me-3"><i class="bi bi-map"></i> Dept. <?= htmlspecialchars($commune['departement']) ?></span>
                                <?php if ($commune['population']): ?>
                                    <span><i class="bi bi-people"></i> <?= number_format($commune['population'], 0, ',', ' ') ?> hab.</span>
                                <?php endif; ?>
                            </div>
                        </div>
                        <span class="badge bg-warning text-dark fs-6">
                            <i class="bi bi-lock-fill"></i> Verrouillee
                        </span>
                    </div>
                </div>
            </div>

            <!-- RAPPEL MANDAT -->
            <div class="mandat-alert rounded-3 p-3 mb-4 d-flex align-items-center">
                <i class="bi bi-exclamation-triangle-fill text-warning fs-4 me-3"></i>
                <div>
                    <strong>Rappel :</strong> Vous devez saisir <u>uniquement</u> les elus du mandat <strong>2026-2032</strong>
                    issus des dernieres elections municipales. Toute donnee provenant d'un document anterieur a 2026 sera refusee.
                </div>
            </div>

            <form method="POST" id="formSaisie">
                <input type="hidden" name="id_commune" value="<?= $id_commune ?>">

                <!-- ANNEE DU MANDAT -->
                <div class="card shadow-sm mb-4">
                    <div class="card-header bg-warning bg-opacity-25">
                        <h6 class="mb-0"><i class="bi bi-calendar-event"></i> Annee du document source</h6>
                    </div>
                    <div class="card-body">
                        <div class="row align-items-center">
                            <div class="col-auto">
                                <input type="number" class="form-control form-control-lg text-center fw-bold"
                                       name="mandat_annee" min="2026" max="2032"
                                       value="<?= htmlspecialchars($_POST['mandat_annee'] ?? '2026') ?>"
                                       required style="width: 120px;">
                            </div>
                            <div class="col">
                                <span class="text-muted">Annee minimum acceptee : <strong>2026</strong>. Le systeme refusera toute valeur inferieure.</span>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- ELUS -->
                <div id="elus-container">

                    <!-- ELU 0 : MAIRE (obligatoire) -->
                    <div class="card shadow-sm mb-3 elu-block maire" id="elu_0">
                        <div class="card-header bg-danger bg-opacity-10 d-flex justify-content-between align-items-center">
                            <h6 class="mb-0"><i class="bi bi-star-fill text-danger"></i> Maire <span class="text-danger">(obligatoire)</span></h6>
                        </div>
                        <div class="card-body">
                            <div class="row g-3">
                                <div class="col-md-2">
                                    <label class="form-label small">Civilite</label>
                                    <select class="form-select" name="civilite_0" required>
                                        <option value="M.">M.</option>
                                        <option value="Mme">Mme</option>
                                    </select>
                                </div>
                                <div class="col-md-4">
                                    <label class="form-label small">Nom <span class="text-danger">*</span></label>
                                    <input type="text" class="form-control" name="nom_0" required
                                           placeholder="Nom de famille"
                                           value="<?= htmlspecialchars($_POST['nom_0'] ?? '') ?>">
                                </div>
                                <div class="col-md-4">
                                    <label class="form-label small">Prenom <span class="text-danger">*</span></label>
                                    <input type="text" class="form-control" name="prenom_0" required
                                           placeholder="Prenom"
                                           value="<?= htmlspecialchars($_POST['prenom_0'] ?? '') ?>">
                                </div>
                                <div class="col-md-2">
                                    <label class="form-label small">Fonction</label>
                                    <select class="form-select" name="fonction_0" required>
                                        <option value="Maire" selected>Maire</option>
                                        <option value="Adjoint">Adjoint</option>
                                        <option value="Conseiller">Conseiller</option>
                                    </select>
                                </div>
                                <div class="col-md-6">
                                    <label class="form-label small">Email</label>
                                    <input type="email" class="form-control" name="email_0"
                                           placeholder="maire@commune.fr"
                                           value="<?= htmlspecialchars($_POST['email_0'] ?? '') ?>">
                                </div>
                                <div class="col-md-6">
                                    <label class="form-label small">Telephone</label>
                                    <input type="tel" class="form-control" name="telephone_0"
                                           placeholder="01 23 45 67 89"
                                           value="<?= htmlspecialchars($_POST['telephone_0'] ?? '') ?>">
                                </div>
                            </div>
                        </div>
                    </div>

                    <!-- ELU 1 : ADJOINT 1 -->
                    <div class="card shadow-sm mb-3 elu-block" id="elu_1">
                        <div class="card-header bg-primary bg-opacity-10 d-flex justify-content-between align-items-center">
                            <h6 class="mb-0"><i class="bi bi-person-fill"></i> Adjoint n&deg;1</h6>
                        </div>
                        <div class="card-body">
                            <div class="row g-3">
                                <div class="col-md-2">
                                    <label class="form-label small">Civilite</label>
                                    <select class="form-select" name="civilite_1">
                                        <option value="M.">M.</option>
                                        <option value="Mme">Mme</option>
                                    </select>
                                </div>
                                <div class="col-md-4">
                                    <label class="form-label small">Nom</label>
                                    <input type="text" class="form-control" name="nom_1" placeholder="Nom de famille"
                                           value="<?= htmlspecialchars($_POST['nom_1'] ?? '') ?>">
                                </div>
                                <div class="col-md-4">
                                    <label class="form-label small">Prenom</label>
                                    <input type="text" class="form-control" name="prenom_1" placeholder="Prenom"
                                           value="<?= htmlspecialchars($_POST['prenom_1'] ?? '') ?>">
                                </div>
                                <div class="col-md-2">
                                    <label class="form-label small">Fonction</label>
                                    <select class="form-select" name="fonction_1">
                                        <option value="Adjoint" selected>Adjoint</option>
                                        <option value="Maire">Maire</option>
                                        <option value="Conseiller">Conseiller</option>
                                    </select>
                                </div>
                                <div class="col-md-6">
                                    <label class="form-label small">Email</label>
                                    <input type="email" class="form-control" name="email_1" placeholder="adjoint@commune.fr"
                                           value="<?= htmlspecialchars($_POST['email_1'] ?? '') ?>">
                                </div>
                                <div class="col-md-6">
                                    <label class="form-label small">Telephone</label>
                                    <input type="tel" class="form-control" name="telephone_1" placeholder="01 23 45 67 89"
                                           value="<?= htmlspecialchars($_POST['telephone_1'] ?? '') ?>">
                                </div>
                            </div>
                        </div>
                    </div>

                    <!-- ELU 2 : ADJOINT 2 -->
                    <div class="card shadow-sm mb-3 elu-block" id="elu_2">
                        <div class="card-header bg-primary bg-opacity-10 d-flex justify-content-between align-items-center">
                            <h6 class="mb-0"><i class="bi bi-person-fill"></i> Adjoint n&deg;2</h6>
                            <button type="button" class="btn btn-sm btn-outline-danger" onclick="retirerElu(2)">
                                <i class="bi bi-trash"></i>
                            </button>
                        </div>
                        <div class="card-body">
                            <div class="row g-3">
                                <div class="col-md-2">
                                    <label class="form-label small">Civilite</label>
                                    <select class="form-select" name="civilite_2">
                                        <option value="M.">M.</option>
                                        <option value="Mme">Mme</option>
                                    </select>
                                </div>
                                <div class="col-md-4">
                                    <label class="form-label small">Nom</label>
                                    <input type="text" class="form-control" name="nom_2" placeholder="Nom de famille"
                                           value="<?= htmlspecialchars($_POST['nom_2'] ?? '') ?>">
                                </div>
                                <div class="col-md-4">
                                    <label class="form-label small">Prenom</label>
                                    <input type="text" class="form-control" name="prenom_2" placeholder="Prenom"
                                           value="<?= htmlspecialchars($_POST['prenom_2'] ?? '') ?>">
                                </div>
                                <div class="col-md-2">
                                    <label class="form-label small">Fonction</label>
                                    <select class="form-select" name="fonction_2">
                                        <option value="Adjoint" selected>Adjoint</option>
                                        <option value="Maire">Maire</option>
                                        <option value="Conseiller">Conseiller</option>
                                    </select>
                                </div>
                                <div class="col-md-6">
                                    <label class="form-label small">Email</label>
                                    <input type="email" class="form-control" name="email_2" placeholder="adjoint@commune.fr"
                                           value="<?= htmlspecialchars($_POST['email_2'] ?? '') ?>">
                                </div>
                                <div class="col-md-6">
                                    <label class="form-label small">Telephone</label>
                                    <input type="tel" class="form-control" name="telephone_2" placeholder="01 23 45 67 89"
                                           value="<?= htmlspecialchars($_POST['telephone_2'] ?? '') ?>">
                                </div>
                            </div>
                        </div>
                    </div>

                </div><!-- /elus-container -->

                <!-- BOUTON AJOUTER -->
                <button type="button" class="btn btn-outline-primary w-100 mb-4 py-2" onclick="ajouterElu()">
                    <i class="bi bi-plus-circle"></i> Ajouter un elu (conseiller, adjoint...)
                </button>

                <!-- ACTIONS -->
                <div class="d-flex gap-3">
                    <button type="submit" class="btn btn-success btn-lg flex-fill">
                        <i class="bi bi-check-lg"></i> Enregistrer la saisie
                    </button>
                    <a href="liberer.php?id=<?= $id_commune ?>" class="btn btn-outline-secondary btn-lg">
                        <i class="bi bi-x-lg"></i> Annuler
                    </a>
                </div>
            </form>

        <?php endif; ?>
    </div><!-- /container -->

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
    <script>
    let compteur = 3;

    function ajouterElu() {
        const n = compteur++;
        const html = `
        <div class="card shadow-sm mb-3 elu-block" id="elu_${n}">
            <div class="card-header bg-primary bg-opacity-10 d-flex justify-content-between align-items-center">
                <h6 class="mb-0"><i class="bi bi-person-fill"></i> Elu supplementaire</h6>
                <button type="button" class="btn btn-sm btn-outline-danger" onclick="retirerElu(${n})">
                    <i class="bi bi-trash"></i>
                </button>
            </div>
            <div class="card-body">
                <div class="row g-3">
                    <div class="col-md-2">
                        <label class="form-label small">Civilite</label>
                        <select class="form-select" name="civilite_${n}">
                            <option value="M.">M.</option>
                            <option value="Mme">Mme</option>
                        </select>
                    </div>
                    <div class="col-md-4">
                        <label class="form-label small">Nom</label>
                        <input type="text" class="form-control" name="nom_${n}" placeholder="Nom de famille">
                    </div>
                    <div class="col-md-4">
                        <label class="form-label small">Prenom</label>
                        <input type="text" class="form-control" name="prenom_${n}" placeholder="Prenom">
                    </div>
                    <div class="col-md-2">
                        <label class="form-label small">Fonction</label>
                        <select class="form-select" name="fonction_${n}">
                            <option value="Conseiller" selected>Conseiller</option>
                            <option value="Adjoint">Adjoint</option>
                            <option value="Maire">Maire</option>
                        </select>
                    </div>
                    <div class="col-md-6">
                        <label class="form-label small">Email</label>
                        <input type="email" class="form-control" name="email_${n}" placeholder="elu@commune.fr">
                    </div>
                    <div class="col-md-6">
                        <label class="form-label small">Telephone</label>
                        <input type="tel" class="form-control" name="telephone_${n}" placeholder="01 23 45 67 89">
                    </div>
                </div>
            </div>
        </div>`;
        document.getElementById('elus-container').insertAdjacentHTML('beforeend', html);
    }

    function retirerElu(n) {
        const el = document.getElementById('elu_' + n);
        if (el) el.remove();
    }
    </script>
</body>
</html>
