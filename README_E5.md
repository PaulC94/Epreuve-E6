# Muni-Prospection LAcarel - BTS SIO Epreuve E5

## Contexte

Suite aux elections municipales de 2026, la mutuelle LAcarel doit recenser les nouveaux elus (maires, adjoints, conseillers) pour ses activites de prospection. Une equipe de 12 etudiants travaille sur 6 postes partages pour saisir ces donnees.

**Enjeu critique** : les donnees des anciens mandats (2020) sont obsoletes. Prospecter un elu qui n'est plus en poste fait perdre toute credibilite a la mutuelle.

## Architecture

```
Client leger E5/
├── database/
│   └── init_lacarel.sql        # Script de creation de la base MySQL
├── client_leger/               # Application web (PHP/HTML/CSS)
│   ├── config.php              # Connexion PDO a MySQL (MAMP)
│   ├── index.php               # Liste des communes + recherche + filtres
│   ├── saisie_mairie.php       # Formulaire de saisie des elus
│   └── liberer.php             # Liberation du verrou sur une commune
├── client_lourd/               # Application desktop (Python)
│   └── main.py                 # Interface manager : validation + export CSV
└── README_E5.md
```

### Base de donnees centralisee (MySQL)

Les deux clients (leger et lourd) partagent la meme base `lacarel_prospection`. C'est le coeur du systeme : toutes les regles metier sont appliquees au niveau des donnees.

### Client leger (PHP) - Saisie

- Utilise par les 12 etudiants via un navigateur web
- Permet de rechercher une commune et de saisir ses elus
- Gere la concurrence d'acces (verrouillage des communes en cours de saisie)

### Client lourd (Python) - Supervision

- Utilise par le manager uniquement
- Permet de valider ou rejeter les saisies
- Exporte les donnees validees en CSV pour le service commercial

## Reponses aux 3 problematiques

### 1. Obsolescence et tracabilite des donnees

- Le champ `mandat_annee` est **contraint au niveau SQL** (`CHECK mandat_annee >= 2026`) : il est physiquement impossible d'inserer un elu d'un ancien mandat
- Le formulaire PHP impose la saisie de l'annee du document source et refuse toute valeur anterieure a 2026
- Chaque saisie est tracee : qui a saisi, quand, qui a valide

### 2. Concurrence et doublons (Client leger)

- Mecanisme de **verrouillage pessimiste** : quand un etudiant commence la saisie d'une commune, elle passe en statut `en_cours` avec son identifiant
- Les autres etudiants voient la commune comme **verrouillee** et ne peuvent pas la saisir
- Un timeout automatique (30 min) libere les verrous abandonnes
- `SELECT ... FOR UPDATE` au niveau SQL pour eviter les conditions de course

### 3. Supervision et validation (Client lourd)

- Le manager voit un tableau de bord avec les statistiques en temps reel
- Il peut lister toutes les communes `saisie` (en attente de validation)
- Pour chaque commune, il voit la liste des elus saisis
- Il peut **valider** (passage en `validee`) ou **rejeter** (remise en `a_faire`, suppression des elus)
- L'export CSV ne contient que les donnees **validees**

## Installation

### Prerequis

- MAMP (Apache + MySQL)
- PHP 7+ (inclus dans MAMP)
- Python 3 + `mysql-connector-python`

### Etapes

1. Demarrer MAMP
2. Importer `database/init_lacarel.sql` via phpMyAdmin (http://localhost:8888/phpMyAdmin)
3. Acceder au client leger : http://localhost:8888/Client%20leger%20E5/client_leger/
4. Pour le client lourd : `pip install mysql-connector-python` puis `python client_lourd/main.py`
