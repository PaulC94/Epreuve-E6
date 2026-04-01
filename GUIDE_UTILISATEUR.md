# Guide Utilisateur - Muni-Prospection LAcarel

**Projet** : Muni-Prospection LAcarel
**Epreuve** : BTS SIO - E5
**Date** : Avril 2026

---

## Partie 1 : Guide Etudiant (Client Leger - Web)

### 1.1 Se connecter

1. Ouvrir un navigateur web (Chrome, Firefox, Edge)
2. Acceder a l'adresse fournie par le responsable informatique
3. Sur la page de connexion, selectionner votre **poste de travail** (Poste 1 a Poste 6)
4. Saisir votre **nom complet** (prenom + nom) pour assurer la tracabilite des saisies
5. Cliquer sur **Se connecter**

### 1.2 Comprendre le tableau de bord

Une fois connecte, le tableau de bord affiche :

- **Vos departements assignes** : un bandeau bleu en haut de page liste les departements dont vous etes responsable. Vous ne verrez que les communes de ces departements.
- **Les statistiques** : 4 cartes indiquent le nombre de communes "A faire", "En cours", "Saisies" et "Validees" parmi vos departements.
- **Le tableau des communes** : liste paginee de toutes vos communes, triees par population decroissante (les plus grandes villes en premier).

### 1.3 Filtrer et rechercher

La barre de recherche offre trois filtres combinables :

| Filtre | Utilisation |
|--------|-------------|
| **Recherche textuelle** | Tapez un nom de ville, un code postal ou un code INSEE |
| **Statut** | Filtrez par "A faire", "En cours", "Saisie" ou "Validee" |
| **Tranche de population** | Filtrez par taille de commune (+ de 200 000 hab., 100 000 a 200 000, etc.) |

Pour reinitialiser les filtres, cliquez sur le bouton **X** a droite de la barre de recherche.

### 1.4 Les statuts des communes

| Badge | Signification | Action possible |
|-------|--------------|-----------------|
| **A faire** (gris) | Commune pas encore traitee | Cliquer sur "Saisir" |
| **En cours** (orange) | Un collegue travaille dessus en ce moment | Aucune - attendez qu'il termine |
| **Saisie** (bleu) | Elus saisis, en attente de validation par le manager | Aucune |
| **Validee** (vert) | Donnees verifiees et approuvees | Aucune |

### 1.5 Saisir les elus d'une commune

1. Dans le tableau, cliquez sur le bouton **Saisir** en face d'une commune au statut "A faire"
2. La commune est immediatement **verrouillee** a votre nom. Aucun autre etudiant ne peut la modifier.
3. Le formulaire de saisie s'affiche avec les informations de la commune.

**Remplir le formulaire :**

- **Annee du mandat** : Ce champ est pre-rempli a **2026**. Ne le modifiez que si necessaire. Le systeme refuse toute valeur inferieure a 2026.

> **IMPORTANT** : Assurez-vous que le document source que vous consultez concerne bien les elections de **2026**. Saisir des donnees d'un ancien mandat (2020) compromettrait la credibilite de la mutuelle LAcarel.

- **Elu n 1 - Maire** : Ce bloc est obligatoire. Renseignez la civilite, le nom, le prenom, et si possible l'email et le telephone.
- **Adjoint n 1 et n 2** : Deux blocs supplementaires sont pre-affiches. Remplissez-les si vous disposez des informations.
- **Ajouter un elu** : Cliquez sur le bouton bleu pour ajouter des conseillers ou adjoints supplementaires.

4. Cliquez sur **Enregistrer la saisie**
5. Un message vert confirme l'enregistrement. La commune passe au statut "Saisie".

**En cas d'erreur ou d'interruption** : Cliquez sur **Annuler** pour liberer la commune et la remettre au statut "A faire".

### 1.6 Se deconnecter

Cliquez sur le bouton **Deconnexion** en haut a droite de la barre de navigation.

### 1.7 Cas particuliers

- **"Cette commune est en cours de saisie par un autre poste"** : Un collegue travaille dessus. Reessayez plus tard ou choisissez une autre commune.
- **"Cette commune a deja ete saisie ou validee"** : La commune est deja traitee. Passez a la suivante.
- **Verrou bloque** : Si un collegue a ferme son navigateur sans terminer sa saisie, le verrou sera automatiquement libere apres 30 minutes. Le manager peut aussi le forcer depuis le Client Lourd.

---

## Partie 2 : Guide Manager (Client Lourd - Desktop)

### 2.1 Lancer l'application

Ouvrir un terminal et executer :

```bash
cd "/Applications/MAMP/htdocs/Client leger E5/client_lourd"
source venv/bin/activate
python3 main.py
```

L'application se connecte automatiquement a la base de donnees MySQL. Si MAMP n'est pas demarre, un message d'erreur s'affiche.

### 2.2 La barre de navigation

Trois boutons en haut de l'ecran permettent de naviguer entre les onglets :

| Onglet | Role |
|--------|------|
| **Tableau de Bord** | Vue globale des statistiques et classement de l'equipe |
| **Validation** | Verification et approbation des saisies des etudiants |
| **Export Commercial** | Generation du fichier CSV pour le service commercial |

L'onglet actif est mis en surbrillance jaune.

### 2.3 Onglet "Tableau de Bord"

Cet onglet offre une **vision globale** (tous departements confondus) :

- **5 indicateurs KPI** : Total des communes, nombre "A faire", "En cours", "Saisies" et "Validees"
- **Barre de progression** : Pourcentage de communes traitees (saisies + validees) sur le total
- **Classement de l'equipe** : Tableau montrant pour chaque poste le nombre de communes saisies, validees et le total. Les 3 premiers sont indiques par des medailles (or, argent, bronze)

Cliquez sur **Rafraichir** pour mettre a jour les donnees en temps reel.

### 2.4 Onglet "Validation & Moderation"

C'est l'onglet principal du manager. Il affiche uniquement les communes au statut **"Saisie"** (en attente de relecture).

**Verifier une saisie :**

1. Cliquez sur une commune dans le tableau du haut
2. Le tableau "Detail des elus" se remplit avec les elus saisis pour cette commune
3. Verifiez les informations (nom, prenom, fonction, email, telephone)

**Rechercher une commune :**

Utilisez le champ de recherche en haut a droite pour filtrer par nom de commune, code postal ou departement. Le filtrage est instantane.

**Valider une ou plusieurs communes :**

1. Selectionnez une ou plusieurs lignes (utilisez **Ctrl+clic** ou **Shift+clic** pour la multi-selection)
2. Cliquez sur **Valider la selection**
3. Confirmez dans la boite de dialogue
4. Les communes passent au statut "Validee" et deviennent exportables

**Rejeter une saisie :**

1. Selectionnez la ou les communes concernees
2. Cliquez sur **Rejeter la selection**
3. Une fenetre vous demande le **motif du rejet** :
   - Erreur de saisie
   - Donnees 2020 detectees
   - Informations incompletes
   - Doublon detecte
   - Ou un motif personnalise
4. Confirmez le rejet
5. Les elus saisis sont supprimes et la commune est remise au statut "A faire" pour une nouvelle saisie

**Forcer le deverrouillage :**

Si un etudiant a ferme son navigateur sans terminer sa saisie, la commune reste bloquee au statut "En cours". Pour la debloquer :

1. Cliquez sur **Forcer le deverrouillage**
2. La liste des communes verrouilees s'affiche avec le nom du poste responsable
3. Confirmez pour remettre toutes ces communes au statut "A faire"

### 2.5 Onglet "Export Commercial"

Cet onglet permet de generer le fichier final pour le service commercial.

**Apercu :**

Le tableau affiche les communes validees avec le nom du maire, le nombre d'adjoints et l'email du maire. Le compteur en bas indique le nombre total de communes exportables.

**Exporter :**

1. Cliquez sur **Exporter en CSV**
2. Choisissez l'emplacement et le nom du fichier dans la boite de dialogue
3. Une barre de progression s'affiche pendant la generation
4. Un message confirme le succes avec le chemin du fichier, le nombre de lignes et les details techniques

**Format du fichier CSV :**

| Propriete | Valeur |
|-----------|--------|
| Encodage | UTF-8 avec BOM (compatible Excel) |
| Separateur | Point-virgule (;) |
| Colonnes | Commune, Code Postal, Departement, Code INSEE, Population, Civilite, Nom, Prenom, Fonction, Email, Telephone, Mandat, Date Validation |

Le fichier peut etre ouvert directement dans Microsoft Excel sans probleme d'accents.
