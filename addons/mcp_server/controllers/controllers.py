# -*- coding: utf-8 -*-
# from odoo import http


# class McpServer(http.Controller):
#     @http.route('/mcp_server/mcp_server', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/mcp_server/mcp_server/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('mcp_server.listing', {
#             'root': '/mcp_server/mcp_server',
#             'objects': http.request.env['mcp_server.mcp_server'].search([]),
#         })

#     @http.route('/mcp_server/mcp_server/objects/<model("mcp_server.mcp_server"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('mcp_server.object', {
#             'object': obj
#         })
