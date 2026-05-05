

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class SsiPopSite(models.Model):
    _name = 'ssi.pop.site'
    _description = "Site POP / Data Center"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'zone_id, name'

    # --- Identification ---
    name = fields.Char(
        string="Code POP", required=True, size=64, tracking=True,
        help="Identifiant unique du site (ex. : AAM-ONE)")
    zone_id = fields.Many2one(
        'ssi.zone', string="Zone d'intervention", required=True,
        tracking=True, index=True)
    type_pop_id = fields.Many2one(
        'ssi.type.pop', string="Type de POP", required=True,
        tracking=True, index=True)
    active = fields.Boolean(default=True)

     # --- prediction ---
    risk_score = fields.Float(string="Score de risque", compute="_compute_risk_score", store=True)

    risk_level = fields.Selection([
        ('low', 'Faible'),
        ('medium', 'Moyen'),
        ('high', 'Élevé')
    ], compute="_compute_risk_score", store=True)

    # --- Détection Incendie ---
    detection_installation = fields.Selection([
        ('ok', 'OK'), ('nok', 'NOK'),
    ], string="Détection – Installation", default='nok', tracking=True)
    detection_mise_en_service = fields.Selection([
        ('ok', 'OK'), ('nok', 'NOK'),
    ], string="Détection – Mise en service", default='nok', tracking=True)
    detection_statut = fields.Selection([
        ('ok', 'OK'), ('nok', 'NOK'),
    ], string="Statut Détection", compute='_compute_detection_statut',
        store=True, tracking=True)

    # --- Extinction Incendie ---
    necessite_extension = fields.Selection([
        ('ok', 'Oui'), ('non', 'NON'), ('na', 'N/A'),
    ], string="Nécessite extension", default='na', tracking=True)
    extension_faite = fields.Selection([
        ('ok', 'OK'), ('nok', 'NOK'), ('na', 'N/A'),
    ], string="Extension faite", default='na', tracking=True)
    branchement_bouteille = fields.Selection([
        ('ok', 'OK'), ('nok', 'NOK'),
    ], string="Branchement bouteille auto", default='nok', tracking=True)
    install_tuyauterie_bouteille = fields.Selection([
        ('ok', 'OK'), ('nok', 'NOK'),
    ], string="Installation + Tuyauterie", default='nok', tracking=True)
    nb_bouteilles_60kg = fields.Integer(
        string="Nb bouteilles 60 kg", default=0)
    nb_bouteilles_20kg = fields.Integer(
        string="Nb bouteilles 20 kg", default=0)
    qte_gaz_kg = fields.Float(string="Quantité gaz (kg)")
    extinction_statut_global = fields.Selection([
        ('ok', 'OK'), ('nok', 'NOK'),
    ], string="Statut Extinction", compute='_compute_extinction_statut',
        store=True, tracking=True)

    # --- Supervision & Complémentaires ---
    etat_supervision = fields.Selection([
        ('ok', 'OK'), ('nok', 'NOK'),
    ], string="État Supervision", compute='_compute_etat_supervision',
        store=True, tracking=True, index=True)
    etat_plans_approuves = fields.Selection([
        ('ok', 'OK'), ('nok', 'NOK'),
    ], string="Plans approuvés", default='nok', tracking=True)

    # --- Plans (simplifié : ok/nok direct, ex-workflow ssi.plan.pop) ---

    # --- Réseau Supervision (intégré 1-à-1, ex-ssi.supervision) ---
    adresse_ip = fields.Char(
        string="Adresse IP", size=15,
        help="Adresse IP de la centrale SSI")
    metro = fields.Char(
        string="Équipement METRO", size=64,
        help="Ex. : ME-CAS-0005-02")
    port = fields.Char(
        string="Port physique", size=64,
        help="Ex. : GigabitEthernet0/1/0/4")
    plan_reseau = fields.Selection([
        ('ok', 'OK'), ('nok', 'NOK'),
    ], string="Plan réseau", default='nok', tracking=True)
    raccordement_ping = fields.Selection([
        ('ok', 'OK'), ('nok', 'NOK'),
    ], string="Raccordement PING", default='nok', tracking=True)
    ping_cote_port = fields.Selection([
        ('ok', 'OK'), ('nok', 'NOK'),
    ], string="PING côté PORT", default='nok', tracking=True)
    ping_cote_tfnet = fields.Selection([
        ('ok', 'OK'), ('nok', 'NOK'),
    ], string="PING côté TFNET", default='nok', tracking=True)
    statut_ping = fields.Selection([
        ('ok', 'OK'), ('nok', 'NOK'),
    ], string="Statut PING", compute='_compute_statut_ping',
        store=True, tracking=True)
    port_10100_30001 = fields.Selection([
        ('ok', 'OK'), ('nok', 'NOK'),
    ], string="Port 10100/30001", default='nok', tracking=True)
    etat_connecte = fields.Selection([
        ('ok', 'OK'), ('nok', 'NOK'),
    ], string="État connecté", compute='_compute_etat_connecte',
        store=True, tracking=True)
    commentaire = fields.Text(string="Commentaire réseau")
    cage_sonore = fields.Char(string="Cage sonore", size=128)
    asservissement_clim = fields.Char(
        string="Asservissement arrêt clim", size=128)
    reserves_commentaire = fields.Text(string="Commentaires / Réserves")

    # --- Champs calculés et relations ---
    statut_global = fields.Selection([
        ('ok', 'OK'), ('nok', 'NOK'),
    ], string="Statut Global", compute='_compute_statut_global',
        store=True, tracking=True, index=True)
    reserve_ids = fields.One2many(
        'ssi.reserve.tuyauterie', 'pop_id', string="Réserves Tuyauterie")
    reception_state = fields.Selection([
        ('ok', 'OK'), ('nok', 'NOK'),
    ], string="Réception", default='nok', tracking=True)
    reserve_count = fields.Integer(
        string="Réserves ouvertes", compute='_compute_reserve_count', store=True)
    reserve_critique_count = fields.Integer(
        string="Réserves critiques", compute='_compute_reserve_count', store=True)
    has_gaz_vide_alert = fields.Boolean(
        string="Alerte bouteille vide", compute='_compute_reserve_count', store=True)
    color = fields.Integer(
        string="Couleur Kanban", compute='_compute_color')

    extension_alerte = fields.Boolean(
        string="Alerte extension", compute='_compute_extension_alerte',
        help="Vrai si extension nécessaire mais non réalisée")
    technicien_ids = fields.Many2many(
        'res.users', 'ssi_pop_technicien_rel', 'pop_id', 'user_id',
        string="Techniciens affectés",
        domain="[('is_ssi_technician', '=', True), ('zone_ids', 'in', [zone_id])]",
        help="Techniciens habilités à intervenir sur ce POP. "
             "Seuls les techniciens déjà affectés à la zone de ce POP sont proposés.")

    is_readonly_user = fields.Boolean(
        compute='_compute_is_readonly_user')
    is_name_zone_readonly = fields.Boolean(
        compute='_compute_is_name_zone_readonly')

    _sql_constraints = [
        ('name_uniq', 'unique(name)', "Le code POP doit être unique."),
        ('nb_bouteilles_60kg_range', 'CHECK(nb_bouteilles_60kg >= 0 AND nb_bouteilles_60kg <= 10)',
         "Le nombre de bouteilles 60 kg doit être entre 0 et 10."),
        ('nb_bouteilles_20kg_range', 'CHECK(nb_bouteilles_20kg >= 0 AND nb_bouteilles_20kg <= 10)',
         "Le nombre de bouteilles 20 kg doit être entre 0 et 10."),
    ]

    # --- Compute methods ---

    def _compute_is_readonly_user(self):
        is_tech = self.env.user.has_group('samsic_ssi_pop.group_ssi_technician')
        is_supervisor = self.env.user.has_group('samsic_ssi_pop.group_ssi_supervisor')
        readonly = is_tech and not is_supervisor
        for rec in self:
            rec.is_readonly_user = readonly

    def _compute_is_name_zone_readonly(self):
        is_manager = self.env.user.has_group('samsic_ssi_pop.group_ssi_manager')
        for rec in self:
            rec.is_name_zone_readonly = not is_manager

    @api.depends('necessite_extension', 'extension_faite')
    def _compute_extension_alerte(self):
        for rec in self:
            rec.extension_alerte = (
                rec.necessite_extension == 'ok' and rec.extension_faite == 'nok')

    @api.depends('detection_installation', 'detection_mise_en_service')
    def _compute_detection_statut(self):
        for rec in self:
            if rec.detection_installation == 'ok' and rec.detection_mise_en_service == 'ok':
                rec.detection_statut = 'ok'
            else:
                rec.detection_statut = 'nok'

    @api.depends('install_tuyauterie_bouteille', 'branchement_bouteille',
                 'necessite_extension', 'extension_faite')
    def _compute_extinction_statut(self):
        for rec in self:
            ok = (rec.install_tuyauterie_bouteille == 'ok'
                  and rec.branchement_bouteille == 'ok')
            if rec.necessite_extension == 'ok':
                ok = ok and rec.extension_faite == 'ok'
            rec.extinction_statut_global = 'ok' if ok else 'nok'

    @api.depends('plan_reseau', 'etat_connecte')
    def _compute_etat_supervision(self):
        for rec in self:
            rec.etat_supervision = 'ok' if (rec.plan_reseau == 'ok' and rec.etat_connecte == 'ok') else 'nok'

    @api.depends('raccordement_ping', 'ping_cote_port', 'ping_cote_tfnet')
    def _compute_statut_ping(self):
        for rec in self:
            if (rec.raccordement_ping == 'ok'
                    and rec.ping_cote_port == 'ok'
                    and rec.ping_cote_tfnet == 'ok'):
                rec.statut_ping = 'ok'
            else:
                rec.statut_ping = 'nok'

    @api.depends('statut_ping', 'port_10100_30001')
    def _compute_etat_connecte(self):
        for rec in self:
            if rec.statut_ping == 'ok' and rec.port_10100_30001 == 'ok':
                rec.etat_connecte = 'ok'
            else:
                rec.etat_connecte = 'nok'

    @api.depends('detection_statut', 'extinction_statut_global', 'etat_supervision')
    def _compute_statut_global(self):
        for rec in self:
            if (rec.detection_statut == 'ok'
                    and rec.extinction_statut_global == 'ok'
                    and rec.etat_supervision == 'ok'):
                rec.statut_global = 'ok'
            else:
                rec.statut_global = 'nok'

    @api.depends('reserve_ids', 'reserve_ids.state', 'reserve_ids.etat_criticite',
                 'reserve_ids.categorie', 'reserve_ids.commentaire')
    def _compute_reserve_count(self):
        for rec in self:
            open_reserves = rec.reserve_ids.filtered(
                lambda r: r.state in ('ouverte', 'en_cours'))
            rec.reserve_count = len(open_reserves)
            rec.reserve_critique_count = len(
                open_reserves.filtered(lambda r: r.etat_criticite == 'critique'))
            rec.has_gaz_vide_alert = any(
                r.categorie == 'pression'
                or (r.commentaire and 'vide' in r.commentaire.lower())
                for r in open_reserves
            )

    @api.depends('statut_global')
    def _compute_color(self):
        for rec in self:
            rec.color = 10 if rec.statut_global == 'ok' else 1

    def write(self, vals):
        if ('name' in vals or 'zone_id' in vals or 'type_pop_id' in vals):
            if not self.env.user.has_group('samsic_ssi_pop.group_ssi_manager'):
                raise UserError(_(
                    "Vous n'avez pas les droits nécessaires pour modifier "
                    "le code POP, le Type ou la Zone d'Intervention."))
        old_statuts = {rec.id: rec.statut_global for rec in self}
        res = super().write(vals)
        for rec in self:
            if old_statuts.get(rec.id) != 'ok' and rec.statut_global == 'ok':
                # Notifier le chef de projet quand un POP passe en statut global OK
                manager_group = self.env.ref('samsic_ssi_pop.group_ssi_manager')
                partner_ids = manager_group.users.mapped('partner_id').ids
                rec.message_post(
                    body=_("Le POP %s est passé en statut global OK.") % rec.name,
                    subtype_xmlid='mail.mt_comment',
                    partner_ids=partner_ids)
        return res

    def action_marquer_plan_ok(self):
        self.write({'etat_plans_approuves': 'ok'})

    def action_marquer_detection_ok(self):
        self.write({
            'detection_installation': 'ok',
            'detection_mise_en_service': 'ok',
        })

    def action_marquer_extinction_ok(self):
        self.write({
            'branchement_bouteille': 'ok',
            'install_tuyauterie_bouteille': 'ok',
        })
    
    def action_marquer_supervision_ok(self):
        self.write({
            'plan_reseau': 'ok',
            'raccordement_ping': 'ok',
            'ping_cote_port': 'ok',
            'ping_cote_tfnet': 'ok',
            'port_10100_30001': 'ok',
        })

    def action_marquer_reception_ok(self):
        self.write({'reception_state': 'ok'})

    def action_marquer_detection_nok(self):
        self.write({'detection_installation': 'nok', 'detection_mise_en_service': 'nok'})

    def action_marquer_extinction_nok(self):
        self.write({'branchement_bouteille': 'nok', 'install_tuyauterie_bouteille': 'nok'})

    def action_marquer_supervision_nok(self):
        self.write({
            'plan_reseau': 'nok', 'raccordement_ping': 'nok',
            'ping_cote_port': 'nok', 'ping_cote_tfnet': 'nok',
            'port_10100_30001': 'nok',
        })

    def action_marquer_plan_nok(self):
        self.write({'etat_plans_approuves': 'nok'})

    def action_marquer_reception_nok(self):
        self.write({'reception_state': 'nok'})

    def action_generate_report(self):
        return self.env.ref(
            'samsic_ssi_pop.ssi_report_pop_fiche').report_action(self)

    @api.model
    def get_dashboard_data(self, zone_id=False, type_pop_id=False, statut=False):
        """Return dashboard data for the OWL component."""
        domain = []
        if zone_id:
            domain.append(('zone_id', '=', zone_id))
        if type_pop_id:
            domain.append(('type_pop_id', '=', type_pop_id))
        if statut:
            domain.append(('statut_global', '=', statut))

        pops = self.search(domain)
        total = len(pops)

        def count_ok(field):
            return len(pops.filtered(lambda p: p[field] == 'ok'))

        # KPI data
        kpis = [
            {'key': 'detection_install_ok', 'label': 'Détection Install.',
             'count': count_ok('detection_installation'), 'total': total},
            {'key': 'detection_mes_ok', 'label': 'Détection MES',
             'count': count_ok('detection_mise_en_service'), 'total': total},
            {'key': 'extinction_tuy_ok', 'label': 'Extinction Tuyauterie',
             'count': count_ok('install_tuyauterie_bouteille'), 'total': total},
            {'key': 'branchement_ok', 'label': 'Branchement Bouteille',
             'count': count_ok('branchement_bouteille'), 'total': total},
            {'key': 'supervision_ok', 'label': 'Supervision Connectée',
             'count': count_ok('etat_connecte'), 'total': total},
            {'key': 'plan_reseau_ok', 'label': 'Plan Réseau INWI',
             'count': count_ok('plan_reseau'), 'total': total},
            {'key': 'plans_ok', 'label': 'Plans Approuvés',
             'count': count_ok('etat_plans_approuves'), 'total': total},
            {'key': 'reception_ok', 'label': 'Réception OK',
             'count': count_ok('reception_state'), 'total': total},
            {'key': 'ok', 'label': 'Statut Global OK',
             'count': count_ok('statut_global'), 'total': total},
        ]

        # Conformite chain: sites that would become global OK if plan_reseau
        # was validated (detection OK + extinction OK + etat_connecte OK)
        potential_ok = len(pops.filtered(
            lambda p: p.detection_statut == 'ok'
            and p.extinction_statut_global == 'ok'
            and p.etat_connecte == 'ok'
        ))
        conformite = {
            # Statuts agrégés (blocs principaux)
            'detection_statut_ok': count_ok('detection_statut'),
            'extinction_statut_ok': count_ok('extinction_statut_global'),
            'etat_supervision_ok': count_ok('etat_supervision'),
            'statut_global_ok': count_ok('statut_global'),
            # Sous-composants Détection
            'detection_installation_ok': count_ok('detection_installation'),
            'detection_mes_ok': count_ok('detection_mise_en_service'),
            # Sous-composants Extinction
            'install_tuyauterie_ok': count_ok('install_tuyauterie_bouteille'),
            'branchement_ok': count_ok('branchement_bouteille'),
            # Sous-composants Supervision
            'plan_reseau_ok': count_ok('plan_reseau'),
            'etat_connecte_ok': count_ok('etat_connecte'),
            'potential_ok': potential_ok,
            'total': total,
        }

        # Type POP breakdown
        type_pop_records = self.env['ssi.type.pop'].search([])
        type_rows = []
        totals = {
            'total': 0, 'detection_install': 0, 'detection_mes': 0,
            'extinction_tuy': 0, 'branchement': 0, 'supervision': 0,
            'plans': 0, 'reception_ok': 0, 'global_ok': 0,
        }
        for tp in type_pop_records:
            tp_pops = pops.filtered(lambda p, t=tp: p.type_pop_id == t)
            if not tp_pops:
                continue
            row = {
                'type': tp.code, 'label': tp.code, 'total': len(tp_pops),
                'detection_install': len(tp_pops.filtered(lambda p: p.detection_installation == 'ok')),
                'detection_mes': len(tp_pops.filtered(lambda p: p.detection_mise_en_service == 'ok')),
                'extinction_tuy': len(tp_pops.filtered(lambda p: p.install_tuyauterie_bouteille == 'ok')),
                'branchement': len(tp_pops.filtered(lambda p: p.branchement_bouteille == 'ok')),
                'supervision': len(tp_pops.filtered(lambda p: p.etat_connecte == 'ok')),
                'plans': len(tp_pops.filtered(lambda p: p.etat_plans_approuves == 'ok')),
                'reception_ok': len(tp_pops.filtered(lambda p: p.reception_state == 'ok')),
                'global_ok': len(tp_pops.filtered(lambda p: p.statut_global == 'ok')),
            }
            type_rows.append(row)
            for k in totals:
                totals[k] += row.get(k, 0)

        # NOK POPs
        nok_pops = [{
            'id': p.id, 'name': p.name, 'zone': p.zone_id.name,
        } for p in pops.filtered(lambda p: p.statut_global == 'nok')[:50]]

        # Reserves critiques count
        reserves_critiques = self.env['ssi.reserve.tuyauterie'].search_count([
            ('etat_criticite', '=ilike', 'critique'),
            ('state', 'in', ['ouverte', 'en_cours']),
        ])

        # Zones for filter
        zones = [{'id': z.id, 'name': z.name}
                 for z in self.env['ssi.zone'].search([])]

        # Types for filter
        types = [{'id': t.id, 'code': t.code, 'name': t.name}
                 for t in type_pop_records]
       

        return {
            'kpis': kpis,
            'conformite': conformite,
            'type_rows': type_rows,
            'totals': totals,
            'nok_pops': nok_pops,
            'reserves_critiques': reserves_critiques,
            'zones': zones,
            'types': types,

        }
        

    @api.model
    def _cron_gaz_vide_alert(self):
        """Alerte si bouteille gaz vide signalée depuis plus de 7 jours."""
        from datetime import timedelta
        deadline = fields.Date.today() - timedelta(days=7)
        pops = self.search([('has_gaz_vide_alert', '=', True)])
        for pop in pops:
            # Vérifier qu'au moins une réserve gaz est ouverte depuis > 7j
            old_reserves = pop.reserve_ids.filtered(
                lambda r: r.state in ('ouverte', 'en_cours')
                and r.date_constat <= deadline
                and (r.categorie == 'pression'
                     or (r.commentaire and 'vide' in r.commentaire.lower())))
            if not old_reserves:
                continue
            supervisor = pop.zone_id.responsable_id
            partner_ids = [supervisor.partner_id.id] if supervisor else []
            pop.message_post(
                body=_("Alerte : le POP %s a une bouteille gaz signalée vide "
                       "depuis plus de 7 jours. Veuillez intervenir.") % pop.name,
                subtype_xmlid='mail.mt_comment',
                partner_ids=partner_ids)

    
   