# -*- coding: utf-8 -*-
from datetime import timedelta

from odoo.exceptions import ValidationError
from odoo.tests import tagged

from .common import RentalCommon


@tagged('post_install', '-at_install')
class TestReservation(RentalCommon):

    def test_duration_and_total(self):
        # NOTE: if pricing rules change the total, adapt the expected value.
        reservation = self.make_reservation(days=3)
        self.assertEqual(reservation.duration_days, 3)
        self.assertEqual(reservation.total_amount, 300.0)

    def test_reference_sequence(self):
        reservation = self.make_reservation()
        self.assertTrue(reservation.name.startswith('RES/'))

    def test_end_must_be_after_start(self):
        with self.assertRaises(ValidationError):
            self.env['rental.reservation'].create({
                'partner_id': self.partner.id,
                'vehicle_id': self.vehicle.id,
                'start_datetime': self.base_start,
                'end_datetime': self.base_start - timedelta(days=1),
            })

    def test_overlap_is_refused(self):
        first = self.make_reservation(days=3)
        first.action_confirm()
        second = self.make_reservation(start_offset=1, days=3)
        with self.assertRaises(ValidationError):
            second.action_confirm()

    def test_back_to_back_is_allowed(self):
        first = self.make_reservation(days=3)
        first.action_confirm()
        second = self.make_reservation(start_offset=3, days=2)
        second.action_confirm()
        self.assertEqual(second.state, 'confirmed')

    def test_draft_does_not_block(self):
        self.make_reservation(days=3)  # stays draft
        other = self.make_reservation(start_offset=1, days=3)
        other.action_confirm()
        self.assertEqual(other.state, 'confirmed')

    def test_availability_helper(self):
        reservation = self.make_reservation(days=3)
        reservation.action_confirm()
        start, end = reservation.start_datetime, reservation.end_datetime
        self.assertFalse(self.vehicle._rently_is_available(
            start + timedelta(days=1), end + timedelta(days=1)))
        self.assertTrue(self.vehicle._rently_is_available(
            end, end + timedelta(days=2)))
        self.vehicle.rental_available = False
        self.assertFalse(self.vehicle._rently_is_available(
            end, end + timedelta(days=2)))
