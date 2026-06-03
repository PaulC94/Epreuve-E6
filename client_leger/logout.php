<?php
require_once 'config.php';

if (isset($_SESSION['id_utilisateur'])) {
    $pdo = getConnexion();
    $stmt = $pdo->prepare("UPDATE communes SET statut_traitement = 'a_faire', id_utilisateur_lock = NULL, date_lock = NULL WHERE statut_traitement = 'en_cours' AND id_utilisateur_lock = :uid");
    $stmt->execute([':uid' => $_SESSION['id_utilisateur']]);
}

$_SESSION = [];

if (ini_get('session.use_cookies')) {
    $params = session_get_cookie_params();
    setcookie(session_name(), '', time() - 42000,
        $params['path'], $params['domain'],
        $params['secure'], $params['httponly']
    );
}

session_destroy();
header('Location: login.php');
exit;
