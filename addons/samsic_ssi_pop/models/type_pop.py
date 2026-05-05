from odoo import models, fields, api


class SsiTypePop(models.Model):
    _name = 'ssi.type.pop'
    _description = "Type de POP"
    _order = 'sequence, name'

    name = fields.Char(
        string="Libellé", required=True, size=128,
        help="Ex. : Maintenance en Condition Opérationnelle")
    code = fields.Char(
        string="Code", required=True, size=16,
        help="Code court (ex. : MCO)")
    sequence = fields.Integer(string="Séquence", default=10)
    pop_ids = fields.One2many(
        'ssi.pop.site', 'type_pop_id', string="Sites POP")
    pop_count = fields.Integer(
        string="Nombre de POP", compute='_compute_pop_count', store=True)
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('code_uniq', 'unique(code)', "Le code du type de POP doit être unique."),
    ]

    @api.depends('pop_ids')
    def _compute_pop_count(self):
        for rec in self:
            rec.pop_count = len(rec.pop_ids)

    def name_get(self):
        return [(rec.id, rec.code) for rec in self]
