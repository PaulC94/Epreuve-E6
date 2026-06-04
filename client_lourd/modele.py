import mysql.connector

DB_CONFIG = {
    'host': '127.0.0.1',
    'port': 3307,
    'database': 'lacarel_prospection',
    'user': 'root',
    'password': 'root',
}

class Modele:

    def __init__(self):
        self.conn = None

    def connecter(self):
        self.conn = mysql.connector.connect(**DB_CONFIG)

    def get_cursor(self):
        try:
            self.conn.ping(reconnect=True)
        except (mysql.connector.Error, AttributeError):
            self.connecter()
        return self.conn.cursor(dictionary=True)

    def get_kpi(self):
        cur = self.get_cursor()
        cur.execute("SELECT statut_traitement, COUNT(*) as nb FROM communes GROUP BY statut_traitement")
        stats = {r['statut_traitement']: r['nb'] for r in cur.fetchall()}
        cur.close()
        return stats

    def get_classement(self):
        cur = self.get_cursor()
        cur.execute("""
            SELECT
                u.login,
                COUNT(CASE WHEN c.statut_traitement = 'saisie' THEN 1 END) AS saisies,
                COUNT(CASE WHEN c.statut_traitement = 'validee' THEN 1 END) AS validees,
                COUNT(c.id_commune) AS total
            FROM utilisateurs u
            LEFT JOIN (
                SELECT DISTINCT saisi_par, id_commune FROM elus
            ) AS es ON es.saisi_par = u.id_utilisateur
            LEFT JOIN communes c ON c.id_commune = es.id_commune
                AND c.statut_traitement IN ('saisie', 'validee')
            WHERE u.role = 'saisie'
            GROUP BY u.id_utilisateur, u.login
            ORDER BY total DESC, validees DESC
        """)
        rows = cur.fetchall()
        cur.close()
        return rows

    def get_communes_a_valider(self):
        cur = self.get_cursor()
        cur.execute("""
            SELECT
                c.id_commune, c.nom_commune, c.code_postal,
                c.departement, c.population, c.date_derniere_modif,
                COUNT(e.id_elu) AS nb_elus,
                MAX(u.login) AS saisi_par
            FROM communes c
            LEFT JOIN elus e ON c.id_commune = e.id_commune
            LEFT JOIN utilisateurs u ON e.saisi_par = u.id_utilisateur
            WHERE c.statut_traitement = 'saisie'
            GROUP BY c.id_commune, c.nom_commune, c.code_postal,
                     c.departement, c.population, c.date_derniere_modif
            ORDER BY c.population DESC
        """)
        rows = cur.fetchall()
        cur.close()
        return rows

    def get_elus(self, id_commune):
        cur = self.get_cursor()
        cur.execute("""
            SELECT civilite, nom, prenom, fonction, email, telephone
            FROM elus WHERE id_commune = %s
            ORDER BY FIELD(fonction, 'Maire', 'Adjoint', 'Conseiller'), nom
        """, (id_commune,))
        rows = cur.fetchall()
        cur.close()
        return rows

    def valider_communes(self, ids):
        cur = self.get_cursor()
        for id_c in ids:
            cur.execute("UPDATE communes SET statut_traitement='validee', date_derniere_modif=NOW() WHERE id_commune=%s AND statut_traitement='saisie'", (id_c,))
            cur.execute("UPDATE elus SET valide_par=1, date_validation=NOW() WHERE id_commune=%s AND valide_par IS NULL", (id_c,))
            cur.execute("INSERT INTO journal_activite (id_utilisateur,action,table_cible,id_enregistrement,details) VALUES (1,'validation_manager','communes',%s,'Validee via Client Lourd')", (id_c,))
        self.conn.commit()
        cur.close()

    def rejeter_communes(self, ids, motif):
        cur = self.get_cursor()
        for id_c in ids:
            cur.execute("DELETE FROM elus WHERE id_commune=%s", (id_c,))
            cur.execute("UPDATE communes SET statut_traitement='a_faire', id_utilisateur_lock=NULL, date_lock=NULL, date_derniere_modif=NOW() WHERE id_commune=%s", (id_c,))
            cur.execute("INSERT INTO journal_activite (id_utilisateur,action,table_cible,id_enregistrement,details) VALUES (1,'rejet_manager','communes',%s,%s)", (id_c, f'Rejet: {motif}'))
        self.conn.commit()
        cur.close()

    def get_communes_verrouilees(self):
        cur = self.get_cursor()
        cur.execute("""
            SELECT c.id_commune, c.nom_commune, MAX(u.login) AS login
            FROM communes c
            LEFT JOIN utilisateurs u ON c.id_utilisateur_lock = u.id_utilisateur
            WHERE c.statut_traitement = 'en_cours'
            GROUP BY c.id_commune, c.nom_commune
        """)
        rows = cur.fetchall()
        cur.close()
        return rows

    def forcer_deverrouillage(self):
        cur = self.get_cursor()
        cur.execute("UPDATE communes SET statut_traitement='a_faire', id_utilisateur_lock=NULL, date_lock=NULL WHERE statut_traitement='en_cours'")
        nb = cur.rowcount
        cur.execute("INSERT INTO journal_activite (id_utilisateur,action,table_cible,id_enregistrement,details) VALUES (1,'deverrouillage_force','communes',NULL,%s)", (f'{nb} commune(s) deverrouillee(s)',))
        self.conn.commit()
        cur.close()
        return nb

    def get_donnees_export(self):
        cur = self.get_cursor()
        cur.execute("""
            SELECT
                c.nom_commune AS Commune, c.code_postal AS 'Code Postal',
                c.departement AS Departement, c.code_insee AS 'Code INSEE',
                c.population AS Population,
                e.civilite AS Civilite, e.nom AS Nom, e.prenom AS Prenom,
                e.fonction AS Fonction, e.email AS Email,
                e.telephone AS Telephone, e.mandat_annee AS Mandat,
                e.date_validation AS 'Date Validation'
            FROM elus e
            JOIN communes c ON e.id_commune = c.id_commune
            WHERE c.statut_traitement = 'validee'
            ORDER BY c.population DESC, c.nom_commune,
                     FIELD(e.fonction, 'Maire', 'Adjoint', 'Conseiller')
        """)
        rows = cur.fetchall()
        cols = [d[0] for d in cur.description]
        cur.close()
        return cols, rows

    def get_apercu_export(self):
        cur = self.get_cursor()
        cur.execute("""
            SELECT
                c.nom_commune, c.code_postal, c.departement, c.population,
                MAX(CASE WHEN e.fonction='Maire'
                    THEN CONCAT(e.civilite,' ',e.prenom,' ',e.nom) END) AS maire,
                MAX(CASE WHEN e.fonction='Maire' THEN e.email END) AS email_maire,
                SUM(CASE WHEN e.fonction='Adjoint' THEN 1 ELSE 0 END) AS nb_adjoints
            FROM communes c
            JOIN elus e ON c.id_commune = e.id_commune
            WHERE c.statut_traitement = 'validee'
            GROUP BY c.id_commune, c.nom_commune, c.code_postal,
                     c.departement, c.population
            ORDER BY c.population DESC
        """)
        rows = cur.fetchall()
        cur.close()
        return rows
