from odoo import models, fields, api


class SsiReserveTuyauterie(models.Model):
    _name = 'ssi.reserve.tuyauterie'
    _description = "Réserve Tuyauterie"
    _inherit = ['mail.thread']
    _order = 'etat_criticite desc, date_constat desc'

    pop_id = fields.Many2one(
        'ssi.pop.site', string="Site POP", required=True,
        ondelete='cascade', index=True)
    name = fields.Char(
        string="Description", required=True, size=256)
    etat_criticite = fields.Selection([
        ('critique', 'Critique'),
        ('normal', 'Normal'),
    ], string="Criticité", required=True, default='normal', tracking=True)
    commentaire = fields.Text(string="Détail technique", required=True)
    categorie = fields.Selection([
        ('support_bouteille', 'Support bouteille'),
        ('tuyauterie', 'Tuyauterie'),
        ('certificat_gaz', 'Certificat gaz'),
        ('diffuseur', 'Diffuseur'),
        ('pression', 'Pression'),
        ('peinture', 'Peinture'),
        ('desinstallation', 'Désinstallation'),
        ('autre', 'Autre'),
    ], string="Catégorie")
    state = fields.Selection([
        ('ouverte', 'Ouverte'),
        ('en_cours', 'En cours'),
        ('resolue', 'Résolue'),
        ('annulee', 'Annulée'),
    ], string="État", default='ouverte', tracking=True)
    date_constat = fields.Date(
        string="Date de constat", required=True,
        default=fields.Date.today)
    date_resolution = fields.Date(string="Date de résolution")
    responsable_id = fields.Many2one(
        'res.users', string="Responsable correction")
    photo_ids = fields.Many2many(
        'ir.attachment', string="Photos",
        help="Photos de la réserve")
    priority = fields.Selection([
        ('0', 'Normal'),
        ('1', 'Important'),
        ('2', 'Urgent'),
    ], string="Priorité", default='0')

    # --- Vue calendrier : date d'intervention ---
    date_intervention = fields.Datetime(
        string="Date d'intervention prévue",
        tracking=True,
        help='Date planifiée pour l\'intervention ou la résolution.'
    )

    # --- Vue calendrier : couleur automatique ---
    color = fields.Integer(
        string='Couleur',
        compute='_compute_color',
        store=True,
    )

    zone_id = fields.Many2one(
        related='pop_id.zone_id', string="Zone", store=True, readonly=True)
    type_pop_id = fields.Many2one(
        related='pop_id.type_pop_id', string="Type POP", store=True, readonly=True)

    @api.depends('etat_criticite', 'state')
    def _compute_color(self):
        for record in self:
            if record.state in ('resolue', 'annulee'):
                record.color = 10       # vert — terminé
            elif record.etat_criticite == 'critique':
                record.color = 1        # rouge — critique
            else:
                record.color = 2        # orange — normal en cours

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for rec in records:
            if rec.etat_criticite == 'critique':
                supervisor = rec.pop_id.zone_id.responsable_id
                partner_ids = [supervisor.partner_id.id] if supervisor else []
                rec.pop_id.message_post(
                    body="Nouvelle réserve critique créée : %s" % rec.name,
                    subtype_xmlid='mail.mt_comment',
                    partner_ids=partner_ids)
        return records

    def action_en_cours(self):
        self.write({'state': 'en_cours'})

    def action_resoudre(self):
        self.write({
            'state': 'resolue',
            'date_resolution': fields.Date.today(),
        })
        for rec in self:
            if rec.etat_criticite == 'critique':
                rec.pop_id.message_post(
                    body="Réserve critique résolue : %s" % rec.name,
                    subtype_xmlid='mail.mt_comment')

    def action_annuler(self):
        self.write({'state': 'annulee'})

    def action_rouvrir(self):
        self.write({'state': 'ouverte', 'date_resolution': False})