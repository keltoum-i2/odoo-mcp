# -*- coding: utf-8 -*-
{
    'name': "mcp_server",

    'summary': "Transform Odoo into an MCP Server",

    'description': """
          This module allows Odoo to expose APIs and behave like an MCP server.
    """,

    'author': "Keltoum",
    'website': "https://www.keltoum.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/16.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Technical',
    'version': '0.1',

    # any module necessary for this one to work correctly
    'depends': ['base', 'web'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'views/log_view.xml',
        'views/templates.xml',
        'views/config_view.xml',
        'views/menu.xml'
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
    'installable': True,
    'application': True,
}
