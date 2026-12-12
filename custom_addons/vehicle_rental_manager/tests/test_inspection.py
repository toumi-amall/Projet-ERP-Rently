# -*- coding: utf-8 -*-
import base64

from odoo.exceptions import UserError
from odoo.tests import tagged

from .common import RentalCommon

SIGNATURE = base64.b64encode(b'signature')


@tagged('post_install', '-at_install')
class TestInspection(RentalCommon):

    def test_full_flow(self):
        # NOTE: if the return step was replaced by a wizard, adapt this test.
        reservation = self.make_reservation()
        reservation.action_confirm()

        # Handover (entry)
        action = reservation.action_start()
        entry = self.env['rental.inspection'].browse(action['res_id'])
        self.assertEqual(entry.inspection_type, 'entry')
        with self.assertRaises(UserError):  # signature missing
            entry.action_validate()
        entry.write({'odometer': 1000, 'customer_signature': SIGNATURE,
                     'damage_ids': [(0, 0, {'zone': 'front_bumper', 'estimated_cost': 50.0})]})
        entry.action_validate()
        self.assertEqual(reservation.state, 'ongoing')

        # Return (exit)
        action = reservation.action_return()
        exit_ = self.env['rental.inspection'].browse(action['res_id'])
        self.assertEqual(exit_.inspection_type, 'exit')
        exit_.write({'odometer': 900, 'customer_signature': SIGNATURE})
        with self.assertRaises(UserError):  # mileage lower than at handover
            exit_.action_validate()
        exit_.write({
            'odometer': 1450,
            'damage_ids': [
                (0, 0, {'zone': 'front_bumper', 'estimated_cost': 50.0}),  # already there
                (0, 0, {'zone': 'hood', 'estimated_cost': 80.0}),          # new damage
            ],
        })
        exit_.action_validate()
        self.assertEqual(reservation.state, 'returned')
        self.assertTrue(reservation.actual_return_datetime)
        self.assertEqual(exit_.km_driven, 450)
        self.assertEqual(exit_.new_damage_cost, 80.0)

    def test_handover_needs_confirmed_reservation(self):
        reservation = self.make_reservation()  # still draft
        with self.assertRaises(UserError):
            reservation.action_start()
