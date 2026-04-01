# Documentation Technique - Muni-Prospection LAcarel

**Projet** : Muni-Prospection LAcarel
**Epreuve** : BTS SIO - E5
**Version** : 1.0
**Date** : Avril 2026

---

## 1. Architecture globale

### 1.1 Modele Client-Serveur

Le projet repose sur une architecture **client-serveur a deux niveaux** avec une base de donnees centralisee :

```
+-----------------------------+       +-----------------------------+
|     CLIENT LEGER (Web)      |       |    CLIENT LOURD (Desktop)   |
|  PHP 8 / Bootstrap 5        |       |  Python 3.13 / CustomTkinter|
|  6 postes x 2 etudiants     |       |  1 poste manager            |
|  Role : SAISIE              |       |  Role : SUPERVISION         |
+-------------+---------------+       +-------------+---------------+
              |                                      |
              |          Requetes SQL (PDO / mysql-connector)
              |                                      |
              +----------------+---------------------+
                               |
                    +----------v-----------+
                    |   BASE DE DONNEES    |
                    |   MySQL (MAMP)       |
                    |   lacarel_prospection|
                    +----------------------+
```

Les deux clients se connectent a la **meme base MySQL** hebergee sur MAMP. Cela garantit que toute modification faite par un etudiant sur le Client Leger est immediatement visible par le manager sur le Client Lourd, et inversement.

### 1.2 Choix techniques

| Composant | Technologie | Justification |
|-----------|-------------|---------------|
| Serveur web | Apache (MAMP) | Environnement de developpement integre sur macOS |
| Base de donnees | MySQL 5.7+ (MAMP) | SGBDR robuste, support des transactions et verrous |
| Client Leger | PHP 8 + Bootstrap 5 | Deploiement immediat via navigateur, pas d'installation cote client |
| Client Lourd | Python 3.13 + CustomTkinter | Interface desktop native, acces direct a la base |
| Import donnees | API geo.api.gouv.fr | Source officielle des communes de France |

---

## 2. Schema de donnees

### 2.1 Table `utilisateurs`

Stocke les comptes des etudiants (role `saisie`) et du manager (role `manager`).

| Colonne | Type | Description |
|---------|------|-------------|
| `id_utilisateur` | INT AUTO_INCREMENT | Cle primaire |
| `login` | VARCHAR(50) UNIQUE | Identifiant du poste (poste1, poste2...) |
| `mot_de_passe` | VARCHAR(255) | Hash du mot de passe |
| `nom` | VARCHAR(100) | Nom de famille |
| `prenom` | VARCHAR(100) | Prenom |
| `role` | ENUM('saisie', 'manager') | Role dans l'application |
| `departements_assignes` | VARCHAR(255) | Liste des departements attribues (ex: "06,13,83") |
| `actif` | TINYINT(1) | Compte actif ou desactive |
| `date_creation` | DATETIME | Date de creation du compte |

### 2.2 Table `communes`

Contient les 34 969 communes de France importees via l'API gouvernementale.

| Colonne | Type | Description |
|---------|------|-------------|
| `id_commune` | INT AUTO_INCREMENT | Cle primaire |
| `code_insee` | VARCHAR(5) UNIQUE | Code INSEE officiel |
| `nom_commune` | VARCHAR(150) | Nom de la commune |
| `code_postal` | VARCHAR(5) | Premier code postal |
| `departement` | VARCHAR(3) | Code departement |
| `population` | INT | Population municipale |
| `statut_traitement` | ENUM('a_faire', 'en_cours', 'saisie', 'validee') | Etat du workflow |
| `id_utilisateur_lock` | INT (FK) | ID du poste qui a verrouille la commune |
| `date_lock` | DATETIME | Horodatage du verrouillage |
| `date_derniere_modif` | DATETIME | Derniere modification |

**Index** : `idx_commune_statut` sur `statut_traitement`, `idx_commune_dept` sur `departement`.

### 2.3 Table `elus`

Contient les elus saisis par les etudiants.

| Colonne | Type | Description |
|---------|------|-------------|
| `id_elu` | INT AUTO_INCREMENT | Cle primaire |
| `id_commune` | INT (FK) | Commune rattachee |
| `civilite` | ENUM('M.', 'Mme') | Civilite |
| `nom` | VARCHAR(100) | Nom de famille |
| `prenom` | VARCHAR(100) | Prenom |
| `fonction` | ENUM('Maire', 'Adjoint', 'Conseiller') | Fonction elective |
| `email` | VARCHAR(255) | Adresse email |
| `telephone` | VARCHAR(20) | Numero de telephone |
| `mandat_annee` | YEAR | Annee de debut du mandat |
| `mandat_fin` | YEAR | Annee de fin du mandat (defaut 2032) |
| `saisi_par` | INT (FK) | ID de l'utilisateur ayant saisi |
| `date_saisie` | DATETIME | Date de la saisie |
| `valide_par` | INT (FK) | ID du manager ayant valide |
| `date_validation` | DATETIME | Date de validation |

**Contrainte critique** : `CHECK (mandat_annee >= 2026)` empeche physiquement l'insertion d'elus issus d'un ancien mandat.

### 2.4 Table `journal_activite`

Trace toutes les actions effectuees dans l'application (saisies, validations, rejets, deverrouillages).

| Colonne | Type | Description |
|---------|------|-------------|
| `id_journal` | INT AUTO_INCREMENT | Cle primaire |
| `id_utilisateur` | INT (FK) | Auteur de l'action |
| `action` | VARCHAR(50) | Type d'action (saisie_elus, validation_manager, rejet_manager...) |
| `table_cible` | VARCHAR(50) | Table concernee |
| `id_enregistrement` | INT | ID de l'enregistrement concerne |
| `details` | TEXT | Description libre |
| `date_action` | DATETIME | Horodatage |

---

## 3. Client Leger (PHP / Bootstrap 5)

### 3.1 Arborescence

```
client_leger/
├── config.php              # Connexion PDO, session, fonctions utilitaires
├── login.php               # Page d'identification (choix du poste + nom)
├── logout.php              # Destruction de session
├── index.php               # Tableau de bord (liste des communes paginee)
├── saisie_mairie.php       # Formulaire de saisie des elus
└── liberer.php             # Liberation d'un verrou sur une commune
```

### 3.2 Organisation MVC

Le Client Leger suit une approche **MVC simplifiee** adaptee a PHP procedural :

- **Modele** : Les requetes SQL preparees (PDO) dans chaque fichier PHP gerent l'acces aux donnees. La fonction `getConnexion()` dans `config.php` centralise la connexion.
- **Vue** : Le HTML/Bootstrap 5 genere dans chaque fichier PHP constitue la couche de presentation.
- **Controleur** : La logique metier (verification des verrous, validation des formulaires, filtres) est traitee dans le bloc PHP en haut de chaque fichier, avant le rendu HTML.

### 3.3 Gestion de la concurrence (Verrouillage pessimiste)

C'est le mecanisme central du Client Leger. Il empeche deux etudiants de saisir la meme commune simultanement.

**Principe** : Quand un etudiant clique sur "Saisir" pour une commune, le systeme :

1. Demarre une **transaction SQL**
2. Execute un `SELECT ... FOR UPDATE` sur la ligne de la commune, ce qui pose un **verrou exclusif** au niveau de la base de donnees
3. Verifie le statut actuel de la commune
4. Si le statut est `a_faire`, le passe a `en_cours` avec l'ID de l'utilisateur et l'horodatage
5. Valide la transaction (`COMMIT`)

```php
// Extrait de saisie_mairie.php
$pdo->beginTransaction();

// Verrou exclusif sur la ligne
$stmt = $pdo->prepare("SELECT * FROM communes WHERE id_commune = :id FOR UPDATE");
$stmt->execute([':id' => $id_commune]);
$commune = $stmt->fetch();

// Verification du statut
if (in_array($commune['statut_traitement'], ['saisie', 'validee'])) {
    $pdo->rollBack();
    $erreur = "Cette commune a deja ete saisie ou validee.";
} elseif ($commune['statut_traitement'] === 'en_cours'
    && $commune['id_utilisateur_lock'] != $id_utilisateur) {
    $pdo->rollBack();
    $erreur = "Commune en cours de saisie par un autre poste.";
} else {
    // Verrouillage
    $stmt = $pdo->prepare("UPDATE communes SET statut_traitement = 'en_cours',
                           id_utilisateur_lock = :uid, date_lock = NOW()
                           WHERE id_commune = :id");
    $stmt->execute([':uid' => $id_utilisateur, ':id' => $id_commune]);
    $pdo->commit();
}
```

**Timeout automatique** : Les verrous sont automatiquement liberes apres 30 minutes d'inactivite via la fonction `libererVerrousExpires()` appelee a chaque chargement de `index.php`.

### 3.4 Filtrage par departement (Segregation)

Chaque poste de travail a des departements attribues (colonne `departements_assignes` dans `utilisateurs`). La requete SQL de `index.php` ajoute dynamiquement une clause `WHERE c.departement IN (...)` avec des parametres prepares pour chaque departement assigne.

Si aucun departement n'est assigne, l'interface affiche un message d'alerte invitant l'etudiant a contacter le manager.

### 3.5 Filtrage par tranche de population

Un filtre deroulant permet de selectionner parmi 7 tranches predefinies. La requete SQL ajoute des clauses `AND c.population >= :pop_min AND c.population < :pop_max` selon la tranche choisie.

Le tri par defaut est `ORDER BY c.population DESC` pour traiter en priorite les grandes villes, conformement a la strategie de la mutuelle.

### 3.6 Pagination

Avec 34 969 communes, l'affichage est pagine par lots de 50. Le composant de pagination Bootstrap conserve tous les filtres actifs (recherche, statut, population) dans l'URL via `http_build_query()`.

---

## 4. Client Lourd (Python / CustomTkinter)

### 4.1 Architecture MVC

Le fichier `main.py` est structure en trois classes distinctes :

```python
class Modele:       # Acces aux donnees (requetes MySQL)
class Vue:          # Interface graphique (CustomTkinter + ttk.Treeview)
class Controleur:   # Orchestration (logique metier, evenements)
```

**Flux d'execution** :
1. Le `Controleur` instancie le `Modele` et tente la connexion
2. En cas de succes, il instancie la `Vue`
3. Il connecte les evenements (clics, recherche, changement d'onglet) aux methodes du `Modele`
4. Il lance la boucle principale `mainloop()`

### 4.2 Bibliotheques utilisees

| Bibliotheque | Version | Role |
|-------------|---------|------|
| `customtkinter` | 5.2+ | Framework d'interface graphique moderne (surcouche de Tkinter) |
| `mysql-connector-python` | 9.0+ | Connecteur MySQL officiel Oracle |
| `csv` | stdlib | Generation des fichiers CSV d'export |
| `tkinter.ttk` | stdlib | Widget Treeview pour les tableaux de donnees |
| `tkinter.messagebox` | stdlib | Boites de dialogue de confirmation |
| `tkinter.filedialog` | stdlib | Dialogue de sauvegarde de fichier |

### 4.3 Module d'export CSV

L'export genere un fichier CSV compatible Excel avec les specifications suivantes :

- **Encodage** : UTF-8 avec BOM (`utf-8-sig`). Le BOM (Byte Order Mark) est un marqueur de 3 octets (`EF BB BF`) en debut de fichier qui permet a Microsoft Excel de detecter automatiquement l'encodage UTF-8 et d'afficher correctement les caracteres accentues.
- **Separateur** : Point-virgule (`;`) au lieu de la virgule, car Excel en version francaise utilise le point-virgule comme delimiteur par defaut.
- **Contenu** : Uniquement les communes au statut `validee` et leurs elus du mandat 2026.

```python
with open(chemin, 'w', newline='', encoding='utf-8-sig') as f:
    writer = csv.DictWriter(f, fieldnames=cols, delimiter=';')
    writer.writeheader()
    for row in rows:
        writer.writerow(cleaned_row)
```

### 4.4 Barre de recherche dynamique

Le champ de recherche de l'onglet Validation utilise un `trace_add` sur la variable `StringVar`. A chaque frappe clavier, le callback filtre la liste en cache (`_communes_cache`) sans re-interroger la base de donnees, ce qui rend le filtrage instantane.

### 4.5 Multi-selection et moderation

Le `Treeview` de l'onglet Validation est configure en `selectmode='extended'`, ce qui permet la selection multiple via **Ctrl+clic** ou **Shift+clic**. Les actions "Valider" et "Rejeter" traitent toutes les lignes selectionnees en une seule transaction.

Lors d'un rejet, une fenetre modale (`CTkToplevel`) propose 4 motifs predefinis et un champ libre. Le motif est enregistre dans la table `journal_activite`.

---

## 5. Procedure d'installation

### 5.1 Prerequis

- **macOS** avec MAMP installe
- **Python 3.13** via Homebrew (`brew install python@3.13 python-tk@3.13`)

### 5.2 Configuration MAMP

1. Ouvrir MAMP et noter les ports configures (Apache et MySQL)
2. Demarrer les serveurs Apache et MySQL

### 5.3 Creation de la base de donnees

1. Acceder a phpMyAdmin : `http://localhost:<port_apache>/phpMyAdmin`
2. Importer le fichier `database/init_lacarel.sql`
3. Verifier que la base `lacarel_prospection` apparait avec les 4 tables

### 5.4 Import des communes

```bash
/Applications/MAMP/bin/php/php8.3.14/bin/php database/import_communes.php
```

Ce script interroge l'API `geo.api.gouv.fr` et insere les ~35 000 communes.

### 5.5 Configuration du Client Leger

Editer `client_leger/config.php` et ajuster le port MySQL si necessaire :

```php
define('DB_PORT', '3307');  // Adapter selon la config MAMP
```

Acceder a l'application : `http://localhost:<port_apache>/Client%20leger%20E5/client_leger/login.php`

### 5.6 Configuration du Client Lourd

```bash
cd client_lourd
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 main.py
```

Ajuster le port dans `main.py` si necessaire :

```python
DB_CONFIG = {
    'port': 3307,  # Adapter selon la config MAMP
}
```
