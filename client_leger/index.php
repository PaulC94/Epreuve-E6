<?php
require_once 'config.php';
exigerConnexion();

$pdo = getConnexion();
libererVerrousExpires($pdo);

// Recuperer les departements assignes a l'utilisateur connecte
$stmtUser = $pdo->prepare("SELECT departements_assignes FROM utilisateurs WHERE id_utilisateur = :id");
$stmtUser->execute([':id' => $_SESSION['id_utilisateur']]);
$deptsRaw = $stmtUser->fetchColumn();
$depts_assignes = $deptsRaw ? array_map('trim', explode(',', $deptsRaw)) : [];

$recherche = trim($_GET['q'] ?? '');
$filtre_statut = $_GET['statut'] ?? '';
$filtre_pop = $_GET['pop'] ?? '';
$page = max(1, intval($_GET['page'] ?? 1));
$par_page = 50;

// Tranches de population
$tranches_pop = [
    '200000+'   => ['min' => 200000, 'max' => null,   'label' => '+ de 200 000 hab.'],
    '100k-200k' => ['min' => 100000, 'max' => 200000, 'label' => '100 000 a 200 000 hab.'],
    '50k-100k'  => ['min' => 50000,  'max' => 100000, 'label' => '50 000 a 100 000 hab.'],
    '20k-50k'   => ['min' => 20000,  'max' => 50000,  'label' => '20 000 a 50 000 hab.'],
    '10k-20k'   => ['min' => 10000,  'max' => 20000,  'label' => '10 000 a 20 000 hab.'],
    '5k-10k'    => ['min' => 5000,   'max' => 10000,  'label' => '5 000 a 10 000 hab.'],
    '0-5k'      => ['min' => null,   'max' => 5000,   'label' => '- de 5 000 hab.'],
];

// Construction des filtres
$where = " WHERE 1=1";
$params = [];

// REGLE 1 : Filtrer par departements assignes
if (!empty($depts_assignes)) {
    $placeholders = [];
    foreach ($depts_assignes as $i => $d) {
        $key = ":dept_$i";
        $placeholders[] = $key;
        $params[$key] = $d;
    }
    $where .= " AND c.departement IN (" . implode(',', $placeholders) . ")";
}

if ($recherche !== '') {
    $where .= " AND (c.nom_commune LIKE :q OR c.code_postal LIKE :q2 OR c.code_insee LIKE :q3)";
    $params[':q']  = "%$recherche%";
    $params[':q2'] = "%$recherche%";
    $params[':q3'] = "%$recherche%";
}
if ($filtre_statut !== '') {
    $where .= " AND c.statut_traitement = :statut";
    $params[':statut'] = $filtre_statut;
}

// REGLE 2 : Filtre tranche de population
if ($filtre_pop !== '' && isset($tranches_pop[$filtre_pop])) {
    $tr = $tranches_pop[$filtre_pop];
    if ($tr['min'] !== null) {
        $where .= " AND c.population >= :pop_min";
        $params[':pop_min'] = $tr['min'];
    }
    if ($tr['max'] !== null) {
        $where .= " AND c.population < :pop_max";
        $params[':pop_max'] = $tr['max'];
    }
}

// Compter le total filtre
$stmtCount = $pdo->prepare("SELECT COUNT(*) FROM communes c" . $where);
$stmtCount->execute($params);
$total_resultats = (int) $stmtCount->fetchColumn();
$total_pages = max(1, ceil($total_resultats / $par_page));
$page = min($page, $total_pages);
$offset = ($page - 1) * $par_page;

// Requete paginee - REGLE 2 : tri par population DESC
$sql = "SELECT c.*, u.login AS verrouille_par
        FROM communes c
        LEFT JOIN utilisateurs u ON c.id_utilisateur_lock = u.id_utilisateur"
        . $where
        . " ORDER BY c.population DESC, c.nom_commune ASC
        LIMIT $par_page OFFSET $offset";

$stmt = $pdo->prepare($sql);
$stmt->execute($params);
$communes = $stmt->fetchAll();

// Statistiques (limitees aux departements assignes)
if (!empty($depts_assignes)) {
    $phStats = [];
    $prStats = [];
    foreach ($depts_assignes as $i => $d) {
        $key = ":sd_$i";
        $phStats[] = $key;
        $prStats[$key] = $d;
    }
    $sqlStats = "SELECT statut_traitement, COUNT(*) as nb FROM communes WHERE departement IN (" . implode(',', $phStats) . ") GROUP BY statut_traitement";
    $stmtStats = $pdo->prepare($sqlStats);
    $stmtStats->execute($prStats);
    $stats = $stmtStats->fetchAll(PDO::FETCH_KEY_PAIR);
} else {
    $stats = [];
}
$total_communes = array_sum($stats);

// URL pagination
function urlPage(int $p): string {
    $params = $_GET;
    $params['page'] = $p;
    return 'index.php?' . http_build_query($params);
}
?>
<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Tableau de bord - LAcarel Prospection</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css" rel="stylesheet">
    <style>
        .stat-card {
            border: none;
            border-radius: 12px;
            transition: transform 0.15s;
        }
        .stat-card:hover { transform: translateY(-3px); }
        .stat-number { font-size: 2.2em; font-weight: 700; }
        .table th { font-size: 0.85em; text-transform: uppercase; letter-spacing: 0.5px; }
        .navbar-brand-custom {
            font-weight: 700;
            font-size: 1.15em;
            letter-spacing: 0.5px;
        }
    </style>
</head>
<body class="bg-light">

    <!-- NAVBAR -->
    <nav class="navbar navbar-expand-lg navbar-dark" style="background: linear-gradient(135deg, #1a237e, #283593);">
        <div class="container">
            <a class="navbar-brand navbar-brand-custom" href="index.php">
                <i class="bi bi-building"></i> LAcarel &mdash; Espace Saisie 2026
            </a>
            <div class="d-flex align-items-center gap-3">
                <span class="badge bg-warning text-dark">
                    <i class="bi bi-calendar-check"></i> Mandat 2026-2032
                </span>
                <span class="text-white-50 small d-none d-md-inline">
                    <i class="bi bi-person-fill"></i>
                    <?= htmlspecialchars($_SESSION['nom_complet']) ?>
                    (<?= htmlspecialchars($_SESSION['login']) ?>)
                </span>
                <a href="logout.php" class="btn btn-outline-light btn-sm">
                    <i class="bi bi-box-arrow-right"></i> Deconnexion
                </a>
            </div>
        </div>
    </nav>

    <div class="container py-4">

        <!-- MESSAGE FLASH -->
        <?php if (isset($_GET['succes'])): ?>
            <div class="alert alert-success alert-dismissible fade show d-flex align-items-center" role="alert">
                <i class="bi bi-check-circle-fill me-2 fs-5"></i>
                <div>
                    <strong>Saisie enregistree !</strong> Les elus ont ete sauvegardes avec succes. La commune est en attente de validation par le manager.
                </div>
                <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
            </div>
        <?php endif; ?>

        <?php if (isset($_GET['libere'])): ?>
            <div class="alert alert-info alert-dismissible fade show" role="alert">
                <i class="bi bi-unlock-fill me-2"></i> La commune a ete liberee.
                <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
            </div>
        <?php endif; ?>

        <?php if (empty($depts_assignes)): ?>
            <!-- AUCUN DEPARTEMENT ASSIGNE -->
            <div class="alert alert-warning d-flex align-items-start" role="alert">
                <i class="bi bi-exclamation-triangle-fill me-3 fs-4"></i>
                <div>
                    <h5 class="alert-heading">Aucun departement assigne</h5>
                    <p class="mb-0">Votre poste n'a pas encore de departements attribues. Veuillez contacter le manager pour qu'il vous assigne vos departements de travail.</p>
                </div>
            </div>
        <?php else: ?>

            <!-- BANDEAU DEPARTEMENTS -->
            <div class="alert alert-light border d-flex align-items-center mb-4" role="alert">
                <i class="bi bi-geo-alt-fill text-primary me-2"></i>
                <span class="small">
                    <strong>Vos departements :</strong>
                    <?php foreach ($depts_assignes as $d): ?>
                        <span class="badge bg-primary bg-opacity-10 text-primary me-1"><?= htmlspecialchars($d) ?></span>
                    <?php endforeach; ?>
                </span>
            </div>

            <!-- STATISTIQUES -->
            <div class="row g-3 mb-4">
                <div class="col-6 col-md-3">
                    <div class="card stat-card bg-white shadow-sm text-center p-3">
                        <div class="stat-number text-secondary"><?= $stats['a_faire'] ?? 0 ?></div>
                        <div class="text-muted small fw-semibold">A faire</div>
                        <?php if ($total_communes > 0): ?>
                            <div class="progress mt-2" style="height: 4px;">
                                <div class="progress-bar bg-secondary" style="width: <?= round(($stats['a_faire'] ?? 0) / $total_communes * 100) ?>%"></div>
                            </div>
                        <?php endif; ?>
                    </div>
                </div>
                <div class="col-6 col-md-3">
                    <div class="card stat-card bg-white shadow-sm text-center p-3">
                        <div class="stat-number text-warning"><?= $stats['en_cours'] ?? 0 ?></div>
                        <div class="text-muted small fw-semibold">En cours</div>
                        <?php if ($total_communes > 0): ?>
                            <div class="progress mt-2" style="height: 4px;">
                                <div class="progress-bar bg-warning" style="width: <?= round(($stats['en_cours'] ?? 0) / $total_communes * 100) ?>%"></div>
                            </div>
                        <?php endif; ?>
                    </div>
                </div>
                <div class="col-6 col-md-3">
                    <div class="card stat-card bg-white shadow-sm text-center p-3">
                        <div class="stat-number text-info"><?= $stats['saisie'] ?? 0 ?></div>
                        <div class="text-muted small fw-semibold">Saisies</div>
                        <?php if ($total_communes > 0): ?>
                            <div class="progress mt-2" style="height: 4px;">
                                <div class="progress-bar bg-info" style="width: <?= round(($stats['saisie'] ?? 0) / $total_communes * 100) ?>%"></div>
                            </div>
                        <?php endif; ?>
                    </div>
                </div>
                <div class="col-6 col-md-3">
                    <div class="card stat-card bg-white shadow-sm text-center p-3">
                        <div class="stat-number text-success"><?= $stats['validee'] ?? 0 ?></div>
                        <div class="text-muted small fw-semibold">Validees</div>
                        <?php if ($total_communes > 0): ?>
                            <div class="progress mt-2" style="height: 4px;">
                                <div class="progress-bar bg-success" style="width: <?= round(($stats['validee'] ?? 0) / $total_communes * 100) ?>%"></div>
                            </div>
                        <?php endif; ?>
                    </div>
                </div>
            </div>

            <!-- BARRE DE RECHERCHE + FILTRES -->
            <div class="card shadow-sm mb-4">
                <div class="card-body">
                    <form method="GET" class="row g-2 align-items-end">
                        <div class="col-md-4">
                            <label class="form-label small fw-semibold text-muted">
                                <i class="bi bi-search"></i> Rechercher une commune
                            </label>
                            <input type="text" class="form-control" name="q"
                                   placeholder="Nom, code postal ou code INSEE..."
                                   value="<?= htmlspecialchars($recherche) ?>">
                        </div>
                        <div class="col-md-2">
                            <label class="form-label small fw-semibold text-muted">
                                <i class="bi bi-funnel"></i> Statut
                            </label>
                            <select class="form-select" name="statut">
                                <option value="">Tous les statuts</option>
                                <option value="a_faire"  <?= $filtre_statut === 'a_faire'  ? 'selected' : '' ?>>A faire</option>
                                <option value="en_cours" <?= $filtre_statut === 'en_cours' ? 'selected' : '' ?>>En cours</option>
                                <option value="saisie"   <?= $filtre_statut === 'saisie'   ? 'selected' : '' ?>>Saisie</option>
                                <option value="validee"  <?= $filtre_statut === 'validee'  ? 'selected' : '' ?>>Validee</option>
                            </select>
                        </div>
                        <div class="col-md-3">
                            <label class="form-label small fw-semibold text-muted">
                                <i class="bi bi-people"></i> Tranche de population
                            </label>
                            <select class="form-select" name="pop">
                                <option value="">Toutes les tailles</option>
                                <?php foreach ($tranches_pop as $key => $tr): ?>
                                    <option value="<?= $key ?>" <?= $filtre_pop === $key ? 'selected' : '' ?>>
                                        <?= $tr['label'] ?>
                                    </option>
                                <?php endforeach; ?>
                            </select>
                        </div>
                        <div class="col-md-3 d-flex gap-2">
                            <button type="submit" class="btn btn-primary flex-fill">
                                <i class="bi bi-search"></i> Filtrer
                            </button>
                            <?php if ($recherche !== '' || $filtre_statut !== '' || $filtre_pop !== ''): ?>
                                <a href="index.php" class="btn btn-outline-secondary">
                                    <i class="bi bi-x-lg"></i>
                                </a>
                            <?php endif; ?>
                        </div>
                    </form>
                </div>
            </div>

            <!-- TABLEAU DES COMMUNES -->
            <div class="card shadow-sm">
                <div class="card-header bg-white d-flex justify-content-between align-items-center">
                    <h5 class="mb-0"><i class="bi bi-list-ul"></i> Communes</h5>
                    <span class="text-muted small">
                        <?= number_format($total_resultats, 0, ',', ' ') ?> resultat(s)
                        &mdash; Page <?= $page ?> / <?= $total_pages ?>
                    </span>
                </div>
                <div class="table-responsive">
                    <table class="table table-hover align-middle mb-0">
                        <thead class="table-light">
                            <tr>
                                <th>Dept.</th>
                                <th>Commune</th>
                                <th>Code INSEE</th>
                                <th>Code postal</th>
                                <th class="text-end">Population</th>
                                <th class="text-center">Statut</th>
                                <th class="text-center">Action</th>
                            </tr>
                        </thead>
                        <tbody>
                            <?php if (empty($communes)): ?>
                                <tr>
                                    <td colspan="7" class="text-center text-muted py-5">
                                        <i class="bi bi-inbox fs-1 d-block mb-2"></i>
                                        Aucune commune trouvee.
                                    </td>
                                </tr>
                            <?php else: ?>
                                <?php foreach ($communes as $c): ?>
                                <tr>
                                    <td><span class="badge bg-light text-dark"><?= htmlspecialchars($c['departement']) ?></span></td>
                                    <td class="fw-semibold"><?= htmlspecialchars($c['nom_commune']) ?></td>
                                    <td class="text-muted"><?= htmlspecialchars($c['code_insee']) ?></td>
                                    <td><?= htmlspecialchars($c['code_postal']) ?></td>
                                    <td class="text-end"><?= $c['population'] ? number_format($c['population'], 0, ',', ' ') : '&mdash;' ?></td>
                                    <td class="text-center">
                                        <?php
                                        switch ($c['statut_traitement']) {
                                            case 'a_faire':
                                                echo '<span class="badge bg-secondary">A faire</span>';
                                                break;
                                            case 'en_cours':
                                                $par = $c['verrouille_par'] ? htmlspecialchars($c['verrouille_par']) : '?';
                                                echo '<span class="badge bg-warning text-dark"><i class="bi bi-lock-fill"></i> En cours (' . $par . ')</span>';
                                                break;
                                            case 'saisie':
                                                echo '<span class="badge bg-info"><i class="bi bi-check"></i> Saisie</span>';
                                                break;
                                            case 'validee':
                                                echo '<span class="badge bg-success"><i class="bi bi-check-circle-fill"></i> Validee</span>';
                                                break;
                                        }
                                        ?>
                                    </td>
                                    <td class="text-center">
                                        <?php if ($c['statut_traitement'] === 'a_faire'): ?>
                                            <a href="saisie_mairie.php?id=<?= $c['id_commune'] ?>" class="btn btn-sm btn-primary">
                                                <i class="bi bi-pencil-square"></i> Saisir
                                            </a>
                                        <?php elseif ($c['statut_traitement'] === 'en_cours' && $c['id_utilisateur_lock'] == $_SESSION['id_utilisateur']): ?>
                                            <a href="saisie_mairie.php?id=<?= $c['id_commune'] ?>" class="btn btn-sm btn-outline-warning">
                                                <i class="bi bi-arrow-repeat"></i> Reprendre
                                            </a>
                                        <?php else: ?>
                                            <span class="text-muted small">&mdash;</span>
                                        <?php endif; ?>
                                    </td>
                                </tr>
                                <?php endforeach; ?>
                            <?php endif; ?>
                        </tbody>
                    </table>
                </div>

                <!-- PAGINATION -->
                <?php if ($total_pages > 1): ?>
                <div class="card-footer bg-white d-flex justify-content-between align-items-center">
                    <div class="text-muted small">
                        Affichage <?= number_format($offset + 1, 0, ',', ' ') ?>
                        - <?= number_format(min($offset + $par_page, $total_resultats), 0, ',', ' ') ?>
                        sur <?= number_format($total_resultats, 0, ',', ' ') ?>
                    </div>
                    <nav>
                        <ul class="pagination pagination-sm mb-0">
                            <li class="page-item <?= $page <= 1 ? 'disabled' : '' ?>">
                                <a class="page-link" href="<?= urlPage(1) ?>">&laquo;</a>
                            </li>
                            <li class="page-item <?= $page <= 1 ? 'disabled' : '' ?>">
                                <a class="page-link" href="<?= urlPage($page - 1) ?>">&lsaquo;</a>
                            </li>
                            <?php
                            $debut = max(1, $page - 3);
                            $fin = min($total_pages, $page + 3);
                            for ($p = $debut; $p <= $fin; $p++):
                            ?>
                                <li class="page-item <?= $p === $page ? 'active' : '' ?>">
                                    <a class="page-link" href="<?= urlPage($p) ?>"><?= $p ?></a>
                                </li>
                            <?php endfor; ?>
                            <li class="page-item <?= $page >= $total_pages ? 'disabled' : '' ?>">
                                <a class="page-link" href="<?= urlPage($page + 1) ?>">&rsaquo;</a>
                            </li>
                            <li class="page-item <?= $page >= $total_pages ? 'disabled' : '' ?>">
                                <a class="page-link" href="<?= urlPage($total_pages) ?>">&raquo;</a>
                            </li>
                        </ul>
                    </nav>
                </div>
                <?php endif; ?>
            </div>

        <?php endif; // fin check depts_assignes ?>

    </div><!-- /container -->

    <footer class="text-center text-muted small py-3">
        Mutuelle LAcarel &mdash; Campagne Prospection Elections Municipales 2026
    </footer>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
