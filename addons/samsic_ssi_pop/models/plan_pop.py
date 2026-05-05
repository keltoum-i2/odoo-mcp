"""
ssi.plan.pop est déprécié — les données sont migrées vers ssi.pop.site.
Ce stub est conservé pour la transition : Odoo en a besoin pendant l'upgrade
pour exécuter _process_ondelete sur les anciens champs de sélection.
Il sera définitivement supprimé dans la version 16.0.1.2.0.
"""
from odoo import models, fields


class SsiPlanPop(models.Model):
    _name = 'ssi.plan.pop'
    _description = "Plan POP SSI (déprécié – voir ssi.pop.site)"
    _inherit = ['mail.thread']
    _order = 'pop_id, name'

    pop_id = fields.Many2one(
        'ssi.pop.site', string="Site POP", required=True,
        ondelete='cascade', index=True)
    name = fields.Char(
        string="Désignation du plan", required=True, size=128)
    plan_livre = fields.Selection([
        ('ok', 'OK'), ('nok', 'NOK'),
    ], string="Plan livré", required=True, default='nok', tracking=True)
    plan_approuve = fields.Selection([
        ('ok', 'OK'), ('nok', 'NOK'),
    ], string="Plan approuvé", required=True, default='nok', tracking=True)
    commentaire = fields.Text(string="Commentaire")
    fichier_plan = fields.Binary(string="Fichier du plan")
    fichier_plan_filename = fields.Char(string="Nom du fichier")
    date_soumission = fields.Date(string="Date de soumission")
    date_approbation = fields.Date(string="Date d'approbation")
    state = fields.Selection([
        ('brouillon', 'Brouillon'),
        ('soumis', 'Soumis'),
        ('approuve', 'Approuvé'),
        ('rejete', 'Rejeté'),
        ('revise', 'Révisé'),
    ], string="État", default='brouillon', tracking=True)
    zone_id = fields.Many2one(
        related='pop_id.zone_id', string="Zone", store=True, readonly=True)
    type_pop_id = fields.Many2one(
        related='pop_id.type_pop_id', string="Type POP", store=True, readonly=True)
