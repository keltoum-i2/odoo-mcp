from odoo import models, fields, api
import uuid

class McpConfig(models.Model):
    _name = 'mcp.config'
    _description = 'MCP Configuration'

    name = fields.Char(string="Name", required=True)
    api_key = fields.Char(string="API Key", readonly=True)
    active = fields.Boolean(string="Active", default=True)
    allowed_model_ids = fields.Many2many(
        'ir.model',
        string="Allowed Models"
    )
    rate_limit = fields.Integer(string="Rate Limit (req/min)", default=60)

    # ==========================
    # METHODS
    # ==========================

    def get_active_config(self):
        return self.search([('active', '=', True)], limit=1)

    def validate_key(self, key):
        config = self.get_active_config()
        return config and config.api_key == key

    def toggle_api(self):
        for rec in self:
            rec.active = not rec.active

    @api.model
    def create(self, vals):
        if not vals.get('api_key'):
            vals['api_key'] = str(uuid.uuid4())
        return super(McpConfig, self).create(vals)