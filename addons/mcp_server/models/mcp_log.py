from odoo import models, fields

class McpLog(models.Model):
    _name = 'mcp.log'
    _description = 'MCP Request Log'
    _order = 'date desc'

    endpoint      = fields.Char(string='Endpoint')
    method        = fields.Char(string='Method')
    request_body  = fields.Text(string='Request Body')
    response_body = fields.Text(string='Response Body')
    status_code   = fields.Integer(string='Status Code')
    duration      = fields.Float(string='Duration (ms)')
    date          = fields.Datetime(string='Date', default=fields.Datetime.now)
    is_error      = fields.Boolean(string='Error', default=False)
