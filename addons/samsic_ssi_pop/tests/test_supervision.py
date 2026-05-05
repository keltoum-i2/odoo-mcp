from odoo.tests.common import TransactionCase


class TestSsiSupervision(TransactionCase):

    def setUp(self):
        super().setUp()
        self.zone = self.env['ssi.zone'].create({
            'name': 'Test Zone Sup',
            'code': 'TSUP',
        })
        self.type_one = self.env['ssi.type.pop'].create({
            'name': 'ONE', 'code': 'ONE_T',
        })
        self.pop = self.env['ssi.pop.site'].create({
            'name': 'TEST-SUP-001',
            'zone_id': self.zone.id,
            'type_pop_id': self.type_one.id,
        })

    # ------------------------------------------------------------------
    # Supervision fields are now stored directly on ssi.pop.site.
    # etat_connecte is computed (statut_ping + port_10100_30001).
    # ------------------------------------------------------------------

    def test_statut_ping_ok(self):
        """PING status OK when all 3 PINGs are OK."""
        self.pop.write({
            'adresse_ip': '10.0.0.1',
            'plan_reseau': 'ok',
            'raccordement_ping': 'ok',
            'ping_cote_port': 'ok',
            'ping_cote_tfnet': 'ok',
            'port_10100_30001': 'ok',
        })
        self.assertEqual(self.pop.statut_ping, 'ok')

    def test_statut_ping_nok(self):
        """PING status NOK when any PING is NOK."""
        self.pop.write({
            'adresse_ip': '10.0.0.2',
            'plan_reseau': 'ok',
            'raccordement_ping': 'ok',
            'ping_cote_port': 'nok',
            'ping_cote_tfnet': 'ok',
            'port_10100_30001': 'ok',
        })
        self.assertEqual(self.pop.statut_ping, 'nok')

    def test_etat_supervision_ok(self):
        """Supervision OK when plan_reseau and etat_connecte are OK."""
        self.pop.write({
            'adresse_ip': '10.0.0.3',
            'plan_reseau': 'ok',
            'raccordement_ping': 'ok',
            'ping_cote_port': 'ok',
            'ping_cote_tfnet': 'ok',
            'port_10100_30001': 'ok',
        })
        self.assertEqual(self.pop.etat_supervision, 'ok')

    def test_etat_supervision_nok(self):
        """Supervision NOK when plan_reseau is NOK."""
        self.pop.write({
            'adresse_ip': '10.0.0.4',
            'plan_reseau': 'nok',
            'raccordement_ping': 'ok',
            'ping_cote_port': 'ok',
            'ping_cote_tfnet': 'ok',
            'port_10100_30001': 'ok',
        })
        self.assertEqual(self.pop.etat_supervision, 'nok')

    def test_unique_supervision_per_pop(self):
        """Only one POP record per code – supervision uniqueness is guaranteed
        by the POP site uniqueness constraint."""
        with self.assertRaises(Exception):
            self.env['ssi.pop.site'].create({
                'name': 'TEST-SUP-001',  # duplicate code
                'zone_id': self.zone.id,
                'type_pop_id': self.type_one.id,
            })
