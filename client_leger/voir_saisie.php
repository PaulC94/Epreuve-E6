<?php
require_once 'config.php';
exigerConnexion();

$pdo = getConnexion();
$id_commune = intval($_GET['id'] ?? 0);

if ($id_commune === 0) {
    header('Location: index.php');
    exit;
}

$stmt = $pdo->prepare("SELECT * FROM communes WHERE id_commune = :id");
$stmt->execute([':id' => $id_commune]);
$commune = $stmt->fetch();

if (!$commune) {
    header('Location: index.php');
    exit;
}

$stmtElus = $pdo->prepare("SELECT * FROM elus WHERE id_commune = :id ORDER BY FIELD(fonction, 'Maire', 'Adjoint', 'Conseiller'), nom ASC");
$stmtElus->execute([':id' => $id_commune]);
$elus = $stmtElus->fetchAll();
?>
<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Consultation - <?= htmlspecialchars($commune['nom_commune']) ?> | LAcarel</title>
    <link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>🏛</text></svg>">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css" rel="stylesheet">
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
                <a href="mes_saisies.php" class="btn btn-outline-light btn-sm">
                    <i class="bi bi-journal-text"></i> Mes saisies
                </a>
            </div>
        </div>
    </nav>

    <div class="container py-4" style="max-width: 900px;">

        <!-- RETOUR -->
        <a href="index.php" class="btn btn-outline-secondary btn-sm mb-3">
            <i class="bi bi-arrow-left"></i> Retour au tableau de bord
        </a>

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
                            <span class="me-3"><i class="bi bi-map"></i> Dép. <?= htmlspecialchars($commune['departement']) ?></span>
                            <?php if ($commune['population']): ?>
                                <span><i class="bi bi-people"></i> <?= number_format($commune['population'], 0, ',', ' ') ?> hab.</span>
                            <?php endif; ?>
                        </div>
                    </div>
                    <?php
                    $statut = $commune['statut_traitement'];
                    if ($statut === 'saisie') {
                        echo '<span class="badge bg-info fs-6"><i class="bi bi-check"></i> Saisie</span>';
                    } elseif ($statut === 'validee') {
                        echo '<span class="badge bg-success fs-6"><i class="bi bi-check-circle-fill"></i> Validée</span>';
                    } else {
                        echo '<span class="badge bg-secondary fs-6">' . htmlspecialchars($statut) . '</span>';
                    }
                    ?>
                </div>
            </div>
        </div>

        <!-- TABLEAU DES ÉLUS -->
        <div class="card shadow-sm">
            <div class="card-header bg-white">
                <h5 class="mb-0"><i class="bi bi-people-fill"></i> Élus saisis (<?= count($elus) ?>)</h5>
            </div>
            <div class="table-responsive">
                <table class="table table-hover align-middle mb-0">
                    <thead class="table-light">
                        <tr>
                            <th>Civilité</th>
                            <th>Nom</th>
                            <th>Prénom</th>
                            <th>Fonction</th>
                            <th>Email</th>
                            <th>Téléphone</th>
                            <th>Année mandat</th>
                        </tr>
                    </thead>
                    <tbody>
                        <?php if (empty($elus)): ?>
                            <tr>
                                <td colspan="7" class="text-center text-muted py-4">
                                    Aucun élu enregistré pour cette commune.
                                </td>
                            </tr>
                        <?php else: ?>
                            <?php foreach ($elus as $e): ?>
                            <tr class="<?= $e['fonction'] === 'Maire' ? 'table-warning' : '' ?>">
                                <td><?= htmlspecialchars($e['civilite']) ?></td>
                                <td class="fw-semibold"><?= htmlspecialchars($e['nom']) ?></td>
                                <td><?= htmlspecialchars($e['prenom']) ?></td>
                                <td>
                                    <?php if ($e['fonction'] === 'Maire'): ?>
                                        <span class="badge bg-danger"><i class="bi bi-star-fill"></i> Maire</span>
                                    <?php elseif ($e['fonction'] === 'Adjoint'): ?>
                                        <span class="badge bg-primary">Adjoint</span>
                                    <?php else: ?>
                                        <span class="badge bg-secondary">Conseiller</span>
                                    <?php endif; ?>
                                </td>
                                <td><?= $e['email'] ? htmlspecialchars($e['email']) : '<span class="text-muted">&mdash;</span>' ?></td>
                                <td><?= $e['telephone'] ? htmlspecialchars($e['telephone']) : '<span class="text-muted">&mdash;</span>' ?></td>
                                <td><?= htmlspecialchars($e['mandat_annee']) ?></td>
                            </tr>
                            <?php endforeach; ?>
                        <?php endif; ?>
                    </tbody>
                </table>
            </div>
        </div>

    </div><!-- /container -->

    <footer class="text-center text-muted small py-3">
        Mutuelle LAcarel &mdash; Campagne Prospection Élections Municipales 2026
    </footer>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
