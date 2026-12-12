# -*- coding: utf-8 -*-
from datetime import timedelta

from odoo import fields
from odoo.tests.common import TransactionCase


class RentalCommon(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        brand = cls.env['fleet.vehicle.brand'].create({'name': 'Test Brand'})
        model = cls.env['fleet.vehicle.model'].create(
            {'name': 'Test Model', 'brand_id': brand.id})
        cls.vehicle = cls.env['fleet.vehicle'].create({
            'model_id': model.id,
            'license_plate': 'TEST-001',
            'daily_rate': 100.0,
        })
        cls.partner = cls.env['res.partner'].create({'name': 'Test Customer'})
        cls.base_start = fields.Datetime.now().replace(microsecond=0) + timedelta(days=1)

    def make_reservation(self, start_offset=0, days=3, partner=None, vehicle=None):
        start = self.base_start + timedelta(days=start_offset)
        return self.env['rental.reservation'].create({
            'partner_id': (partner or self.partner).id,
            'vehicle_id': (vehicle or self.vehicle).id,
            'start_datetime': start,
            'end_datetime': start + timedelta(days=days),
        })
