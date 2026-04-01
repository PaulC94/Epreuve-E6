"""
Muni-Prospection LAcarel - Client Lourd (Manager)
BTS SIO - Epreuve E5

Architecture MVC :
  - Modele  : classe Modele (acces base de donnees, logique metier)
  - Vue     : classe Vue (interface CustomTkinter)
  - Controleur : classe Controleur (orchestration)
"""

import customtkinter as ctk
from tkinter import ttk, filedialog, messagebox
import csv
import os
from datetime import datetime

try:
    import mysql.connector
except ImportError:
    import sys
    print("Erreur : pip install mysql-connector-python")
    sys.exit(1)


# =============================================================
# CONFIGURATION
# =============================================================
DB_CONFIG = {
    'host': '127.0.0.1',
    'port': 3307,
    'database': 'lacarel_prospection',
    'user': 'root',
    'password': 'root',
}

COULEURS = {
    'primaire':     '#1a237e',
    'secondaire':   '#283593',
    'accent':       '#3f51b5',
    'fond':         '#f0f2f5',
    'carte':        '#ffffff',
    'texte':        '#333333',
    'texte_clair':  '#777777',
    'succes':       '#2e7d32',
    'warning':      '#f57c00',
    'danger':       '#c62828',
    'jaune':        '#ffab00',
    'bleu_clair':   '#e3f2fd',
    'info':         '#1565c0',
}


# =============================================================
# MODELE (Acces aux donnees)
# =============================================================
class Modele:
    """Couche d'acces a la base de donnees MySQL."""

    def __init__(self):
        self.conn = None

    def connecter(self):
        """Ouvre la connexion MySQL."""
        self.conn = mysql.connector.connect(**DB_CONFIG)

    def get_cursor(self):
        """Retourne un curseur, reconnecte si besoin."""
        try:
            self.conn.ping(reconnect=True)
        except (mysql.connector.Error, AttributeError):
            self.connecter()
        return self.conn.cursor(dictionary=True)

    # --- KPI ---
    def get_kpi(self):
        cur = self.get_cursor()
        cur.execute("SELECT statut_traitement, COUNT(*) as nb FROM communes GROUP BY statut_traitement")
        stats = {r['statut_traitement']: r['nb'] for r in cur.fetchall()}
        cur.close()
        return stats

    # --- Classement equipe ---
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

    # --- Communes a valider ---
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

    # --- Elus d'une commune ---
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

    # --- Valider ---
    def valider_communes(self, ids):
        cur = self.get_cursor()
        for id_c in ids:
            cur.execute("UPDATE communes SET statut_traitement='validee', date_derniere_modif=NOW() WHERE id_commune=%s AND statut_traitement='saisie'", (id_c,))
            cur.execute("UPDATE elus SET valide_par=1, date_validation=NOW() WHERE id_commune=%s AND valide_par IS NULL", (id_c,))
            cur.execute("INSERT INTO journal_activite (id_utilisateur,action,table_cible,id_enregistrement,details) VALUES (1,'validation_manager','communes',%s,'Validee via Client Lourd')", (id_c,))
        self.conn.commit()
        cur.close()

    # --- Rejeter ---
    def rejeter_communes(self, ids, motif):
        cur = self.get_cursor()
        for id_c in ids:
            cur.execute("DELETE FROM elus WHERE id_commune=%s", (id_c,))
            cur.execute("UPDATE communes SET statut_traitement='a_faire', id_utilisateur_lock=NULL, date_lock=NULL, date_derniere_modif=NOW() WHERE id_commune=%s", (id_c,))
            cur.execute("INSERT INTO journal_activite (id_utilisateur,action,table_cible,id_enregistrement,details) VALUES (1,'rejet_manager','communes',%s,%s)", (id_c, f'Rejet: {motif}'))
        self.conn.commit()
        cur.close()

    # --- Deverrouillage ---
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

    # --- Export ---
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


# =============================================================
# VUE (Interface graphique)
# =============================================================
class Vue(ctk.CTk):
    """Interface CustomTkinter du Client Lourd Manager."""

    def __init__(self):
        super().__init__()

        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        self.title("LAcarel - Client Manager - Muni-Prospection 2026")
        self.geometry("1200x780")
        self.minsize(1000, 650)

        self._creer_styles_treeview()
        self._creer_header()
        self._creer_onglets()
        self._creer_statusbar()

    # --- Styles Treeview ---
    def _creer_styles_treeview(self):
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('Custom.Treeview', font=('Helvetica', 11),
                        rowheight=30, background='white',
                        fieldbackground='white')
        style.configure('Custom.Treeview.Heading',
                        font=('Helvetica', 11, 'bold'),
                        background=COULEURS['bleu_clair'],
                        foreground=COULEURS['primaire'], padding=6)
        style.map('Custom.Treeview',
                  background=[('selected', '#bbdefb')],
                  foreground=[('selected', COULEURS['primaire'])])

    # --- Header + Navigation ---
    def _creer_header(self):
        header = ctk.CTkFrame(self, fg_color=COULEURS['primaire'],
                              height=55, corner_radius=0)
        header.pack(fill='x')
        header.pack_propagate(False)

        ctk.CTkLabel(
            header, text="\u2302  LAcarel \u2014 Espace Manager",
            font=ctk.CTkFont(size=18, weight='bold'),
            text_color='white'
        ).pack(side='left', padx=20)

        ctk.CTkLabel(
            header, text="\u26a0  Mandat 2026-2032",
            font=ctk.CTkFont(size=13, weight='bold'),
            text_color=COULEURS['jaune']
        ).pack(side='right', padx=20)

        # Barre de navigation (sous le header)
        self.nav_bar = ctk.CTkFrame(self, fg_color=COULEURS['secondaire'],
                                    height=50, corner_radius=0)
        self.nav_bar.pack(fill='x')
        self.nav_bar.pack_propagate(False)

        self.nav_buttons = {}
        nav_defs = [
            ('dashboard',  "\U0001F4CA  Tableau de Bord"),
            ('validation', "\u2714  Validation & Moderation"),
            ('export',     "\U0001F4E5  Export Commercial"),
        ]
        for key, label in nav_defs:
            btn = ctk.CTkButton(
                self.nav_bar, text=label,
                font=ctk.CTkFont(size=14, weight='bold'),
                fg_color='transparent', hover_color=COULEURS['accent'],
                text_color='white', height=40, corner_radius=6,
                command=lambda k=key: self._changer_onglet(k)
            )
            btn.pack(side='left', padx=6, pady=5)
            self.nav_buttons[key] = btn

    def _changer_onglet(self, key):
        """Change l'onglet actif et met a jour le style des boutons."""
        mapping = {
            'dashboard': "\U0001F4CA  Tableau de Bord",
            'validation': "\u2714  Validation & Moderation",
            'export': "\U0001F4E5  Export Commercial",
        }
        self.tabview.set(mapping[key])
        # Style actif / inactif
        for k, btn in self.nav_buttons.items():
            if k == key:
                btn.configure(fg_color=COULEURS['jaune'],
                              text_color=COULEURS['primaire'])
            else:
                btn.configure(fg_color='transparent',
                              text_color='white')
        self.controleur_ref.rafraichir_tout()

    # --- Onglets ---
    def _creer_onglets(self):
        self.tabview = ctk.CTkTabview(self, corner_radius=8,
                                      fg_color=COULEURS['fond'])
        self.tabview.pack(fill='both', expand=True, padx=12, pady=(6, 4))

        # Cacher le segmented button natif (on utilise notre nav_bar)
        self.tabview._segmented_button.pack_forget()

        self.tab_dashboard = self.tabview.add("\U0001F4CA  Tableau de Bord")
        self.tab_validation = self.tabview.add("\u2714  Validation & Moderation")
        self.tab_export = self.tabview.add("\U0001F4E5  Export Commercial")

        self._creer_tab_dashboard()
        self._creer_tab_validation()
        self._creer_tab_export()

    # --- Statusbar ---
    def _creer_statusbar(self):
        self.statusbar = ctk.CTkLabel(
            self, text="Connecte a lacarel_prospection",
            font=ctk.CTkFont(size=11),
            text_color=COULEURS['texte_clair'],
            fg_color=COULEURS['bleu_clair'], height=28,
            corner_radius=0, anchor='w', padx=12
        )
        self.statusbar.pack(fill='x', side='bottom')

    # ========================================================
    # ONGLET 1 : DASHBOARD
    # ========================================================
    def _creer_tab_dashboard(self):
        tab = self.tab_dashboard

        ctk.CTkLabel(tab, text="Vue d'ensemble de la campagne",
                     font=ctk.CTkFont(size=16, weight='bold'),
                     text_color=COULEURS['primaire']).pack(anchor='w', padx=16, pady=(12, 8))

        # KPI cards
        kpi_frame = ctk.CTkFrame(tab, fg_color='transparent')
        kpi_frame.pack(fill='x', padx=16, pady=(0, 12))

        self.kpi_widgets = {}
        kpi_defs = [
            ('total',    'Total communes', COULEURS['primaire']),
            ('a_faire',  'A faire',        COULEURS['texte_clair']),
            ('en_cours', 'En cours',       COULEURS['warning']),
            ('saisie',   'Saisies',        COULEURS['info']),
            ('validee',  'Validees',       COULEURS['succes']),
        ]
        for i, (key, label, color) in enumerate(kpi_defs):
            kpi_frame.columnconfigure(i, weight=1)
            card = ctk.CTkFrame(kpi_frame, fg_color=COULEURS['carte'],
                                corner_radius=10, border_width=1,
                                border_color='#e0e0e0')
            card.grid(row=0, column=i, padx=4, sticky='nsew')

            val_lbl = ctk.CTkLabel(card, text="0",
                                   font=ctk.CTkFont(size=30, weight='bold'),
                                   text_color=color)
            val_lbl.pack(pady=(14, 2))
            ctk.CTkLabel(card, text=label,
                         font=ctk.CTkFont(size=11),
                         text_color=COULEURS['texte_clair']).pack(pady=(0, 12))
            self.kpi_widgets[key] = val_lbl

        # Progression
        prog_frame = ctk.CTkFrame(tab, fg_color=COULEURS['carte'],
                                  corner_radius=10, border_width=1,
                                  border_color='#e0e0e0')
        prog_frame.pack(fill='x', padx=16, pady=(0, 12))

        ctk.CTkLabel(prog_frame, text="Progression globale",
                     font=ctk.CTkFont(size=12, weight='bold'),
                     text_color=COULEURS['primaire']).pack(anchor='w', padx=16, pady=(10, 4))

        self.progress_bar = ctk.CTkProgressBar(prog_frame, height=14,
                                               corner_radius=7,
                                               progress_color=COULEURS['succes'])
        self.progress_bar.pack(fill='x', padx=16, pady=(0, 2))
        self.progress_bar.set(0)

        self.progress_label = ctk.CTkLabel(
            prog_frame, text="0 %",
            font=ctk.CTkFont(size=12, weight='bold'),
            text_color=COULEURS['succes'])
        self.progress_label.pack(pady=(0, 10))

        # Classement
        team_frame = ctk.CTkFrame(tab, fg_color=COULEURS['carte'],
                                  corner_radius=10, border_width=1,
                                  border_color='#e0e0e0')
        team_frame.pack(fill='both', expand=True, padx=16, pady=(0, 8))

        ctk.CTkLabel(team_frame, text="\U0001F3C6  Classement de l'equipe",
                     font=ctk.CTkFont(size=13, weight='bold'),
                     text_color=COULEURS['primaire']).pack(anchor='w', padx=16, pady=(10, 6))

        cols_team = ('rang', 'poste', 'saisies', 'validees', 'total')
        self.tree_team = ttk.Treeview(team_frame, columns=cols_team,
                                      show='headings', height=6,
                                      style='Custom.Treeview')
        for col, txt, w in [('rang', '#', 50), ('poste', 'Poste', 220),
                            ('saisies', 'Saisies', 110), ('validees', 'Validees', 110),
                            ('total', 'Total traite', 110)]:
            self.tree_team.heading(col, text=txt)
            self.tree_team.column(col, width=w, anchor='center' if col != 'poste' else 'w')
        self.tree_team.pack(fill='both', expand=True, padx=12, pady=(0, 10))

        # Bouton rafraichir
        self.btn_refresh_dash = ctk.CTkButton(
            tab, text="\u21bb  Rafraichir", width=140,
            fg_color=COULEURS['accent'])
        self.btn_refresh_dash.pack(anchor='e', padx=16, pady=(0, 8))

    # ========================================================
    # ONGLET 2 : VALIDATION
    # ========================================================
    def _creer_tab_validation(self):
        tab = self.tab_validation

        # Titre + recherche
        top = ctk.CTkFrame(tab, fg_color='transparent')
        top.pack(fill='x', padx=16, pady=(12, 8))

        ctk.CTkLabel(top, text="Communes en attente de validation",
                     font=ctk.CTkFont(size=16, weight='bold'),
                     text_color=COULEURS['primaire']).pack(side='left')

        self.search_var = ctk.StringVar()
        self.search_entry = ctk.CTkEntry(
            top, placeholder_text="\U0001F50D  Rechercher commune ou code postal...",
            width=320, textvariable=self.search_var
        )
        self.search_entry.pack(side='right')

        # Tableau communes
        tree_container = ctk.CTkFrame(tab, fg_color=COULEURS['carte'],
                                      corner_radius=10, border_width=1,
                                      border_color='#e0e0e0')
        tree_container.pack(fill='both', expand=True, padx=16, pady=(0, 6))

        inner = ctk.CTkFrame(tree_container, fg_color='transparent')
        inner.pack(fill='both', expand=True, padx=8, pady=8)

        cols_val = ('id', 'commune', 'cp', 'dept', 'pop', 'nb_elus', 'saisi_par', 'date')
        self.tree_validation = ttk.Treeview(
            inner, columns=cols_val, show='headings', height=8,
            style='Custom.Treeview', selectmode='extended'  # multi-selection
        )
        for col, txt, w in [
            ('id', 'ID', 50), ('commune', 'Commune', 200), ('cp', 'CP', 70),
            ('dept', 'Dept.', 50), ('pop', 'Population', 100),
            ('nb_elus', 'Elus', 60), ('saisi_par', 'Saisi par', 110), ('date', 'Date', 130)
        ]:
            self.tree_validation.heading(col, text=txt)
            anc = 'center' if col not in ('commune', 'saisi_par') else 'w'
            self.tree_validation.column(col, width=w, anchor=anc)

        scrollbar = ttk.Scrollbar(inner, orient='vertical',
                                  command=self.tree_validation.yview)
        self.tree_validation.configure(yscrollcommand=scrollbar.set)
        self.tree_validation.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')

        # Detail elus
        detail_frame = ctk.CTkFrame(tab, fg_color=COULEURS['carte'],
                                    corner_radius=10, border_width=1,
                                    border_color='#e0e0e0')
        detail_frame.pack(fill='x', padx=16, pady=(0, 6))

        ctk.CTkLabel(detail_frame, text="Detail des elus",
                     font=ctk.CTkFont(size=12, weight='bold'),
                     text_color=COULEURS['primaire']).pack(anchor='w', padx=12, pady=(8, 4))

        cols_elus = ('civilite', 'nom', 'prenom', 'fonction', 'email', 'tel')
        self.tree_elus = ttk.Treeview(
            detail_frame, columns=cols_elus, show='headings', height=4,
            style='Custom.Treeview'
        )
        for col, txt, w in [
            ('civilite', 'Civ.', 50), ('nom', 'Nom', 150), ('prenom', 'Prenom', 120),
            ('fonction', 'Fonction', 100), ('email', 'Email', 220), ('tel', 'Tel.', 130)
        ]:
            self.tree_elus.heading(col, text=txt)
            self.tree_elus.column(col, width=w,
                                  anchor='center' if col in ('civilite', 'fonction') else 'w')
        self.tree_elus.pack(fill='x', padx=12, pady=(0, 8))

        # Boutons d'action
        btn_frame = ctk.CTkFrame(tab, fg_color='transparent')
        btn_frame.pack(fill='x', padx=16, pady=(0, 10))

        self.btn_valider = ctk.CTkButton(
            btn_frame, text="\u2714  Valider la selection",
            fg_color=COULEURS['succes'], hover_color='#388e3c',
            width=200, height=38, font=ctk.CTkFont(size=13, weight='bold'))
        self.btn_valider.pack(side='left', padx=(0, 8))

        self.btn_rejeter = ctk.CTkButton(
            btn_frame, text="\u2716  Rejeter la selection",
            fg_color=COULEURS['danger'], hover_color='#d32f2f',
            width=200, height=38, font=ctk.CTkFont(size=13, weight='bold'))
        self.btn_rejeter.pack(side='left', padx=(0, 8))

        sep = ctk.CTkFrame(btn_frame, width=2, height=30,
                           fg_color='#cccccc')
        sep.pack(side='left', padx=12)

        self.btn_unlock = ctk.CTkButton(
            btn_frame, text="\U0001F513  Forcer le deverrouillage",
            fg_color=COULEURS['warning'], hover_color='#ef6c00',
            text_color='white', width=230, height=38,
            font=ctk.CTkFont(size=13, weight='bold'))
        self.btn_unlock.pack(side='left')

        self.btn_refresh_val = ctk.CTkButton(
            btn_frame, text="\u21bb  Rafraichir", width=130,
            fg_color=COULEURS['accent'], height=38)
        self.btn_refresh_val.pack(side='right')

    # ========================================================
    # ONGLET 3 : EXPORT
    # ========================================================
    def _creer_tab_export(self):
        tab = self.tab_export

        ctk.CTkLabel(tab, text="Export des donnees validees",
                     font=ctk.CTkFont(size=16, weight='bold'),
                     text_color=COULEURS['primaire']).pack(anchor='w', padx=16, pady=(12, 4))

        ctk.CTkLabel(tab, text="Fichier CSV pour le service commercial \u2014 uniquement les communes validees, mandat 2026.",
                     font=ctk.CTkFont(size=12),
                     text_color=COULEURS['texte_clair']).pack(anchor='w', padx=16, pady=(0, 10))

        # Apercu
        apercu_frame = ctk.CTkFrame(tab, fg_color=COULEURS['carte'],
                                    corner_radius=10, border_width=1,
                                    border_color='#e0e0e0')
        apercu_frame.pack(fill='both', expand=True, padx=16, pady=(0, 8))

        ctk.CTkLabel(apercu_frame, text="Apercu des donnees exportables",
                     font=ctk.CTkFont(size=12, weight='bold'),
                     text_color=COULEURS['primaire']).pack(anchor='w', padx=12, pady=(10, 6))

        inner = ctk.CTkFrame(apercu_frame, fg_color='transparent')
        inner.pack(fill='both', expand=True, padx=8, pady=(0, 8))

        cols_exp = ('commune', 'cp', 'dept', 'pop', 'maire', 'adjoints', 'email')
        self.tree_export = ttk.Treeview(inner, columns=cols_exp,
                                        show='headings', height=12,
                                        style='Custom.Treeview')
        for col, txt, w in [
            ('commune', 'Commune', 200), ('cp', 'CP', 60), ('dept', 'Dept.', 50),
            ('pop', 'Population', 100), ('maire', 'Maire', 200),
            ('adjoints', 'Adjoints', 80), ('email', 'Email Maire', 220)
        ]:
            self.tree_export.heading(col, text=txt)
            self.tree_export.column(col, width=w,
                                    anchor='center' if col in ('cp', 'dept', 'adjoints') else 'w')

        scroll_exp = ttk.Scrollbar(inner, orient='vertical',
                                   command=self.tree_export.yview)
        self.tree_export.configure(yscrollcommand=scroll_exp.set)
        self.tree_export.pack(side='left', fill='both', expand=True)
        scroll_exp.pack(side='right', fill='y')

        # Barre du bas
        bottom = ctk.CTkFrame(tab, fg_color='transparent')
        bottom.pack(fill='x', padx=16, pady=(0, 10))

        self.export_info = ctk.CTkLabel(
            bottom, text="", font=ctk.CTkFont(size=12),
            text_color=COULEURS['texte_clair'])
        self.export_info.pack(side='left')

        self.export_progress = ctk.CTkProgressBar(bottom, width=200, height=12,
                                                  progress_color=COULEURS['succes'])
        self.export_progress.pack(side='left', padx=20)
        self.export_progress.set(0)
        self.export_progress.pack_forget()  # cache par defaut

        self.btn_export = ctk.CTkButton(
            bottom, text="\U0001F4E5  Exporter en CSV",
            fg_color=COULEURS['succes'], hover_color='#388e3c',
            width=200, height=40,
            font=ctk.CTkFont(size=14, weight='bold'))
        self.btn_export.pack(side='right')


# =============================================================
# CONTROLEUR (Orchestration)
# =============================================================
class Controleur:
    """Fait le lien entre le Modele et la Vue."""

    def __init__(self):
        self.modele = Modele()
        self.vue = None

        # Donnees en cache pour la recherche
        self._communes_cache = []

    def demarrer(self):
        """Point d'entree : connecte, cree la vue, bindge les evenements."""
        try:
            self.modele.connecter()
        except mysql.connector.Error as e:
            messagebox.showerror(
                "Erreur de connexion",
                f"Impossible de se connecter a la base de donnees.\n\n"
                f"Verifiez que MAMP est demarre.\n\n{e}")
            return

        self.vue = Vue()
        self.vue.controleur_ref = self
        self._connecter_evenements()
        # Mettre le premier onglet en surbrillance
        self.vue._changer_onglet('dashboard')
        self.rafraichir_tout()
        self.vue.mainloop()

    def _connecter_evenements(self):
        """Connecte les boutons et widgets aux actions."""
        v = self.vue

        # Dashboard
        v.btn_refresh_dash.configure(command=self.rafraichir_tout)

        # Validation
        v.btn_valider.configure(command=self.action_valider)
        v.btn_rejeter.configure(command=self.action_rejeter)
        v.btn_unlock.configure(command=self.action_deverrouiller)
        v.btn_refresh_val.configure(command=self.rafraichir_tout)
        v.tree_validation.bind('<<TreeviewSelect>>', self._on_select_commune)
        v.search_var.trace_add('write', self._on_recherche)

        # Export
        v.btn_export.configure(command=self.action_exporter)

        # Changement d'onglet
        # Navigation geree par nav_bar (voir Vue._changer_onglet)

    # --- Rafraichir ---
    def rafraichir_tout(self):
        self._charger_kpi()
        self._charger_classement()
        self._charger_validation()
        self._charger_apercu_export()
        self.vue.statusbar.configure(
            text=f"Derniere mise a jour : {datetime.now().strftime('%H:%M:%S')}"
        )

    def _charger_kpi(self):
        stats = self.modele.get_kpi()
        total = sum(stats.values())
        v = self.vue

        for key in ('total', 'a_faire', 'en_cours', 'saisie', 'validee'):
            val = total if key == 'total' else stats.get(key, 0)
            v.kpi_widgets[key].configure(text=f"{val:,}".replace(',', ' '))

        traites = stats.get('saisie', 0) + stats.get('validee', 0)
        pct = (traites / total) if total > 0 else 0
        v.progress_bar.set(pct)
        v.progress_label.configure(
            text=f"{pct * 100:.1f} %  ({traites:,} / {total:,} communes traitees)".replace(',', ' ')
        )

    def _charger_classement(self):
        rows = self.modele.get_classement()
        tree = self.vue.tree_team
        tree.delete(*tree.get_children())

        medailles = ['\U0001F947', '\U0001F948', '\U0001F949']
        for i, r in enumerate(rows):
            rang = medailles[i] if i < 3 else str(i + 1)
            tree.insert('', 'end', values=(
                rang, r['login'].upper(),
                r['saisies'], r['validees'], r['total']
            ))

    def _charger_validation(self):
        self._communes_cache = self.modele.get_communes_a_valider()
        self._afficher_communes_filtrees()

    def _afficher_communes_filtrees(self):
        tree = self.vue.tree_validation
        tree.delete(*tree.get_children())
        self.vue.tree_elus.delete(*self.vue.tree_elus.get_children())

        filtre = self.vue.search_var.get().lower().strip()

        for r in self._communes_cache:
            if filtre:
                nom = (r['nom_commune'] or '').lower()
                cp = (r['code_postal'] or '').lower()
                dept = (r['departement'] or '').lower()
                if filtre not in nom and filtre not in cp and filtre not in dept:
                    continue

            pop = f"{r['population']:,}".replace(',', ' ') if r['population'] else '-'
            date = r['date_derniere_modif'].strftime('%d/%m/%Y %H:%M') if r['date_derniere_modif'] else '-'
            tree.insert('', 'end', values=(
                r['id_commune'], r['nom_commune'], r['code_postal'],
                r['departement'], pop, r['nb_elus'],
                r['saisi_par'] or '-', date
            ))

    def _on_recherche(self, *args):
        self._afficher_communes_filtrees()

    def _on_select_commune(self, event):
        sel = self.vue.tree_validation.selection()
        if not sel:
            return
        # Afficher les elus de la premiere selection
        id_commune = self.vue.tree_validation.item(sel[0])['values'][0]
        elus = self.modele.get_elus(id_commune)
        tree = self.vue.tree_elus
        tree.delete(*tree.get_children())
        for e in elus:
            tree.insert('', 'end', values=(
                e['civilite'], e['nom'], e['prenom'],
                e['fonction'], e['email'] or '-', e['telephone'] or '-'
            ))

    # --- Actions ---
    def _get_selection_ids(self):
        """Retourne les IDs et noms des communes selectionnees."""
        sel = self.vue.tree_validation.selection()
        if not sel:
            messagebox.showwarning("Aucune selection",
                                   "Selectionnez une ou plusieurs communes.")
            return []
        items = []
        for s in sel:
            vals = self.vue.tree_validation.item(s)['values']
            items.append((vals[0], vals[1]))
        return items

    def action_valider(self):
        items = self._get_selection_ids()
        if not items:
            return

        noms = "\n".join(f"  \u2022 {nom}" for _, nom in items)
        if not messagebox.askyesno(
            "Confirmer la validation",
            f"Valider {len(items)} commune(s) ?\n\n{noms}\n\n"
            "Les donnees seront marquees comme validees\n"
            "et disponibles a l'export."
        ):
            return

        try:
            self.modele.valider_communes([id_c for id_c, _ in items])
            messagebox.showinfo("Validation reussie",
                                f"{len(items)} commune(s) validee(s) avec succes.")
            self.rafraichir_tout()
        except mysql.connector.Error as e:
            messagebox.showerror("Erreur", f"Erreur lors de la validation :\n{e}")

    def action_rejeter(self):
        items = self._get_selection_ids()
        if not items:
            return

        # Fenetre de dialogue pour le motif
        dialog = ctk.CTkToplevel(self.vue)
        dialog.title("Motif du rejet")
        dialog.geometry("480x300")
        dialog.resizable(False, False)
        dialog.transient(self.vue)
        dialog.grab_set()

        # Centrer
        dialog.update_idletasks()
        x = self.vue.winfo_x() + (self.vue.winfo_width() - 480) // 2
        y = self.vue.winfo_y() + (self.vue.winfo_height() - 300) // 2
        dialog.geometry(f"+{x}+{y}")

        noms = ", ".join(nom for _, nom in items)

        ctk.CTkLabel(dialog, text="Motif du rejet",
                     font=ctk.CTkFont(size=16, weight='bold'),
                     text_color=COULEURS['danger']).pack(pady=(16, 4))

        ctk.CTkLabel(dialog,
                     text=f"Commune(s) : {noms}",
                     font=ctk.CTkFont(size=11),
                     text_color=COULEURS['texte_clair'],
                     wraplength=440).pack(padx=20, pady=(0, 10))

        motif_var = ctk.StringVar(value="Erreur de saisie")

        # Motifs predefinis
        for motif in ["Erreur de saisie", "Donnees 2020 detectees",
                      "Informations incompletes", "Doublon detecte"]:
            ctk.CTkRadioButton(dialog, text=motif, variable=motif_var,
                               value=motif, font=ctk.CTkFont(size=12)
                               ).pack(anchor='w', padx=40, pady=3)

        ctk.CTkLabel(dialog, text="Ou saisir un motif personnalise :",
                     font=ctk.CTkFont(size=11),
                     text_color=COULEURS['texte_clair']).pack(anchor='w', padx=40, pady=(8, 2))

        custom_entry = ctk.CTkEntry(dialog, width=380,
                                    placeholder_text="Motif libre...")
        custom_entry.pack(padx=40)

        def confirmer_rejet():
            motif = custom_entry.get().strip() or motif_var.get()
            if not messagebox.askyesno(
                "Confirmer le rejet",
                f"Rejeter {len(items)} commune(s) ?\n\n"
                f"Motif : {motif}\n\n"
                "Les elus saisis seront supprimes et les communes\n"
                "remises dans la file d'attente.",
                parent=dialog
            ):
                return
            try:
                self.modele.rejeter_communes([id_c for id_c, _ in items], motif)
                dialog.destroy()
                messagebox.showinfo("Rejet effectue",
                                    f"{len(items)} commune(s) rejetee(s).\nMotif : {motif}")
                self.rafraichir_tout()
            except mysql.connector.Error as e:
                messagebox.showerror("Erreur", f"Erreur :\n{e}", parent=dialog)

        ctk.CTkButton(dialog, text="Confirmer le rejet",
                       fg_color=COULEURS['danger'], hover_color='#d32f2f',
                       font=ctk.CTkFont(size=13, weight='bold'),
                       command=confirmer_rejet).pack(pady=(12, 10))

    def action_deverrouiller(self):
        bloquees = self.modele.get_communes_verrouilees()

        if not bloquees:
            messagebox.showinfo("Aucun verrou",
                                "Aucune commune n'est actuellement verrouillee.")
            return

        details = "\n".join(
            f"  \u2022 {r['nom_commune']} (par {r['login'] or '?'})"
            for r in bloquees
        )
        if not messagebox.askyesno(
            "Forcer le deverrouillage",
            f"{len(bloquees)} commune(s) verrouillee(s) :\n\n{details}\n\n"
            "Deverrouiller toutes ces communes ?"
        ):
            return

        try:
            nb = self.modele.forcer_deverrouillage()
            messagebox.showinfo("Deverrouillage effectue",
                                f"{nb} commune(s) deverrouillee(s).")
            self.rafraichir_tout()
        except mysql.connector.Error as e:
            messagebox.showerror("Erreur", f"Erreur :\n{e}")

    def action_exporter(self):
        cols, rows = self.modele.get_donnees_export()

        if not rows:
            messagebox.showwarning("Aucune donnee",
                                   "Aucune commune validee a exporter.\n"
                                   "Validez d'abord des communes dans l'onglet Validation.")
            return

        nom_defaut = f"export_lacarel_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        chemin = filedialog.asksaveasfilename(
            title="Enregistrer l'export CSV",
            defaultextension=".csv", initialfile=nom_defaut,
            filetypes=[("Fichier CSV", "*.csv")]
        )
        if not chemin:
            return

        # Afficher la progression
        v = self.vue
        v.export_progress.pack(side='left', padx=20)
        v.export_progress.set(0)
        v.update()

        try:
            with open(chemin, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.DictWriter(f, fieldnames=cols, delimiter=';')
                writer.writeheader()
                total = len(rows)
                for i, row in enumerate(rows):
                    cleaned = {}
                    for k, val in row.items():
                        if isinstance(val, datetime):
                            cleaned[k] = val.strftime('%d/%m/%Y %H:%M')
                        elif val is None:
                            cleaned[k] = ''
                        else:
                            cleaned[k] = val
                    writer.writerow(cleaned)

                    if i % 50 == 0:
                        v.export_progress.set((i + 1) / total)
                        v.update()

            v.export_progress.set(1)
            v.update()

            messagebox.showinfo(
                "Export reussi",
                f"Fichier exporte avec succes !\n\n"
                f"  Chemin : {chemin}\n"
                f"  Lignes : {len(rows)} elu(s)\n"
                f"  Encodage : UTF-8 BOM\n"
                f"  Separateur : point-virgule (;)"
            )
        except IOError as e:
            messagebox.showerror("Erreur", f"Impossible d'ecrire :\n{e}")
        finally:
            v.export_progress.pack_forget()

    def _charger_apercu_export(self):
        rows = self.modele.get_apercu_export()
        tree = self.vue.tree_export
        tree.delete(*tree.get_children())

        for r in rows:
            pop = f"{r['population']:,}".replace(',', ' ') if r['population'] else '-'
            tree.insert('', 'end', values=(
                r['nom_commune'], r['code_postal'], r['departement'],
                pop, r['maire'] or '-', r['nb_adjoints'],
                r['email_maire'] or '-'
            ))

        self.vue.export_info.configure(
            text=f"{len(rows)} commune(s) validee(s) prete(s) a l'export."
        )


# =============================================================
# POINT D'ENTREE
# =============================================================
if __name__ == '__main__':
    ctrl = Controleur()
    ctrl.demarrer()
