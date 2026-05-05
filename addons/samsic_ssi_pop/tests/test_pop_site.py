from odoo.tests.common import TransactionCase
from odoo.exceptions import ValidationError


class TestSsiPopSite(TransactionCase):

    def setUp(self):
        super().setUp()
        self.zone = self.env['ssi.zone'].create({
            'name': 'Test Zone',
            'code': 'TEST',
        })
        self.type_mco = self.env['ssi.type.pop'].create({
            'name': 'MCO', 'code': 'MCO',
        })
        self.type_one = self.env['ssi.type.pop'].create({
            'name': 'ONE', 'code': 'ONE',
        })
        self.pop = self.env['ssi.pop.site'].create({
            'name': 'TEST-POP-001',
            'zone_id': self.zone.id,
            'type_pop_id': self.type_mco.id,
        })

    def test_detection_statut_nok(self):
        """Detection status is NOK when any sub-field is NOK."""
        self.pop.write({
            'detection_installation': 'ok',
            'detection_mise_en_service': 'nok',
        })
        self.assertEqual(self.pop.detection_statut, 'nok')

    def test_detection_statut_ok(self):
        """Detection status is OK when both sub-fields are OK."""
        self.pop.write({
            'detection_installation': 'ok',
            'detection_mise_en_service': 'ok',
        })
        self.assertEqual(self.pop.detection_statut, 'ok')

    def test_extinction_statut_without_extension(self):
        """Extinction OK when tuyauterie and branchement OK (no extension)."""
        self.pop.write({
            'install_tuyauterie_bouteille': 'ok',
            'branchement_bouteille': 'ok',
            'necessite_extension': 'na',
        })
        self.assertEqual(self.pop.extinction_statut_global, 'ok')

    def test_extinction_statut_with_extension_not_done(self):
        """Extinction NOK when extension required but not done."""
        self.pop.write({
            'install_tuyauterie_bouteille': 'ok',
            'branchement_bouteille': 'ok',
            'necessite_extension': 'ok',
            'extension_faite': 'nok',
        })
        self.assertEqual(self.pop.extinction_statut_global, 'nok')

    def test_extinction_statut_with_extension_done(self):
        """Extinction OK when extension required and done."""
        self.pop.write({
            'install_tuyauterie_bouteille': 'ok',
            'branchement_bouteille': 'ok',
            'necessite_extension': 'ok',
            'extension_faite': 'ok',
        })
        self.assertEqual(self.pop.extinction_statut_global, 'ok')

    def test_statut_global_ok(self):
        """Global status OK when all subsystems OK."""
        # Supervision fields are now directly on ssi.pop.site.
        # etat_connecte is computed (statut_ping + port_10100_30001), not written.
        self.pop.write({
            'detection_installation': 'ok',
            'detection_mise_en_service': 'ok',
            'install_tuyauterie_bouteille': 'ok',
            'branchement_bouteille': 'ok',
            'adresse_ip': '10.0.0.1',
            'plan_reseau': 'ok',
            'raccordement_ping': 'ok',
            'ping_cote_port': 'ok',
            'ping_cote_tfnet': 'ok',
            'port_10100_30001': 'ok',
        })
        self.assertEqual(self.pop.statut_global, 'ok')

    def test_pop_name_unique(self):
        """Duplicate POP name raises error."""
        with self.assertRaises(Exception):
            self.env['ssi.pop.site'].create({
                'name': 'TEST-POP-001',
                'zone_id': self.zone.id,
                'type_pop_id': self.type_one.id,
            })

    def test_reserve_count(self):
        """Reserve count computed correctly."""
        self.env['ssi.reserve.tuyauterie'].create({
            'pop_id': self.pop.id,
            'name': 'Reserve 1',
            'etat_criticite': 'critique',
            'state': 'ouverte',
        })
        self.env['ssi.reserve.tuyauterie'].create({
            'pop_id': self.pop.id,
            'name': 'Reserve 2',
            'etat_criticite': 'normal',
            'state': 'ouverte',
        })
        self.env['ssi.reserve.tuyauterie'].create({
            'pop_id': self.pop.id,
            'name': 'Reserve 3',
            'etat_criticite': 'critique',
            'state': 'resolue',
        })
        self.assertEqual(self.pop.reserve_count, 2)
        self.assertEqual(self.pop.reserve_critique_count, 1)

    def test_dashboard_data(self):
        """Dashboard data returns expected structure."""
        data = self.env['ssi.pop.site'].get_dashboard_data()
        self.assertIn('kpis', data)
        self.assertIn('type_rows', data)
        self.assertIn('totals', data)
        self.assertIn('zones', data)
        self.assertEqual(len(data['kpis']), 8)
