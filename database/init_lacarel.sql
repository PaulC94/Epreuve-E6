-- =============================================================
-- Muni-Prospection LAcarel - Script d'initialisation
-- BTS SIO - Epreuve E5
-- Base de donnees centralisee pour la saisie des elus 2026
-- =============================================================

CREATE DATABASE IF NOT EXISTS lacarel_prospection
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE lacarel_prospection;

-- -------------------------------------------------------------
-- Table des utilisateurs (les 12 etudiants + manager)
-- -------------------------------------------------------------
CREATE TABLE IF NOT EXISTS utilisateurs (
    id_utilisateur  INT AUTO_INCREMENT PRIMARY KEY,
    login           VARCHAR(50)  NOT NULL UNIQUE,
    mot_de_passe    VARCHAR(255) NOT NULL,
    nom             VARCHAR(100) NOT NULL,
    prenom          VARCHAR(100) NOT NULL,
    role            ENUM('saisie', 'manager') NOT NULL DEFAULT 'saisie',
    actif           TINYINT(1) NOT NULL DEFAULT 1,
    date_creation   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- -------------------------------------------------------------
-- Table des communes
-- Statut de traitement pour gerer la concurrence entre etudiants
-- -------------------------------------------------------------
CREATE TABLE IF NOT EXISTS communes (
    id_commune          INT AUTO_INCREMENT PRIMARY KEY,
    code_insee          VARCHAR(5)  NOT NULL UNIQUE,
    nom_commune         VARCHAR(150) NOT NULL,
    code_postal         VARCHAR(5)  NOT NULL,
    departement         VARCHAR(3)  NOT NULL,
    population          INT DEFAULT NULL,

    -- Controle de concurrence et traitement
    statut_traitement   ENUM('a_faire', 'en_cours', 'saisie', 'validee')
                        NOT NULL DEFAULT 'a_faire',
    id_utilisateur_lock INT DEFAULT NULL,
    date_lock           DATETIME DEFAULT NULL,
    date_derniere_modif DATETIME DEFAULT NULL,

    CONSTRAINT fk_commune_utilisateur
        FOREIGN KEY (id_utilisateur_lock) REFERENCES utilisateurs(id_utilisateur)
        ON DELETE SET NULL
) ENGINE=InnoDB;

-- Index pour recherches frequentes
CREATE INDEX idx_commune_statut ON communes(statut_traitement);
CREATE INDEX idx_commune_dept   ON communes(departement);

-- -------------------------------------------------------------
-- Table des elus
-- Contrainte stricte : mandat_annee doit etre 2026
-- -------------------------------------------------------------
CREATE TABLE IF NOT EXISTS elus (
    id_elu              INT AUTO_INCREMENT PRIMARY KEY,
    id_commune          INT NOT NULL,
    civilite            ENUM('M.', 'Mme') NOT NULL,
    nom                 VARCHAR(100) NOT NULL,
    prenom              VARCHAR(100) NOT NULL,
    fonction            ENUM('Maire', 'Adjoint', 'Conseiller') NOT NULL,
    email               VARCHAR(255) DEFAULT NULL,
    telephone           VARCHAR(20)  DEFAULT NULL,

    -- Controle de mandat - CONTRAINTE CRITIQUE
    mandat_annee        YEAR NOT NULL,
    mandat_fin          YEAR NOT NULL DEFAULT 2032,

    -- Tracabilite
    saisi_par           INT DEFAULT NULL,
    date_saisie         DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    valide_par          INT DEFAULT NULL,
    date_validation     DATETIME DEFAULT NULL,

    CONSTRAINT fk_elu_commune
        FOREIGN KEY (id_commune) REFERENCES communes(id_commune),
    CONSTRAINT fk_elu_saisie
        FOREIGN KEY (saisi_par) REFERENCES utilisateurs(id_utilisateur),
    CONSTRAINT fk_elu_validation
        FOREIGN KEY (valide_par) REFERENCES utilisateurs(id_utilisateur),

    -- Empeche la saisie de mandats anterieurs a 2026
    CONSTRAINT chk_mandat_annee
        CHECK (mandat_annee >= 2026)
) ENGINE=InnoDB;

CREATE INDEX idx_elu_commune  ON elus(id_commune);
CREATE INDEX idx_elu_fonction ON elus(fonction);

-- -------------------------------------------------------------
-- Journal d'activite pour tracabilite complete
-- -------------------------------------------------------------
CREATE TABLE IF NOT EXISTS journal_activite (
    id_journal      INT AUTO_INCREMENT PRIMARY KEY,
    id_utilisateur  INT NOT NULL,
    action          VARCHAR(50) NOT NULL,
    table_cible     VARCHAR(50) NOT NULL,
    id_enregistrement INT DEFAULT NULL,
    details         TEXT DEFAULT NULL,
    date_action     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_journal_utilisateur
        FOREIGN KEY (id_utilisateur) REFERENCES utilisateurs(id_utilisateur)
) ENGINE=InnoDB;

-- -------------------------------------------------------------
-- Donnees initiales
-- -------------------------------------------------------------

-- Compte manager
INSERT INTO utilisateurs (login, mot_de_passe, nom, prenom, role)
VALUES ('manager', '$2y$10$8KzQxH5Z5v5Z5v5Z5v5Z5eDefaultHashToBeChanged', 'Dupont', 'Marie', 'manager');

-- 6 comptes etudiants (postes partages)
INSERT INTO utilisateurs (login, mot_de_passe, nom, prenom, role) VALUES
('poste1', '$2y$10$8KzQxH5Z5v5Z5v5Z5v5Z5eDefaultHashToBeChanged', 'Poste', '1', 'saisie'),
('poste2', '$2y$10$8KzQxH5Z5v5Z5v5Z5v5Z5eDefaultHashToBeChanged', 'Poste', '2', 'saisie'),
('poste3', '$2y$10$8KzQxH5Z5v5Z5v5Z5v5Z5eDefaultHashToBeChanged', 'Poste', '3', 'saisie'),
('poste4', '$2y$10$8KzQxH5Z5v5Z5v5Z5v5Z5eDefaultHashToBeChanged', 'Poste', '4', 'saisie'),
('poste5', '$2y$10$8KzQxH5Z5v5Z5v5Z5v5Z5eDefaultHashToBeChanged', 'Poste', '5', 'saisie'),
('poste6', '$2y$10$8KzQxH5Z5v5Z5v5Z5v5Z5eDefaultHashToBeChanged', 'Poste', '6', 'saisie');

-- Quelques communes de test
INSERT INTO communes (code_insee, nom_commune, code_postal, departement, population) VALUES
('75056', 'Paris',             '75000', '75',  2161000),
('13055', 'Marseille',         '13000', '13',  873076),
('69123', 'Lyon',              '69000', '69',  522969),
('31555', 'Toulouse',          '31000', '31',  504078),
('06088', 'Nice',              '06000', '06',  342669),
('44109', 'Nantes',            '44000', '44',  320732),
('34172', 'Montpellier',       '34000', '34',  299096),
('67482', 'Strasbourg',        '67000', '67',  287228),
('33063', 'Bordeaux',          '33000', '33',  260958),
('59350', 'Lille',             '59000', '59',  236234);
