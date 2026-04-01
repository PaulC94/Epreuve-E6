<?php
/**
 * Import des communes de France via l'API geo.api.gouv.fr
 * Insere ~35 000 communes dans la base lacarel_prospection
 */

set_time_limit(0);
ini_set('memory_limit', '512M');

$host = '127.0.0.1';
$port = '3307';
$dbname = 'lacarel_prospection';
$user = 'root';
$pass = 'root';

echo "=== Import des communes de France ===\n\n";

// 1. Connexion BDD
echo "[1/4] Connexion a MySQL...\n";
try {
    $pdo = new PDO("mysql:host=$host;port=$port;dbname=$dbname;charset=utf8mb4", $user, $pass, [
        PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
        PDO::ATTR_EMULATE_PREPARES => false,
    ]);
    echo "  OK\n";
} catch (Exception $e) {
    die("  ERREUR : " . $e->getMessage() . "\n");
}

// 2. Appel API
echo "[2/4] Telechargement depuis geo.api.gouv.fr...\n";
$url = 'https://geo.api.gouv.fr/communes?fields=nom,code,codesPostaux,codeDepartement,population&format=json&geometry=centre';

$ctx = stream_context_create(['http' => ['timeout' => 60]]);
$json = file_get_contents($url, false, $ctx);
if ($json === false) {
    die("  ERREUR : impossible de contacter l'API\n");
}

$communes = json_decode($json, true);
if (!is_array($communes)) {
    die("  ERREUR : JSON invalide\n");
}
$total = count($communes);
echo "  $total communes recuperees\n";

// 3. Vider la table (desactiver FK temporairement)
echo "[3/4] Vidage de la table communes...\n";
$pdo->exec("SET FOREIGN_KEY_CHECKS = 0");
$pdo->exec("TRUNCATE TABLE communes");
$pdo->exec("SET FOREIGN_KEY_CHECKS = 1");
echo "  OK\n";

// 4. Insertion par lots
echo "[4/4] Insertion en cours...\n";
$sql = "INSERT INTO communes (code_insee, nom_commune, code_postal, departement, population)
        VALUES (:code, :nom, :cp, :dept, :pop)";
$stmt = $pdo->prepare($sql);

$pdo->beginTransaction();
$inseres = 0;
$erreurs = 0;

foreach ($communes as $c) {
    $cp = '';
    if (!empty($c['codesPostaux']) && is_array($c['codesPostaux'])) {
        $cp = $c['codesPostaux'][0];
    }

    try {
        $stmt->execute([
            ':code' => $c['code'] ?? '',
            ':nom'  => $c['nom'] ?? '',
            ':cp'   => $cp,
            ':dept' => $c['codeDepartement'] ?? '',
            ':pop'  => $c['population'] ?? null,
        ]);
        $inseres++;
    } catch (Exception $e) {
        $erreurs++;
    }

    if ($inseres % 5000 === 0) {
        $pdo->commit();
        $pdo->beginTransaction();
        echo "  ... $inseres / $total\n";
    }
}
$pdo->commit();

echo "\n=== TERMINE ===\n";
echo "  Communes inserees : $inseres\n";
echo "  Erreurs           : $erreurs\n";
echo "  Total en base     : " . $pdo->query("SELECT COUNT(*) FROM communes")->fetchColumn() . "\n";
