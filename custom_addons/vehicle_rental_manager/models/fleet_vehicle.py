# -*- coding: utf-8 -*-
from odoo import fields, models


class FleetVehicle(models.Model):
    """Extend the native fleet vehicle with rental information."""
    _inherit = 'fleet.vehicle'

    rental_available = fields.Boolean(
        string='Available for rental',
        default=True,
        help='Uncheck to hide this vehicle from rental reservations.',
    )
    daily_rate = fields.Float(
        string='Daily rate',
        help='Base rental price per day.',
    )
    reservation_ids = fields.One2many(
        'rental.reservation', 'vehicle_id', string='Reservations',
    )
    reservation_count = fields.Integer(
        string='Reservation count', compute='_compute_reservation_count',
    )

    def _compute_reservation_count(self):
        data = self.env['rental.reservation']._read_group(
            [('vehicle_id', 'in', self.ids)], ['vehicle_id'], ['__count'],
        )
        counts = {vehicle.id: count for vehicle, count in data}
        for vehicle in self:
            vehicle.reservation_count = counts.get(vehicle.id, 0)

    def action_view_reservations(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Reservations',
            'res_model': 'rental.reservation',
            'view_mode': 'list,form,calendar',
            'domain': [('vehicle_id', '=', self.id)],
            'context': {'default_vehicle_id': self.id},
        }
