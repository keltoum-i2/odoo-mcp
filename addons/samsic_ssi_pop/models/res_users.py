from odoo import models, fields


class ResUsers(models.Model):
    _inherit = 'res.users'

    zone_ids = fields.Many2many(
        'ssi.zone', 'res_users_ssi_zone_rel', 'user_id', 'zone_id',
        string="Zones d'intervention",
        help="Zones accessibles pour les superviseurs de zone et les techniciens SSI. "
             "Sans zone assignée, l'utilisateur ne verra aucune donnée filtrée.")

    is_ssi_technician = fields.Boolean(
        string="Technicien SSI",
        compute='_compute_is_ssi_technician',
        search='_search_is_ssi_technician',
    )

    def _compute_is_ssi_technician(self):
        group = self.env.ref(
            'samsic_ssi_pop.group_ssi_technician', raise_if_not_found=False)
        tech_ids = set(group.users.ids) if group else set()
        for user in self:
            user.is_ssi_technician = user.id in tech_ids

    def _search_is_ssi_technician(self, operator, value):
        group = self.env.ref(
            'samsic_ssi_pop.group_ssi_technician', raise_if_not_found=False)
        if not group:
            return [('id', '=', False)]
        if (operator == '=' and value) or (operator == '!=' and not value):
            return [('groups_id', 'in', [group.id])]
        return [('groups_id', 'not in', [group.id])]
