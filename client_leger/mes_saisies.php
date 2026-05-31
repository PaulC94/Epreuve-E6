<?php
require_once 'config.php';
exigerConnexion();

$pdo = getConnexion();
$id_utilisateur = $_SESSION['id_utilisateur'];

$sql = "SELECT c.id_commune, c.nom_commune, c.code_postal, c.departement, c.population,
               c.statut_traitement, c.date_derniere_modif,
               COUNT(e.id_elu) AS nb_elus
        FROM communes c
        INNER JOIN elus e ON e.id_commune = c.id_commune AND e.saisi_par = :uid
        GROUP BY c.id_commune
        ORDER BY c.date_derniere_modif DESC";

$stmt = $pdo->prepare($sql);
$stmt->execute([':uid' => $id_utilisateur]);
$communes = $stmt->fetchAll();
?>
<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Mes saisies - LAcarel Prospection</title>
    <link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>🏛</text></svg>">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css" rel="stylesheet">
    <style>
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
                <a href="mes_saisies.php" class="btn btn-outline-light btn-sm active">
                    <i class="bi bi-journal-text"></i> Mes saisies
                </a>
                <a href="logout.php" class="btn btn-outline-light btn-sm">
                    <i class="bi bi-box-arrow-right"></i> Déconnexion
                </a>
            </div>
        </div>
    </nav>

    <div class="container py-4">

        <a href="index.php" class="btn btn-outline-secondary btn-sm mb-3">
            <i class="bi bi-arrow-left"></i> Retour au tableau de bord
        </a>

        <h2 class="mb-4"><i class="bi bi-journal-text"></i> Mes saisies</h2>

        <div class="card shadow-sm">
            <div class="card-header bg-white d-flex justify-content-between align-items-center">
                <h5 class="mb-0">Communes saisies par <?= htmlspecialchars($_SESSION['nom_complet']) ?></h5>
                <span class="text-muted small"><?= count($communes) ?> résultat(s)</span>
            </div>
            <div class="table-responsive">
                <table class="table table-hover align-middle mb-0">
                    <thead class="table-light">
                        <tr>
                            <th>Commune</th>
                            <th>Code postal</th>
                            <th>Département</th>
                            <th class="text-end">Population</th>
                            <th class="text-center">Nb élus</th>
                            <th class="text-center">Statut</th>
                            <th>Date</th>
                            <th class="text-center">Action</th>
                        </tr>
                    </thead>
                    <tbody>
                        <?php if (empty($communes)): ?>
                            <tr>
                                <td colspan="8" class="text-center text-muted py-5">
                                    <i class="bi bi-inbox fs-1 d-block mb-2"></i>
                                    Aucune saisie effectuée pour le moment.
                                </td>
                            </tr>
                        <?php else: ?>
                            <?php foreach ($communes as $c): ?>
                            <tr>
                                <td class="fw-semibold"><?= htmlspecialchars($c['nom_commune']) ?></td>
                                <td><?= htmlspecialchars($c['code_postal']) ?></td>
                                <td><span class="badge bg-light text-dark"><?= htmlspecialchars($c['departement']) ?></span></td>
                                <td class="text-end"><?= $c['population'] ? number_format($c['population'], 0, ',', ' ') : '&mdash;' ?></td>
                                <td class="text-center"><span class="badge bg-primary"><?= $c['nb_elus'] ?></span></td>
                                <td class="text-center">
                                    <?php
                                    switch ($c['statut_traitement']) {
                                        case 'saisie':
                                            echo '<span class="badge bg-info"><i class="bi bi-check"></i> Saisie</span>';
                                            break;
                                        case 'validee':
                                            echo '<span class="badge bg-success"><i class="bi bi-check-circle-fill"></i> Validée</span>';
                                            break;
                                        default:
                                            echo '<span class="badge bg-secondary">' . htmlspecialchars($c['statut_traitement']) . '</span>';
                                    }
                                    ?>
                                </td>
                                <td class="text-muted small"><?= $c['date_derniere_modif'] ? date('d/m/Y H:i', strtotime($c['date_derniere_modif'])) : '&mdash;' ?></td>
                                <td class="text-center">
                                    <a href="voir_saisie.php?id=<?= $c['id_commune'] ?>" class="btn btn-sm btn-outline-info">
                                        <i class="bi bi-eye"></i> Voir
                                    </a>
                                </td>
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
