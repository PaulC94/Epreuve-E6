<?php
require_once 'config.php';

$erreur = '';

// Si deja connecte, rediriger
if (isset($_SESSION['id_utilisateur'])) {
    header('Location: index.php');
    exit;
}

$pdo = getConnexion();

// Charger la liste des utilisateurs de saisie
$utilisateurs = $pdo->query("SELECT id_utilisateur, login, nom, prenom FROM utilisateurs WHERE role = 'saisie' AND actif = 1 ORDER BY login")->fetchAll();

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $id_choisi = intval($_POST['id_utilisateur'] ?? 0);
    $nom_complet = trim($_POST['nom_complet'] ?? '');

    if ($id_choisi === 0) {
        $erreur = "Veuillez selectionner votre poste de travail.";
    } elseif ($nom_complet === '') {
        $erreur = "Veuillez saisir votre nom complet pour la tracabilite.";
    } else {
        // Verifier que le poste existe
        $stmt = $pdo->prepare("SELECT * FROM utilisateurs WHERE id_utilisateur = :id AND role = 'saisie' AND actif = 1");
        $stmt->execute([':id' => $id_choisi]);
        $user = $stmt->fetch();

        if (!$user) {
            $erreur = "Poste de travail invalide.";
        } else {
            $_SESSION['id_utilisateur'] = $user['id_utilisateur'];
            $_SESSION['login'] = $user['login'];
            $_SESSION['nom_complet'] = $nom_complet;
            header('Location: index.php');
            exit;
        }
    }
}
?>
<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Connexion - LAcarel Prospection</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css" rel="stylesheet">
    <style>
        body {
            background: linear-gradient(135deg, #0d1b4a 0%, #1b3a7b 50%, #2a5298 100%);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .login-card {
            max-width: 480px;
            width: 100%;
            border: none;
            border-radius: 16px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
        }
        .login-header {
            background: linear-gradient(135deg, #1a237e, #283593);
            border-radius: 16px 16px 0 0;
            padding: 30px;
            text-align: center;
            color: white;
        }
        .login-header h1 { font-size: 1.5em; margin-bottom: 5px; }
        .mandat-badge {
            display: inline-block;
            background: #ffab00;
            color: #333;
            padding: 4px 14px;
            border-radius: 20px;
            font-weight: 600;
            font-size: 0.85em;
        }
    </style>
</head>
<body>
    <div class="card login-card">
        <div class="login-header">
            <h1><i class="bi bi-building"></i> LAcarel</h1>
            <p class="mb-2 opacity-75">Espace Saisie - Muni-Prospection</p>
            <span class="mandat-badge"><i class="bi bi-calendar-check"></i> Mandat 2026 - 2032</span>
        </div>
        <div class="card-body p-4">

            <?php if ($erreur): ?>
                <div class="alert alert-danger d-flex align-items-center" role="alert">
                    <i class="bi bi-exclamation-triangle-fill me-2"></i>
                    <?= htmlspecialchars($erreur) ?>
                </div>
            <?php endif; ?>

            <form method="POST" novalidate>
                <div class="mb-3">
                    <label for="id_utilisateur" class="form-label fw-semibold">
                        <i class="bi bi-pc-display"></i> Poste de travail
                    </label>
                    <select class="form-select form-select-lg" id="id_utilisateur" name="id_utilisateur" required>
                        <option value="" selected disabled>-- Selectionnez votre poste --</option>
                        <?php foreach ($utilisateurs as $u): ?>
                            <option value="<?= $u['id_utilisateur'] ?>"
                                <?= (intval($_POST['id_utilisateur'] ?? 0) === $u['id_utilisateur']) ? 'selected' : '' ?>>
                                <?= htmlspecialchars(ucfirst($u['login'])) ?>
                            </option>
                        <?php endforeach; ?>
                    </select>
                </div>

                <div class="mb-4">
                    <label for="nom_complet" class="form-label fw-semibold">
                        <i class="bi bi-person"></i> Votre nom complet
                    </label>
                    <input type="text" class="form-control form-control-lg" id="nom_complet" name="nom_complet"
                           placeholder="Ex : Jean Dupont"
                           value="<?= htmlspecialchars($_POST['nom_complet'] ?? '') ?>" required>
                    <div class="form-text">Pour la tracabilite des saisies.</div>
                </div>

                <button type="submit" class="btn btn-primary btn-lg w-100">
                    <i class="bi bi-box-arrow-in-right"></i> Se connecter
                </button>
            </form>
        </div>
        <div class="card-footer text-center text-muted small py-3">
            Mutuelle LAcarel &mdash; Campagne Prospection 2026
        </div>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
