{
    'name': 'SSI POP INWI – Suivi Sécurité Incendie',
    'version': '16.0.1.4.0',
    'category': 'Project',
    'summary': 'Suivi Projet SSI des POP – Client INWI',
    'description': """
        Module de suivi des Systèmes de Sécurité Incendie (SSI)
        pour les Points de Présence (POP) et Data Centers (DC) INWI.

        Fonctionnalités :
        - Référentiel des sites POP/DC et zones d'intervention
        - Suivi état global SSI (détection, extinction, supervision)
        - Gestion des plans approuvés par POP
        - Gestion des réserves de tuyauterie
        - Suivi de la réception des sites
        - Suivi de la supervision réseau
        - Tableau de bord synthèse et indicateurs KPI
        - Import Excel des données existantes
        - Rapports PDF (synthèse, fiche POP, réserves, supervision)
    """,
    'author': 'SAMSIC',
    'website': '',
    'license': 'LGPL-3',
    'depends': ['base', 'mail', 'web'],
        'data': [
            # Security
            'security/ssi_security.xml',
            'security/ir.model.access.csv',
            # Data
            'data/ssi_data.xml',
            'data/ssi_cron.xml',
            # Views (ordered by dependency: reserve before pop_site, pop_site before zone/type_pop)
            'views/plan_pop_views.xml',
            'views/reserve_tuyauterie_views.xml',
            'views/reception_views.xml',
            'views/supervision_views.xml',
            'views/pop_site_views.xml',
            'views/type_pop_views.xml',
            'views/zone_views.xml',
            'views/ssi_reserve_calendar_view.xml',
            'views/ssi_reserve_action.xml',
            # Extension formulaire utilisateur (zones superviseur)
            'views/res_users_views.xml',
            # Wizards (before menus, as menu references wizard action)
            'wizards/import_excel_views.xml',
            # Menus (last: references actions from all above files)
            'views/menu_views.xml',
            # Reports
            'reports/report_templates.xml',
            'reports/report_pop_fiche.xml',
            'reports/report_synthese.xml',
            'reports/report_reserves.xml',
            'reports/report_supervision.xml',
        ],
    'assets': {
        'web.assets_backend': [
            'samsic_ssi_pop/static/src/css/dashboard.css',
            'samsic_ssi_pop/static/src/js/dashboard.js',
            'samsic_ssi_pop/static/src/js/kanban_group_suffix.js',
            'samsic_ssi_pop/static/src/xml/dashboard.xml',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
}
