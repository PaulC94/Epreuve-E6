# Journal des Incidents Techniques - Muni-Prospection LAcarel

**Projet** : Muni-Prospection LAcarel
**Epreuve** : BTS SIO - E5
**Date** : Avril 2026

Ce document recense les incidents techniques rencontres lors du developpement et les solutions apportees.

---

## Incident 1 : Erreur de connexion PDO - Port MySQL incorrect

**Date** : 30/03/2026
**Composant** : Client Leger (PHP)
**Severite** : Bloquant

### Symptome

```
Fatal error: Uncaught PDOException: SQLSTATE[HY000] [2002] Connection refused
in /Applications/MAMP/htdocs/Client leger E5/client_leger/config.php on line 19
```

L'application PHP ne parvient pas a se connecter a MySQL au demarrage.

### Diagnostic

La configuration initiale de `config.php` utilisait le port **8889** (port MySQL par defaut de MAMP). Or, l'installation MAMP locale etait configuree avec un port MySQL personnalise : **3307**.

La verification des ports s'est faite via les preferences MAMP (onglet "Ports") :
- Apache : 8080
- MySQL : 3307

### Resolution

Modification du fichier `config.php` :

```php
// Avant (incorrect)
define('DB_PORT', '8889');

// Apres (corrige)
define('DB_PORT', '3307');
```

**Lecon retenue** : Toujours verifier la configuration MAMP reelle avant de coder les parametres de connexion en dur. Une approche plus robuste serait d'utiliser un fichier `.env` non versionne.

---

## Incident 2 : Erreur 502 Bad Gateway - Surcharge memoire avec 35 000 communes

**Date** : 31/03/2026
**Composant** : Client Leger (PHP)
**Severite** : Bloquant

### Symptome

```
502 Bad Gateway
```

Apres l'import des 34 969 communes de France via l'API gouvernementale, la page `index.php` renvoyait une erreur 502.

### Diagnostic

La requete SQL `SELECT * FROM communes` renvoyait les **34 969 lignes d'un seul coup**. PHP tentait de generer une page HTML avec autant de lignes de tableau, ce qui depassait la limite memoire et le timeout du serveur.

### Resolution

Implementation d'un systeme de **pagination SQL** :

```php
$par_page = 50;
$offset = ($page - 1) * $par_page;

$sql .= " LIMIT $par_page OFFSET $offset";
```

Ajout d'un composant de pagination Bootstrap en bas du tableau avec navigation premiere/precedente/suivante/derniere page. Les filtres actifs (recherche, statut, population) sont conserves dans l'URL via `http_build_query()`.

**Lecon retenue** : Ne jamais charger un jeu de donnees complet en memoire sans pagination. Meme pour un affichage simple, prevoir la volumetrie reelle des donnees.

---

## Incident 3 : Erreur SQL ONLY_FULL_GROUP_BY sur le Client Lourd

**Date** : 31/03/2026
**Composant** : Client Lourd (Python)
**Severite** : Bloquant

### Symptome

```
mysql.connector.errors.ProgrammingError: 1055 (42000):
Expression #8 of SELECT list is not in GROUP BY clause and contains
nonaggregated column 'lacarel_prospection.u.login' which is not
functionally dependent on columns in GROUP BY clause; this is
incompatible with sql_mode=only_full_group_by
```

L'application Python crashait au demarrage lors du chargement des communes a valider.

### Diagnostic

La requete SQL utilisait un `GROUP BY c.id_commune` tout en selectionnant `u.login` sans fonction d'agregation. Le mode SQL `ONLY_FULL_GROUP_BY` (actif par defaut depuis MySQL 5.7.5) interdit cette pratique car le resultat de `u.login` serait indetermine en cas de lignes multiples.

### Resolution

Deux corrections appliquees :

1. Ajout de `MAX()` autour de `u.login` :
```sql
-- Avant
u.login AS saisi_par

-- Apres
MAX(u.login) AS saisi_par
```

2. Ajout de toutes les colonnes non-agregees dans le `GROUP BY` :
```sql
GROUP BY c.id_commune, c.nom_commune, c.code_postal,
         c.departement, c.population, c.date_derniere_modif
```

**Lecon retenue** : Toujours respecter la norme SQL stricte pour les `GROUP BY`. Tester les requetes directement dans phpMyAdmin avant de les integrer dans le code applicatif.

---

## Incident 4 : Module `_tkinter` absent sur Python Homebrew

**Date** : 01/04/2026
**Composant** : Client Lourd (Python)
**Severite** : Bloquant

### Symptome

```
ModuleNotFoundError: No module named '_tkinter'
```

Le script `main.py` ne peut pas demarrer car Tkinter n'est pas disponible dans l'installation Python 3.13 de Homebrew.

### Diagnostic

Homebrew installe Python sans le binding Tkinter par defaut. Le module `_tkinter` est un module C compile qui necessite le framework Tcl/Tk. Il faut installer un paquet Homebrew separe.

De plus, Python 3.13 installe via Homebrew refuse l'installation directe de paquets pip (`externally-managed-environment`, PEP 668) pour proteger l'integrite du systeme.

### Resolution

**Etape 1** : Installation de Tkinter pour Python 3.13 :
```bash
brew install python-tk@3.13
```

**Etape 2** : Creation d'un environnement virtuel (obligatoire avec PEP 668) :
```bash
cd client_lourd
python3 -m venv venv
source venv/bin/activate
pip install mysql-connector-python customtkinter
```

**Etape 3** : Lancement via le Python du venv :
```bash
./venv/bin/python3 main.py
```

**Lecon retenue** : Sur macOS avec Homebrew, toujours utiliser un environnement virtuel (`venv`) pour les projets Python. Cela isole les dependances et respecte les contraintes du systeme. Documenter la procedure d'installation dans un fichier `requirements.txt`.
