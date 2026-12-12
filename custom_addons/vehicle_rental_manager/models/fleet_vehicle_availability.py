# -*- coding: utf-8 -*-
from odoo import api, models

BLOCKING_STATES = ('confirmed', 'ongoing')


class FleetVehicle(models.Model):
    """Availability helpers used by the website and the portal."""
    _inherit = 'fleet.vehicle'

    def _rently_is_available(self, start, end):
        """True if the vehicle can be rented for [start, end] (naive UTC datetimes)."""
        self.ensure_one()
        if not self.rental_available:
            return False
        conflicts = self.env['rental.reservation'].sudo().search_count([
            ('vehicle_id', '=', self.id),
            ('state', 'in', BLOCKING_STATES),
            ('start_datetime', '<', end),
            ('end_datetime', '>', start),
        ])
        return not conflicts

    @api.model
    def _rently_search_available(self, start, end):
        vehicles = self.search([('rental_available', '=', True)])
        return vehicles.filtered(lambda v: v._rently_is_available(start, end))
