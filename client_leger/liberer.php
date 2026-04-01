<?php
require_once 'config.php';
exigerConnexion();

$pdo = getConnexion();
$id_commune = intval($_GET['id'] ?? 0);
$id_utilisateur = $_SESSION['id_utilisateur'];

if ($id_commune > 0) {
    // Ne liberer que si c'est bien cet utilisateur qui a le verrou
    $stmt = $pdo->prepare("UPDATE communes
        SET statut_traitement = 'a_faire', id_utilisateur_lock = NULL, date_lock = NULL
        WHERE id_commune = :id AND statut_traitement = 'en_cours' AND id_utilisateur_lock = :uid");
    $stmt->execute([':id' => $id_commune, ':uid' => $id_utilisateur]);
}

header('Location: index.php?libere=1');
exit;
