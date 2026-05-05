"""
DEPRECATED – ssi.reception (stub for 16.0.1.3.0)

The reception data has been merged into ssi.pop.site as the single field
`reception_state` (ok / nok).  This stub keeps the model in the Python
registry so that Odoo's _process_ondelete can clean up existing FK
references during the upgrade.  It will be removed in 16.0.1.4.0.
"""
from datetime import timedelta
from odoo import models, fields, api, _


class SsiReception(models.Model):
    _name = 'ssi.reception'
    _description = "Réception Site POP (DEPRECATED – stub)"
    _inherit = ['mail.thread']
    _order = 'date_reception desc'

    pop_id = fields.Many2one(
        'ssi.pop.site', string="Site POP", required=True,
        ondelete='cascade', index=True)
    date_reception = fields.Date(
        string="Date de réception", required=True, tracking=True)
    etat_reception = fields.Selection([
        ('ok', 'OK'),
        ('nok', 'NOK'),
        ('planifiee', 'Planifiée'),
    ], string="État réception", required=True, default='planifiee',
        tracking=True)
    checklist_signee = fields.Boolean(
        string="Checklist signée", tracking=True)
    commentaire = fields.Text(string="Commentaire")
    type_visite = fields.Selection([
        ('premiere', 'Première visite'),
        ('deuxieme', 'Deuxième visite'),
        ('complementaire', 'Complémentaire'),
    ], string="Type de visite")
    receptionnaire_id = fields.Many2one(
        'res.users', string="Réceptionnaire")
    fichier_checklist = fields.Binary(string="Checklist scannée")
    fichier_checklist_filename = fields.Char(string="Nom fichier checklist")
    state = fields.Selection([
        ('planifiee', 'Planifiée'),
        ('en_cours', 'En cours'),
        ('validee', 'Validée'),
        ('rejetee', 'Rejetée'),
    ], string="Workflow", default='planifiee', tracking=True)

    zone_id = fields.Many2one(
        related='pop_id.zone_id', string="Zone", store=True, readonly=True)
    type_pop_id = fields.Many2one(
        related='pop_id.type_pop_id', string="Type POP", store=True, readonly=True)

    def action_en_cours(self):
        self.write({'state': 'en_cours'})

    def action_valider(self):
        self.write({
            'state': 'validee',
            'etat_reception': 'ok',
        })
        for rec in self:
            rec.pop_id.message_post(
                body="Réception validée le %s" % fields.Date.today(),
                subtype_xmlid='mail.mt_comment')

    def action_rejeter(self):
        self.write({
            'state': 'rejetee',
            'etat_reception': 'nok',
        })

    @api.model
    def _cron_reception_reminder_48h(self):
        """Rappel si une réception planifiée n'a pas été validée dans les 48h."""
        deadline = fields.Date.today() - timedelta(days=2)
        receptions = self.search([
            ('state', 'in', ('planifiee', 'en_cours')),
            ('date_reception', '<=', deadline),
        ])
        for rec in receptions:
            partner_ids = []
            if rec.receptionnaire_id:
                partner_ids.append(rec.receptionnaire_id.partner_id.id)
            supervisor = rec.pop_id.zone_id.responsable_id
            if supervisor:
                partner_ids.append(supervisor.partner_id.id)
            rec.pop_id.message_post(
                body=_("Rappel : la réception du POP %s prévue le %s n'a "
                       "toujours pas été validée (> 48h).")
                     % (rec.pop_id.name, rec.date_reception),
                subtype_xmlid='mail.mt_comment',
                partner_ids=partner_ids)
