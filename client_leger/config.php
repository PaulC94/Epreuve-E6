<?php
/**
 * Configuration - Muni-Prospection LAcarel
 * Connexion PDO + session + fonctions utilitaires
 */

define('DB_HOST', '127.0.0.1');
define('DB_PORT', '3307');
define('DB_NAME', 'lacarel_prospection');
define('DB_USER', 'root');
define('DB_PASS', 'root');
define('LOCK_TIMEOUT', 30); // minutes

function getConnexion(): PDO
{
    static $pdo = null;
    if ($pdo === null) {
        $dsn = 'mysql:host=' . DB_HOST . ';port=' . DB_PORT . ';dbname=' . DB_NAME . ';charset=utf8mb4';
        $pdo = new PDO($dsn, DB_USER, DB_PASS, [
            PDO::ATTR_ERRMODE            => PDO::ERRMODE_EXCEPTION,
            PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
            PDO::ATTR_EMULATE_PREPARES   => false,
        ]);
    }
    return $pdo;
}

session_start();

/**
 * Verifie que l'utilisateur est connecte, sinon redirige vers login.php
 */
function exigerConnexion(): void
{
    if (!isset($_SESSION['id_utilisateur'])) {
        header('Location: login.php');
        exit;
    }
}

/**
 * Libere les verrous expires sur les communes
 */
function libererVerrousExpires(PDO $pdo): void
{
    $pdo->exec("UPDATE communes SET statut_traitement = 'a_faire', id_utilisateur_lock = NULL, date_lock = NULL
                WHERE statut_traitement = 'en_cours'
                AND date_lock < DATE_SUB(NOW(), INTERVAL " . LOCK_TIMEOUT . " MINUTE)");
}
