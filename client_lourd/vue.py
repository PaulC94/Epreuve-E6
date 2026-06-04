import customtkinter as ctk
from tkinter import ttk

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

class Vue(ctk.CTk):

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

    def _creer_header(self):
        header = ctk.CTkFrame(self, fg_color=COULEURS['primaire'],
                              height=55, corner_radius=0)
        header.pack(fill='x')
        header.pack_propagate(False)

        ctk.CTkLabel(
            header, text="⌂  LAcarel — Espace Manager",
            font=ctk.CTkFont(size=18, weight='bold'),
            text_color='white'
        ).pack(side='left', padx=20)

        ctk.CTkLabel(
            header, text="⚠  Mandat 2026-2032",
            font=ctk.CTkFont(size=13, weight='bold'),
            text_color=COULEURS['jaune']
        ).pack(side='right', padx=20)

        self.nav_bar = ctk.CTkFrame(self, fg_color=COULEURS['secondaire'],
                                    height=50, corner_radius=0)
        self.nav_bar.pack(fill='x')
        self.nav_bar.pack_propagate(False)

        self.nav_buttons = {}
        nav_defs = [
            ('dashboard',  "\U0001F4CA  Tableau de Bord"),
            ('validation', "✔  Validation & Moderation"),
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
        mapping = {
            'dashboard': "\U0001F4CA  Tableau de Bord",
            'validation': "✔  Validation & Moderation",
            'export': "\U0001F4E5  Export Commercial",
        }
        self.tabview.set(mapping[key])

        for k, btn in self.nav_buttons.items():
            if k == key:
                btn.configure(fg_color=COULEURS['jaune'],
                              text_color=COULEURS['primaire'])
            else:
                btn.configure(fg_color='transparent',
                              text_color='white')
        self.controleur_ref.rafraichir_tout()

    def _creer_onglets(self):
        self.tabview = ctk.CTkTabview(self, corner_radius=8,
                                      fg_color=COULEURS['fond'])
        self.tabview.pack(fill='both', expand=True, padx=12, pady=(6, 4))
        self.tabview._segmented_button.pack_forget()

        self.tab_dashboard = self.tabview.add("\U0001F4CA  Tableau de Bord")
        self.tab_validation = self.tabview.add("✔  Validation & Moderation")
        self.tab_export = self.tabview.add("\U0001F4E5  Export Commercial")

        self._creer_tab_dashboard()
        self._creer_tab_validation()
        self._creer_tab_export()

    def _creer_statusbar(self):
        self.statusbar = ctk.CTkLabel(
            self, text="Connecte a lacarel_prospection",
            font=ctk.CTkFont(size=11),
            text_color=COULEURS['texte_clair'],
            fg_color=COULEURS['bleu_clair'], height=28,
            corner_radius=0, anchor='w', padx=12
        )
        self.statusbar.pack(fill='x', side='bottom')

    def _creer_tab_dashboard(self):
        tab = self.tab_dashboard

        ctk.CTkLabel(tab, text="Vue d'ensemble de la campagne",
                     font=ctk.CTkFont(size=16, weight='bold'),
                     text_color=COULEURS['primaire']).pack(anchor='w', padx=16, pady=(12, 8))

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

        self.btn_refresh_dash = ctk.CTkButton(
            tab, text="↻  Rafraichir", width=140,
            fg_color=COULEURS['accent'])
        self.btn_refresh_dash.pack(anchor='e', padx=16, pady=(0, 8))

    def _creer_tab_validation(self):
        tab = self.tab_validation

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

        tree_container = ctk.CTkFrame(tab, fg_color=COULEURS['carte'],
                                      corner_radius=10, border_width=1,
                                      border_color='#e0e0e0')
        tree_container.pack(fill='both', expand=True, padx=16, pady=(0, 6))

        inner = ctk.CTkFrame(tree_container, fg_color='transparent')
        inner.pack(fill='both', expand=True, padx=8, pady=8)

        cols_val = ('id', 'commune', 'cp', 'dept', 'pop', 'nb_elus', 'saisi_par', 'date')
        self.tree_validation = ttk.Treeview(
            inner, columns=cols_val, show='headings', height=8,
            style='Custom.Treeview', selectmode='extended'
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

        btn_frame = ctk.CTkFrame(tab, fg_color='transparent')
        btn_frame.pack(fill='x', padx=16, pady=(0, 10))

        self.btn_valider = ctk.CTkButton(
            btn_frame, text="✔  Valider la selection",
            fg_color=COULEURS['succes'], hover_color='#388e3c',
            width=200, height=38, font=ctk.CTkFont(size=13, weight='bold'))
        self.btn_valider.pack(side='left', padx=(0, 8))

        self.btn_rejeter = ctk.CTkButton(
            btn_frame, text="✖  Rejeter la selection",
            fg_color=COULEURS['danger'], hover_color='#d32f2f',
            width=200, height=38, font=ctk.CTkFont(size=13, weight='bold'))
        self.btn_rejeter.pack(side='left', padx=(0, 8))

        sep = ctk.CTkFrame(btn_frame, width=2, height=30, fg_color='#cccccc')
        sep.pack(side='left', padx=12)

        self.btn_unlock = ctk.CTkButton(
            btn_frame, text="\U0001F513  Forcer le deverrouillage",
            fg_color=COULEURS['warning'], hover_color='#ef6c00',
            text_color='white', width=230, height=38,
            font=ctk.CTkFont(size=13, weight='bold'))
        self.btn_unlock.pack(side='left')

        self.btn_refresh_val = ctk.CTkButton(
            btn_frame, text="↻  Rafraichir", width=130,
            fg_color=COULEURS['accent'], height=38)
        self.btn_refresh_val.pack(side='right')

    def _creer_tab_export(self):
        tab = self.tab_export

        ctk.CTkLabel(tab, text="Export des donnees validees",
                     font=ctk.CTkFont(size=16, weight='bold'),
                     text_color=COULEURS['primaire']).pack(anchor='w', padx=16, pady=(12, 4))

        ctk.CTkLabel(tab, text="Fichier CSV pour le service commercial — uniquement les communes validees, mandat 2026.",
                     font=ctk.CTkFont(size=12),
                     text_color=COULEURS['texte_clair']).pack(anchor='w', padx=16, pady=(0, 10))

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
        self.export_progress.pack_forget()

        self.btn_export = ctk.CTkButton(
            bottom, text="\U0001F4E5  Exporter en CSV",
            fg_color=COULEURS['succes'], hover_color='#388e3c',
            width=200, height=40,
            font=ctk.CTkFont(size=14, weight='bold'))
        self.btn_export.pack(side='right')
