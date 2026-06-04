import csv
import os
from datetime import datetime
from tkinter import messagebox, filedialog
import customtkinter as ctk
import mysql.connector

from modele import Modele
from vue import Vue, COULEURS


class Controleur:

    def __init__(self):
        self.modele = Modele()
        self.vue = None
        self._communes_cache = []

    def demarrer(self):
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

        self.vue._changer_onglet('dashboard')
        self.rafraichir_tout()
        self.vue.mainloop()

    def _connecter_evenements(self):
        v = self.vue
        v.btn_refresh_dash.configure(command=self.rafraichir_tout)
        v.btn_valider.configure(command=self.action_valider)
        v.btn_rejeter.configure(command=self.action_rejeter)
        v.btn_unlock.configure(command=self.action_deverrouiller)
        v.btn_refresh_val.configure(command=self.rafraichir_tout)
        v.tree_validation.bind('<<TreeviewSelect>>', self._on_select_commune)
        v.search_var.trace_add('write', self._on_recherche)
        v.btn_export.configure(command=self.action_exporter)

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
                cp  = (r['code_postal'] or '').lower()
                dept = (r['departement'] or '').lower()
                if filtre not in nom and filtre not in cp and filtre not in dept:
                    continue

            pop  = f"{r['population']:,}".replace(',', ' ') if r['population'] else '-'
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
        id_commune = self.vue.tree_validation.item(sel[0])['values'][0]
        elus = self.modele.get_elus(id_commune)
        tree = self.vue.tree_elus
        tree.delete(*tree.get_children())
        for e in elus:
            tree.insert('', 'end', values=(
                e['civilite'], e['nom'], e['prenom'],
                e['fonction'], e['email'] or '-', e['telephone'] or '-'
            ))

    def _get_selection_ids(self):
        sel = self.vue.tree_validation.selection()
        if not sel:
            messagebox.showwarning("Aucune selection",
                                   "Selectionnez une ou plusieurs communes.")
            return []
        return [(self.vue.tree_validation.item(s)['values'][0],
                 self.vue.tree_validation.item(s)['values'][1]) for s in sel]

    def action_valider(self):
        items = self._get_selection_ids()
        if not items:
            return

        noms = "\n".join(f"  • {nom}" for _, nom in items)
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

        dialog = ctk.CTkToplevel(self.vue)
        dialog.title("Motif du rejet")
        dialog.geometry("480x300")
        dialog.resizable(False, False)
        dialog.transient(self.vue)
        dialog.grab_set()

        dialog.update_idletasks()
        x = self.vue.winfo_x() + (self.vue.winfo_width()  - 480) // 2
        y = self.vue.winfo_y() + (self.vue.winfo_height() - 300) // 2
        dialog.geometry(f"+{x}+{y}")

        noms = ", ".join(nom for _, nom in items)

        ctk.CTkLabel(dialog, text="Motif du rejet",
                     font=ctk.CTkFont(size=16, weight='bold'),
                     text_color=COULEURS['danger']).pack(pady=(16, 4))

        ctk.CTkLabel(dialog, text=f"Commune(s) : {noms}",
                     font=ctk.CTkFont(size=11),
                     text_color=COULEURS['texte_clair'],
                     wraplength=440).pack(padx=20, pady=(0, 10))

        motif_var = ctk.StringVar(value="Erreur de saisie")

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
                f"Rejeter {len(items)} commune(s) ?\n\nMotif : {motif}\n\n"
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
            f"  • {r['nom_commune']} (par {r['login'] or '?'})"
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
