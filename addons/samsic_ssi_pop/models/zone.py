from odoo import models, fields, api


class SsiZone(models.Model):
    _name = 'ssi.zone'
    _description = "Zone d'intervention"
    _order = 'name'

    name = fields.Char(
        string="Nom de la zone", required=True, size=64,
        help="Nom de la zone d'intervention (ex. : Casablanca)")
    code = fields.Char(
        string="Code", required=True, size=16,
        help="Code court de la zone (ex. : CASA)")
    responsable_id = fields.Many2one(
        'res.users', string="Superviseur de zone")
    pop_ids = fields.One2many(
        'ssi.pop.site', 'zone_id', string="Sites POP")
    pop_count = fields.Integer(
        string="Nombre de POP", compute='_compute_pop_count', store=True)
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('name_uniq', 'unique(name)', "Le nom de la zone doit être unique."),
        ('code_uniq', 'unique(code)', "Le code de la zone doit être unique."),
    ]

    @api.depends('pop_ids')
    def _compute_pop_count(self):
        for zone in self:
            zone.pop_count = len(zone.pop_ids)
