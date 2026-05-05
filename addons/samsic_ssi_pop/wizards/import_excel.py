import base64
import io
import logging

from odoo import models, fields, api, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

# Mapping zone names from Excel to standardized names
ZONE_MAPPING = {
    'agadir': 'Agadir',
    'casa': 'Casablanca',
    'casablanca': 'Casablanca',
    'layoune': 'Laayoune',
    'laayoune': 'Laayoune',
    'marrakech': 'Marrakech',
    'meknes': 'Meknès',
    'meknès': 'Meknès',
    'oujda': 'Oujda',
    'rabat': 'Rabat',
    'tanger': 'Tanger',
}

# Mapping type POP from Excel to selection values
TYPE_POP_MAPPING = {
    'mco': 'mco',
    'one': 'one',
    'oncf': 'oncf',
    'b2b': 'b2b',
    'dc': 'dc',
    'autre': 'autre',
}


def normalize_ok_nok(value):
    """Normalize OK/NOK values from Excel."""
    if not value:
        return 'nok'
    val = str(value).strip().lower()
    if val in ('ok', 'oui', 'yes', '1', 'true'):
        return 'ok'
    if val in ('na', 'n/a', '-'):
        return 'na'
    return 'nok'


def normalize_necessite_extension(value):
    """Normalize the necessite_extension field (3 states: ok / non / na).

    The standard normalize_ok_nok maps 'NON' to 'nok', losing the distinction
    between 'not needed' and 'not applicable'. This function preserves 'non'.
    """
    if not value:
        return 'na'
    val = str(value).strip().lower()
    if val in ('ok', 'oui', 'yes', '1', 'true'):
        return 'ok'
    if val in ('non', 'no', '0', 'false'):
        return 'non'
    return 'na'


class SsiWizardImportExcel(models.TransientModel):
    _name = 'ssi.wizard.import.excel'
    _description = "Assistant d'import Excel SSI"

    file_data = fields.Binary(string="Fichier Excel (.xlsx)", required=True)
    file_name = fields.Char(string="Nom du fichier")
    result_text = fields.Text(string="Résultat de l'import", readonly=True)
    state = fields.Selection([
        ('draft', 'Sélection fichier'),
        ('done', 'Import terminé'),
    ], default='draft')

    def action_import(self):
        self.ensure_one()
        try:
            import openpyxl
        except ImportError:
            raise UserError(_(
                "La bibliothèque 'openpyxl' n'est pas installée. "
                "Exécutez : pip install openpyxl"))

        if not self.file_data:
            raise UserError(_("Veuillez sélectionner un fichier Excel."))

        file_content = base64.b64decode(self.file_data)
        wb = openpyxl.load_workbook(io.BytesIO(file_content), data_only=True)

        counters = {
            'zones': 0,
            'pops': 0,
            'plans': 0,
            'reserves': 0,
            'receptions': 0,
            'supervisions': 0,
            'errors': [],
            'warnings': [],
        }

        zone_cache = {}
        pop_cache = {}

        # --- Import ETAT GLOBAL ---
        self._import_etat_global(wb, zone_cache, pop_cache, counters)
        # --- Import Plans POP ---
        self._import_plans(wb, pop_cache, counters)
        # --- Import Réserves Tuyauterie ---
        self._import_reserves(wb, pop_cache, counters)
        # --- Import Réception ---
        self._import_receptions(wb, pop_cache, counters)
        # --- Import Supervision ---
        self._import_supervision(wb, pop_cache, counters)

        result = self._format_result(counters)
        self.write({
            'result_text': result,
            'state': 'done',
        })

        return {
            'type': 'ir.actions.act_window',
            'res_model': self._name,
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }

    def _get_or_create_zone(self, zone_name, zone_cache, counters):
        """Get or create a zone from the name."""
        if not zone_name:
            return False
        zone_key = zone_name.strip().lower()
        if zone_key in zone_cache:
            return zone_cache[zone_key]

        mapped_name = ZONE_MAPPING.get(zone_key, zone_name.strip().title())
        zone = self.env['ssi.zone'].search([
            ('name', '=ilike', mapped_name)
        ], limit=1)
        if not zone:
            zone = self.env['ssi.zone'].create({
                'name': mapped_name,
                'code': mapped_name[:16].upper().replace(' ', ''),
            })
            counters['zones'] += 1
        zone_cache[zone_key] = zone.id
        return zone.id

    def _get_or_create_pop(self, pop_name, zone_id, type_pop_code, pop_cache, counters):
        """Get or create a POP site."""
        if not pop_name:
            return False
        pop_key = pop_name.strip()
        if pop_key in pop_cache:
            return pop_cache[pop_key]

        pop = self.env['ssi.pop.site'].search([
            ('name', '=', pop_key)
        ], limit=1)
        if not pop:
            type_pop_id = self._get_type_pop_id(type_pop_code)
            vals = {
                'name': pop_key,
                'zone_id': zone_id,
                'type_pop_id': type_pop_id,
            }
            pop = self.env['ssi.pop.site'].create(vals)
            counters['pops'] += 1
        pop_cache[pop_key] = pop.id
        return pop.id

    def _get_type_pop_id(self, value):
        """Get or create a type POP record from code."""
        # FIX #9: use 'AUTRE' (uppercase) consistently to avoid case-variant duplicates
        if not value:
            code = 'AUTRE'
        else:
            val = str(value).strip().lower()
            code = TYPE_POP_MAPPING.get(val, val.upper()) or 'AUTRE'
        type_rec = self.env['ssi.type.pop'].search([
            ('code', '=ilike', code)
        ], limit=1)
        if not type_rec:
            type_rec = self.env['ssi.type.pop'].create({
                'name': code,
                'code': code[:16].upper(),
            })
        return type_rec.id

    def _import_etat_global(self, wb, zone_cache, pop_cache, counters):
        """Import from ETAT GLOBAL sheet.

        The sheet has a double header:
          Row 1 → group labels  (Détection, Extinction incendie…)
          Row 2 → column names  (ZI, POP, TYPE POP…)
          Row 3+ → data

        Column mapping (0-based):
          0   ZI                        → zone
          1   POP                       → pop name
          2   TYPE POP                  → type POP code
          3   Statut global POP         → skip (calculated)
          4   Installation détection    → detection_installation
          5   Mise en service détection → detection_mise_en_service
          6   Statut détection          → skip (calculated)
          7   Nécessite extension       → necessite_extension
          8   Extension faite           → extension_faite
          9   Branchement bouteille     → branchement_bouteille
         10   Install. + Tuyauterie     → install_tuyauterie_bouteille
         11   Statut extinction         → skip (calculated)
         12   Supervision connecté      → skip (handled in supervision sheet)
         13   Réserves commentaire      → reserves_commentaire
         14   Cage sonore               → cage_sonore
         15   Asservissement clim       → asservissement_clim
         16   Nb bouteilles 60 kg       → nb_bouteilles_60kg
         17   Nb bouteilles 20 kg       → nb_bouteilles_20kg
         18   Quantité gaz (kg)         → qte_gaz_kg
         19   Plans approuvés           → etat_plans_approuves
        """
        sheet_names = ['ETAT GLOBAL', 'Etat Global', 'etat global']
        ws = None
        for sn in sheet_names:
            if sn in wb.sheetnames:
                ws = wb[sn]
                break
        if not ws:
            counters['warnings'].append("Feuille ETAT GLOBAL non trouvée.")
            return

        # FIX #1: skip the double header — data starts at row 3
        rows = list(ws.iter_rows(min_row=3, values_only=True))
        for i, row in enumerate(rows, start=3):
            try:
                if not row or not row[1]:
                    continue
                zone_name = str(row[0]).strip() if row[0] else ''
                pop_name = str(row[1]).strip() if row[1] else ''
                type_pop_code = str(row[2]).strip() if len(row) > 2 and row[2] else ''

                if not pop_name:
                    continue

                zone_id = self._get_or_create_zone(zone_name, zone_cache, counters)
                pop_id = self._get_or_create_pop(
                    pop_name, zone_id, type_pop_code, pop_cache, counters)

                if not pop_id:
                    continue

                pop = self.env['ssi.pop.site'].browse(pop_id)
                vals = {}

                # FIX #2: correct column indexes (shifted +1 vs original due to
                # extra "Statut global POP" column at index 3)
                if len(row) > 4:
                    vals['detection_installation'] = normalize_ok_nok(row[4])
                if len(row) > 5:
                    vals['detection_mise_en_service'] = normalize_ok_nok(row[5])
                # col 6: statut détection — skip (calculated field)
                if len(row) > 7:
                    # FIX #6: dedicated normalization preserves the 'non' value
                    vals['necessite_extension'] = normalize_necessite_extension(row[7])
                if len(row) > 8:
                    ext_val = normalize_ok_nok(row[8])
                    vals['extension_faite'] = ext_val if ext_val in ('ok', 'nok', 'na') else 'na'
                if len(row) > 9:
                    vals['branchement_bouteille'] = normalize_ok_nok(row[9])
                if len(row) > 10:
                    vals['install_tuyauterie_bouteille'] = normalize_ok_nok(row[10])
                # col 11: statut extinction — skip (calculated field)
                # col 12: supervision connecté — skip (handled in supervision sheet)
                if len(row) > 13 and row[13]:
                    vals['reserves_commentaire'] = str(row[13])
                if len(row) > 14 and row[14]:
                    vals['cage_sonore'] = str(row[14])
                if len(row) > 15 and row[15]:
                    vals['asservissement_clim'] = str(row[15])
                if len(row) > 16:
                    try:
                        vals['nb_bouteilles_60kg'] = int(row[16] or 0)
                    except (ValueError, TypeError):
                        pass
                if len(row) > 17:
                    try:
                        vals['nb_bouteilles_20kg'] = int(row[17] or 0)
                    except (ValueError, TypeError):
                        pass
                if len(row) > 18:
                    try:
                        vals['qte_gaz_kg'] = float(row[18] or 0)
                    except (ValueError, TypeError):
                        pass
                if len(row) > 19:
                    vals['etat_plans_approuves'] = normalize_ok_nok(row[19])

                if vals:
                    pop.write(vals)

            except Exception as e:
                counters['errors'].append(
                    "ETAT GLOBAL ligne %d : %s" % (i, str(e)))
                _logger.warning("Import ETAT GLOBAL ligne %d: %s", i, e)

    def _import_plans(self, wb, pop_cache, counters):
        """Import from Etat Plans POP sheet.

        Sheet structure:
          Rows 1-3 → empty
          Row 4    → headers (col 0-1 empty, col 2 Zone, col 3 POP, col 4 Type POP…)
          Row 5+   → data

        Column mapping (0-based):
          0   (vide)
          1   (vide)
          2   Zone
          3   POP code          → lookup key
          4   Type POP
          5   (autre)
          6   Plans approuvés   → etat_plans_approuves
        """
        sheet_names = ['Etat Plans POP', 'Plans POP', 'ETAT PLANS POP']
        ws = None
        for sn in sheet_names:
            if sn in wb.sheetnames:
                ws = wb[sn]
                break
        if not ws:
            counters['warnings'].append("Feuille Plans POP non trouvée.")
            return

        # FIX #4: data starts at row 5; POP code in col 3, plans state in col 6
        rows = list(ws.iter_rows(min_row=5, values_only=True))
        for i, row in enumerate(rows, start=5):
            try:
                if not row or len(row) <= 3 or not row[3]:
                    continue
                pop_name = str(row[3]).strip()
                pop_id = pop_cache.get(pop_name)
                if not pop_id:
                    pop = self.env['ssi.pop.site'].search(
                        [('name', '=ilike', pop_name)], limit=1)
                    if pop:
                        pop_id = pop.id
                        pop_cache[pop_name] = pop_id
                    else:
                        continue

                plan_approuve = normalize_ok_nok(row[6] if len(row) > 6 else '')
                self.env['ssi.pop.site'].browse(pop_id).write({
                    'etat_plans_approuves': 'ok' if plan_approuve == 'ok' else 'nok',
                })
                counters['plans'] += 1

            except Exception as e:
                counters['errors'].append(
                    "Plans ligne %d : %s" % (i, str(e)))

    def _import_reserves(self, wb, pop_cache, counters):
        """Import from Reserve Tuyauterie sheet.

        The sheet contains a 'POP - CODE' column holding the technical POP code
        (matching ssi.pop.site.name). This column is detected automatically from
        the header row and used as the primary lookup key.

        If 'POP - CODE' is not found in the header, the import falls back to
        column 0.

        Deduplication: existing open reserves with the same (pop_id, name) are
        skipped to prevent duplicates on re-import.
        """
        sheet_names = ['Reserve Tuyauterie', 'RESERVE TUYAUTERIE', 'Reserves']
        ws = None
        for sn in sheet_names:
            if sn in wb.sheetnames:
                ws = wb[sn]
                break
        if not ws:
            counters['warnings'].append("Feuille Reserve Tuyauterie non trouvée.")
            return

        # Detect column positions from header row (row 1)
        header = list(ws.iter_rows(min_row=1, max_row=1, values_only=True))[0]
        pop_code_col = None
        etat_col = None
        comment_col = None

        for idx, cell in enumerate(header):
            if not cell:
                continue
            cell_upper = str(cell).strip().upper()
            if 'POP' in cell_upper and ('CODE' in cell_upper or cell_upper.startswith('POP')):
                pop_code_col = idx
            elif cell_upper in ('ETAT', 'ÉTAT', 'CRITICITE', 'CRITICITÉ', 'NIVEAU'):
                etat_col = idx
            elif cell_upper in (
                'COMMENTAIRE', 'DESCRIPTION', 'RESERVE', 'RÉSERVE', 'OBSERVATION'
            ):
                comment_col = idx

        # Fallback positions if headers not recognized
        if pop_code_col is None:
            pop_code_col = 0
            counters['warnings'].append(
                "Colonne 'POP - CODE' non trouvée dans Reserve Tuyauterie — "
                "utilisation de la colonne 0 par défaut.")
        if etat_col is None:
            etat_col = 1
        if comment_col is None:
            comment_col = 2

        rows = list(ws.iter_rows(min_row=2, values_only=True))
        for i, row in enumerate(rows, start=2):
            try:
                if not row or len(row) <= pop_code_col or not row[pop_code_col]:
                    continue

                pop_name = str(row[pop_code_col]).strip()

                # Lookup POP in cache then DB
                pop_id = pop_cache.get(pop_name)
                if not pop_id:
                    pop = self.env['ssi.pop.site'].search(
                        [('name', '=ilike', pop_name)], limit=1)
                    if pop:
                        pop_id = pop.id
                        pop_cache[pop_name] = pop_id
                    else:
                        counters['warnings'].append(
                            "Réserves ligne %d : POP '%s' introuvable." % (i, pop_name))
                        continue

                criticite = 'normal'
                if len(row) > etat_col and row[etat_col]:
                    crit_val = str(row[etat_col]).strip().lower()
                    if 'critique' in crit_val or 'critical' in crit_val:
                        criticite = 'critique'

                commentaire = (
                    str(row[comment_col]).strip()
                    if len(row) > comment_col and row[comment_col]
                    else ''
                )
                categorie = self._detect_reserve_categorie(commentaire)
                reserve_name = commentaire[:256] if commentaire else "Réserve %s" % pop_name

                # FIX #7: deduplicate — skip if an identical open reserve already exists
                existing = self.env['ssi.reserve.tuyauterie'].search([
                    ('pop_id', '=', pop_id),
                    ('name', '=', reserve_name),
                    ('state', 'not in', ['resolue', 'annulee']),
                ], limit=1)
                if existing:
                    continue

                vals = {
                    'pop_id': pop_id,
                    'name': reserve_name,
                    'etat_criticite': criticite,
                    'commentaire': commentaire,
                    'categorie': categorie,
                    'state': 'ouverte',
                }
                self.env['ssi.reserve.tuyauterie'].create(vals)
                counters['reserves'] += 1

            except Exception as e:
                counters['errors'].append(
                    "Réserves ligne %d : %s" % (i, str(e)))

    def _detect_reserve_categorie(self, text):
        """Auto-detect reserve category from comment text."""
        if not text:
            return 'autre'
        text_lower = text.lower()
        if 'support' in text_lower or 'cadnier' in text_lower:
            return 'support_bouteille'
        if 'tuyauterie' in text_lower or 'galvanis' in text_lower:
            return 'tuyauterie'
        if 'certificat' in text_lower or 'charge gaz' in text_lower:
            return 'certificat_gaz'
        if 'diffuseur' in text_lower:
            return 'diffuseur'
        if 'pression' in text_lower or 'vide' in text_lower or 'bouteille' in text_lower:
            return 'pression'
        if 'peint' in text_lower or 'rouge' in text_lower:
            return 'peinture'
        if 'desinstall' in text_lower or 'désinstall' in text_lower or 'fm200' in text_lower:
            return 'desinstallation'
        return 'autre'

    def _import_receptions(self, wb, pop_cache, counters):
        """Import from Etat Réception sheet."""
        sheet_names = ['Etat Réception', 'Etat Reception', 'ETAT RECEPTION']
        ws = None
        for sn in sheet_names:
            if sn in wb.sheetnames:
                ws = wb[sn]
                break
        if not ws:
            counters['warnings'].append("Feuille Etat Réception non trouvée.")
            return

        rows = list(ws.iter_rows(min_row=2, values_only=True))
        for i, row in enumerate(rows, start=2):
            try:
                if not row or not row[1]:
                    continue
                pop_name = str(row[1]).strip()
                pop_id = pop_cache.get(pop_name)
                if not pop_id:
                    pop = self.env['ssi.pop.site'].search(
                        [('name', '=ilike', pop_name)], limit=1)
                    if pop:
                        pop_id = pop.id
                        pop_cache[pop_name] = pop_id
                    else:
                        continue

                etat = normalize_ok_nok(row[3] if len(row) > 3 else '')
                reception_state = 'ok' if etat == 'ok' else 'nok'

                pop_site = self.env['ssi.pop.site'].browse(pop_id)
                pop_site.write({'reception_state': reception_state})
                counters['receptions'] += 1

            except Exception as e:
                counters['errors'].append(
                    "Réceptions ligne %d : %s" % (i, str(e)))

    def _import_supervision(self, wb, pop_cache, counters):
        """Import from ETAT SUPERVISION sheet.

        Column mapping (0-based):
          0   ZI                    → (not imported)
          1   POP code              → lookup key
          2   TYPE POP              → (not imported)
          3   Adresse IP            → adresse_ip
          4   METRO                 → metro
          5   Port                  → port
          6   Plan réseau           → plan_reseau
          7   Raccordement PING     → raccordement_ping
          8   PING côté PORT        → ping_cote_port
          9   PING côté TFNET       → ping_cote_tfnet
         10   (autre)
         11   Port 10100/30001      → port_10100_30001
         12   ETAT connecté         → skip (calculated)
         13   ETAT supervision      → skip (calculated)
         14   Commentaire           → commentaire
        """
        sheet_names = ['ETAT SUPERVISION', 'Etat Supervision']
        ws = None
        for sn in sheet_names:
            if sn in wb.sheetnames:
                ws = wb[sn]
                break
        if not ws:
            counters['warnings'].append("Feuille ETAT SUPERVISION non trouvée.")
            return

        rows = list(ws.iter_rows(min_row=2, values_only=True))
        for i, row in enumerate(rows, start=2):
            try:
                if not row or not row[1]:
                    continue
                pop_name = str(row[1]).strip()
                pop_id = pop_cache.get(pop_name)
                if not pop_id:
                    pop = self.env['ssi.pop.site'].search(
                        [('name', '=ilike', pop_name)], limit=1)
                    if pop:
                        pop_id = pop.id
                        pop_cache[pop_name] = pop_id
                    else:
                        continue

                pop_site = self.env['ssi.pop.site'].browse(pop_id)
                vals = {
                    # FIX #8: guards use len(row) > n where n is the accessed index
                    # _clean_cell filtre les valeurs invalides Excel (#N/A, ***, etc.)
                    'adresse_ip': self._clean_cell(row[3] if len(row) > 3 else None, '0.0.0.0'),
                    'metro': self._clean_cell(row[4] if len(row) > 4 else None),
                    'port': self._clean_cell(row[5] if len(row) > 5 else None),
                    'plan_reseau': normalize_ok_nok(row[6]) if len(row) > 6 else 'nok',
                    'raccordement_ping': normalize_ok_nok(row[7]) if len(row) > 7 else 'nok',
                    'ping_cote_port': normalize_ok_nok(row[8]) if len(row) > 8 else 'nok',
                    'ping_cote_tfnet': normalize_ok_nok(row[9]) if len(row) > 9 else 'nok',
                    'port_10100_30001': normalize_ok_nok(row[11]) if len(row) > 11 else 'nok',
                    # FIX #5: commentaire is at col 14, not col 12
                    'commentaire': str(row[14]).strip() if len(row) > 14 and row[14] else '',
                }
                pop_site.write(vals)
                counters['supervisions'] += 1

            except Exception as e:
                counters['errors'].append(
                    "Supervision ligne %d : %s" % (i, str(e)))

    def _format_result(self, counters):
        """Format import results as text."""
        lines = [
            "=" * 50,
            "RÉSULTAT DE L'IMPORT",
            "=" * 50,
            "",
            "Enregistrements créés :",
            "  - Zones d'intervention : %d" % counters['zones'],
            "  - Sites POP : %d" % counters['pops'],
            "  - Plans POP : %d" % counters['plans'],
            "  - Réserves Tuyauterie : %d" % counters['reserves'],
            "  - Réceptions : %d" % counters['receptions'],
            "  - Supervisions : %d" % counters['supervisions'],
            "",
        ]

        if counters['warnings']:
            lines.append("Avertissements :")
            for w in counters['warnings']:
                lines.append("  ⚠ %s" % w)
            lines.append("")

        if counters['errors']:
            lines.append("Erreurs (%d) :" % len(counters['errors']))
            for e in counters['errors'][:50]:
                lines.append("  ✗ %s" % e)
            if len(counters['errors']) > 50:
                lines.append("  ... et %d autres erreurs" % (
                    len(counters['errors']) - 50))
        else:
            lines.append("Aucune erreur détectée.")

        return "\n".join(lines)

    def _clean_cell(self, val, default=''):
        """Filtre les valeurs de cellules Excel invalides (#N/A, ***, etc.)."""
        if not val:
            return default
        s = str(val).strip()
        return default if s in ('#N/A', 'N/A', '#REF!', '#VALUE!', '#DIV/0!', '***') else s

