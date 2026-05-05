import json
import time
from odoo import http
from odoo.http import request

class McpController(http.Controller):

    def _check_token(self):
        token = request.httprequest.headers.get('X-API-Token', '')
        config = request.env['mcp.config'].sudo().search([('active', '=', True)], limit=1)
        return config and config.api_key == token

    def _response(self, data, status=200):
        return request.make_response(
            json.dumps(data),
            headers=[('Content-Type', 'application/json')],
            status=status
        )

    @http.route('/mcp/get_data', type='http', auth='none', methods=['GET'], csrf=False)
    def get_data(self, **kwargs):
        if not self._check_token():
            return self._response({'error': 'Unauthorized'}, 401)
        
        start = time.time()
        model_target = kwargs.get('model') # ex: res.partner
        limit = int(kwargs.get('limit', 10))

        # RÉCUPÉRATION DE LA CONFIG ACTIVE
        config = request.env['mcp.config'].sudo().get_active_config()

        # Vérifier si une config existe
        if not config:
            return self._response({'error': 'API non configurée ou désactivée'}, 403)

        # RÉCUPÉRATION DES MODÈLES AUTORISÉS
        allowed_models = config.allowed_model_ids.mapped('model')
        if not config.active:
                    return self._response({'error': 'API désactivée'}, 403)
        # Vérification accès au modèle
        if model_target not in allowed_models:
            return self._response(
                {'error': f'Le modèle {model_target} n est pas autorisé'},
        403)
        
 

        # RÉCUPÉRATION DE LA WHITELIST (uniquement les champs cochés dans Odoo)
        allowed_fields = config.field_ids.mapped('name')
        if not allowed_fields:
            allowed_fields = ['display_name'] # Sécurité par défaut

        # LECTURE DES DONNÉES
        data = request.env[model_target].sudo().search_read([], allowed_fields, limit=limit)
        
        self._log('/mcp/get_data', 'GET', kwargs, f"{len(data)} records", 200, time.time() - start)
        return self._response({'status': 'success', 'data': data})

    @http.route('/mcp/create', type='json', auth='none', methods=['POST'], csrf=False)
    def create(self, **kwargs):
        if not self._check_token():
            return {'error': 'Unauthorized'}
        start  = time.time()
        body   = request.get_json_data()
        record = request.env[body['model']].sudo().create(body['values'])
        self._log('/mcp/create', 'POST', body, {'id': record.id}, 200, time.time() - start)
        return {'status': 'success', 'id': record.id}

    @http.route('/mcp/update', type='json', auth='none', methods=['PUT'], csrf=False)
    def update(self, **kwargs):
        if not self._check_token():
            return {'error': 'Unauthorized'}
        start = time.time()
        body  = request.get_json_data()
        request.env[body['model']].sudo().browse(body['id']).write(body['values'])
        self._log('/mcp/update', 'PUT', body, {}, 200, time.time() - start)
        return {'status': 'success', 'updated': True}

    @http.route('/mcp/delete', type='json', auth='none', methods=['DELETE'], csrf=False)
    def delete(self, **kwargs):
        if not self._check_token():
            return {'error': 'Unauthorized'}
        start = time.time()
        body  = request.get_json_data()
        request.env[body['model']].sudo().browse(body['id']).unlink()
        self._log('/mcp/delete', 'DELETE', body, {}, 200, time.time() - start)
        return {'status': 'success', 'deleted': True}
    def _log(self, endpoint, method, req, res, status, duration, is_error=False):
        request.env['mcp.log'].sudo().create({
            'endpoint':      endpoint,
            'method':        method,
            'request_body':  str(req),
            'response_body': str(res),
            'status_code':   status,
            'duration':      round(duration * 1000, 2),
            'is_error':      is_error,
        })
