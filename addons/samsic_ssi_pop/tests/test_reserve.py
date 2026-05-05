from odoo.tests.common import TransactionCase


class TestSsiReserve(TransactionCase):

    def setUp(self):
        super().setUp()
        self.zone = self.env['ssi.zone'].create({
            'name': 'Test Zone Res',
            'code': 'TRES',
        })
        self.type_one = self.env['ssi.type.pop'].create({
            'name': 'ONE', 'code': 'ONE_R',
        })
        self.pop = self.env['ssi.pop.site'].create({
            'name': 'TEST-RES-001',
            'zone_id': self.zone.id,
            'type_pop_id': self.type_one.id,
        })

    def test_reserve_workflow(self):
        """Test reserve state transitions."""
        reserve = self.env['ssi.reserve.tuyauterie'].create({
            'pop_id': self.pop.id,
            'name': 'Test reserve',
            'etat_criticite': 'critique',
        })
        self.assertEqual(reserve.state, 'ouverte')

        reserve.action_en_cours()
        self.assertEqual(reserve.state, 'en_cours')

        reserve.action_resoudre()
        self.assertEqual(reserve.state, 'resolue')
        self.assertTrue(reserve.date_resolution)

    def test_reserve_annuler_rouvrir(self):
        """Test cancel and reopen workflow."""
        reserve = self.env['ssi.reserve.tuyauterie'].create({
            'pop_id': self.pop.id,
            'name': 'Cancel test',
            'etat_criticite': 'normal',
        })
        reserve.action_annuler()
        self.assertEqual(reserve.state, 'annulee')

        reserve.action_rouvrir()
        self.assertEqual(reserve.state, 'ouverte')
        self.assertFalse(reserve.date_resolution)

    def test_gaz_vide_alert(self):
        """Test gas empty alert on POP."""
        self.env['ssi.reserve.tuyauterie'].create({
            'pop_id': self.pop.id,
            'name': 'Bouteille gaz vide',
            'etat_criticite': 'critique',
            'categorie': 'pression',
        })
        self.assertTrue(self.pop.has_gaz_vide_alert)

    def test_gaz_vide_alert_from_comment(self):
        """Test gas empty alert detected from comment text."""
        self.env['ssi.reserve.tuyauterie'].create({
            'pop_id': self.pop.id,
            'name': 'Reserve test',
            'etat_criticite': 'normal',
            'commentaire': 'Bouteille vide à remplacer',
        })
        self.assertTrue(self.pop.has_gaz_vide_alert)
