from odoo.tests.common import TransactionCase
from odoo.exceptions import AccessError


class TestAccessRights(TransactionCase):

    def setUp(self):
        super().setUp()
        self.zone = self.env['ssi.zone'].create({
            'name': 'Test Zone Sec', 'code': 'TSEC',
        })
        self.type_pop = self.env['ssi.type.pop'].create({
            'name': 'MCO', 'code': 'MCO_SEC',
        })
        self.pop = self.env['ssi.pop.site'].create({
            'name': 'TEST-SEC-001',
            'zone_id': self.zone.id,
            'type_pop_id': self.type_pop.id,
        })

        # Create users with different groups
        self.user_reader = self.env['res.users'].create({
            'name': 'Test Reader',
            'login': 'test_reader_ssi',
            'groups_id': [(6, 0, [
                self.env.ref('samsic_ssi_pop.group_ssi_reader').id,
            ])],
        })
        self.user_technician = self.env['res.users'].create({
            'name': 'Test Technician',
            'login': 'test_tech_ssi',
            'groups_id': [(6, 0, [
                self.env.ref('samsic_ssi_pop.group_ssi_technician').id,
            ])],
        })
        self.user_supervisor = self.env['res.users'].create({
            'name': 'Test Supervisor',
            'login': 'test_sup_ssi',
            'groups_id': [(6, 0, [
                self.env.ref('samsic_ssi_pop.group_ssi_supervisor').id,
            ])],
            'zone_ids': [(6, 0, [self.zone.id])],
        })

    def test_reader_cannot_write_pop(self):
        """Reader cannot write on POP."""
        pop = self.pop.with_user(self.user_reader)
        with self.assertRaises(AccessError):
            pop.write({'detection_installation': 'ok'})

    def test_reader_cannot_create_pop(self):
        """Reader cannot create a POP."""
        with self.assertRaises(AccessError):
            self.env['ssi.pop.site'].with_user(self.user_reader).create({
                'name': 'FORBIDDEN-POP',
                'zone_id': self.zone.id,
                'type_pop_id': self.type_pop.id,
            })

    def test_reader_cannot_delete_pop(self):
        """Reader cannot delete a POP."""
        pop = self.pop.with_user(self.user_reader)
        with self.assertRaises(AccessError):
            pop.unlink()

    def test_technician_can_read_pop(self):
        """Technician can read POP."""
        pop = self.pop.with_user(self.user_technician)
        self.assertEqual(pop.name, 'TEST-SEC-001')

    def test_technician_can_write_pop(self):
        """Technician can update POP status fields."""
        pop = self.pop.with_user(self.user_technician)
        pop.write({'detection_installation': 'ok'})
        self.assertEqual(pop.detection_installation, 'ok')

    def test_technician_cannot_create_pop(self):
        """Technician cannot create a POP."""
        with self.assertRaises(AccessError):
            self.env['ssi.pop.site'].with_user(self.user_technician).create({
                'name': 'TECH-POP',
                'zone_id': self.zone.id,
                'type_pop_id': self.type_pop.id,
            })

    def test_technician_cannot_delete_pop(self):
        """Technician cannot delete a POP."""
        pop = self.pop.with_user(self.user_technician)
        with self.assertRaises(AccessError):
            pop.unlink()

    def test_technician_can_create_reserve(self):
        """Technician can create reserves."""
        reserve = self.env['ssi.reserve.tuyauterie'].with_user(
            self.user_technician).create({
                'pop_id': self.pop.id,
                'name': 'Tech reserve',
                'etat_criticite': 'normal',
            })
        self.assertTrue(reserve.id)

    def test_technician_can_update_reception_state(self):
        """Technician can update reception_state on POP."""
        pop = self.pop.with_user(self.user_technician)
        pop.write({'reception_state': 'ok'})
        self.assertEqual(pop.reception_state, 'ok')

    def test_reader_cannot_write_zone(self):
        """Reader cannot modify zone."""
        zone = self.zone.with_user(self.user_reader)
        with self.assertRaises(AccessError):
            zone.write({'name': 'Modified'})


class TestRecordRules(TransactionCase):

    def setUp(self):
        super().setUp()
        self.zone_a = self.env['ssi.zone'].create({
            'name': 'Zone A', 'code': 'ZA',
        })
        self.zone_b = self.env['ssi.zone'].create({
            'name': 'Zone B', 'code': 'ZB',
        })
        self.type_pop = self.env['ssi.type.pop'].create({
            'name': 'ONE', 'code': 'ONE_RR',
        })
        self.pop_a = self.env['ssi.pop.site'].create({
            'name': 'POP-ZONE-A',
            'zone_id': self.zone_a.id,
            'type_pop_id': self.type_pop.id,
        })
        self.pop_b = self.env['ssi.pop.site'].create({
            'name': 'POP-ZONE-B',
            'zone_id': self.zone_b.id,
            'type_pop_id': self.type_pop.id,
        })

        # Supervisor assigned only to Zone A
        self.user_sup_a = self.env['res.users'].create({
            'name': 'Supervisor A',
            'login': 'sup_zone_a',
            'groups_id': [(6, 0, [
                self.env.ref('samsic_ssi_pop.group_ssi_supervisor').id,
            ])],
            'zone_ids': [(6, 0, [self.zone_a.id])],
        })

    def test_supervisor_sees_only_own_zone(self):
        """Supervisor of Zone A sees only Zone A POPs."""
        pops = self.env['ssi.pop.site'].with_user(self.user_sup_a).search([])
        pop_names = pops.mapped('name')
        self.assertIn('POP-ZONE-A', pop_names)
        self.assertNotIn('POP-ZONE-B', pop_names)

    def test_supervisor_can_write_own_zone(self):
        """Supervisor can modify POP in their zone."""
        pop = self.pop_a.with_user(self.user_sup_a)
        pop.write({'detection_installation': 'ok'})
        self.assertEqual(pop.detection_installation, 'ok')

    def test_supervisor_cannot_access_other_zone(self):
        """Supervisor cannot access POP from another zone."""
        pop = self.pop_b.with_user(self.user_sup_a)
        with self.assertRaises(AccessError):
            pop.read(['name'])
