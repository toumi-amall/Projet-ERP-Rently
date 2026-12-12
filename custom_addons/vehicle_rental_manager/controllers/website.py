# -*- coding: utf-8 -*-
import math
from datetime import datetime

from odoo import _, http
from odoo.http import request


def _parse_day(value, hour=9):
    try:
        return datetime.strptime(value, '%Y-%m-%d').replace(hour=hour)
    except (TypeError, ValueError):
        return None


class RentlyWebsite(http.Controller):

    # ------------------------------------------------------------------
    @staticmethod
    def _date_range(start, end):
        """Return (start_dt, end_dt, error). Datetimes are None when invalid."""
        start_dt, end_dt = _parse_day(start), _parse_day(end)
        error = None
        if start_dt and end_dt:
            if end_dt <= start_dt:
                error = _('The return date must be after the start date.')
            elif start_dt.date() < datetime.utcnow().date():
                error = _('The start date cannot be in the past.')
        elif start or end:
            error = _('Please choose both a start date and an end date.')
        if error:
            return None, None, error
        return start_dt, end_dt, None

    def _logged_partner(self):
        user = request.env.user
        return None if user._is_public() else user.partner_id

    def _detail_values(self, vehicle, start, end, error=None, form=None):
        start_dt, end_dt, range_error = self._date_range(start, end)
        estimate = None
        available = None
        if start_dt and end_dt:
            available = vehicle._rently_is_available(start_dt, end_dt)
            days = max(1, math.ceil((end_dt - start_dt).total_seconds() / 86400))
            estimate = {'days': days, 'amount': days * vehicle.daily_rate}
        return {
            'vehicle': vehicle,
            'start': start,
            'end': end,
            'available': available,
            'estimate': estimate,
            'error': error or range_error,
            'form': form or {},
            'logged_partner': self._logged_partner(),
        }

    # ------------------------------------------------------------------
    @http.route('/vehicles', type='http', auth='public', website=True)
    def vehicle_catalog(self, start=None, end=None, **kw):
        start_dt, end_dt, error = self._date_range(start, end)
        Vehicle = request.env['fleet.vehicle'].sudo()
        if start_dt and end_dt:
            vehicles = Vehicle._rently_search_available(start_dt, end_dt)
        else:
            vehicles = Vehicle.search([('rental_available', '=', True)])
        return request.render('vehicle_rental_manager.vehicle_catalog', {
            'vehicles': vehicles,
            'start': start,
            'end': end,
            'error': error,
            'dates_selected': bool(start_dt and end_dt),
        })

    @http.route('/vehicles/<int:vehicle_id>', type='http', auth='public', website=True)
    def vehicle_detail(self, vehicle_id, start=None, end=None, **kw):
        vehicle = request.env['fleet.vehicle'].sudo().browse(vehicle_id).exists()
        if not vehicle or not vehicle.rental_available:
            return request.not_found()
        return request.render('vehicle_rental_manager.vehicle_detail',
                              self._detail_values(vehicle, start, end))

    @http.route('/rently/book', type='http', auth='public', website=True,
                methods=['POST'], csrf=True)
    def book(self, vehicle_id=None, start=None, end=None, name=None, email=None,
             phone=None, notes=None, **kw):
        try:
            vehicle = request.env['fleet.vehicle'].sudo().browse(int(vehicle_id)).exists()
        except (TypeError, ValueError):
            vehicle = None
        if not vehicle or not vehicle.rental_available:
            return request.not_found()

        form = {'name': name, 'email': email, 'phone': phone, 'notes': notes}

        def back(message):
            return request.render('vehicle_rental_manager.vehicle_detail',
                                  self._detail_values(vehicle, start, end, message, form))

        start_dt, end_dt, error = self._date_range(start, end)
        if error or not (start_dt and end_dt):
            return back(error or _('Please choose the rental dates.'))
        if not vehicle._rently_is_available(start_dt, end_dt):
            return back(_('Sorry, this vehicle is not available for these dates.'))

        partner = self._logged_partner()
        if not partner:
            if not (name and email):
                return back(_('Please enter your name and email.'))
            Partner = request.env['res.partner'].sudo()
            partner = Partner.search([('email', '=ilike', email.strip())], limit=1)
            if not partner:
                partner = Partner.create({
                    'name': name.strip(),
                    'email': email.strip(),
                    'phone': (phone or '').strip(),
                })

        reservation = request.env['rental.reservation'].sudo().create({
            'partner_id': partner.id,
            'vehicle_id': vehicle.id,
            'start_datetime': start_dt,
            'end_datetime': end_dt,
            'notes': notes or '',
            'user_id': False,
        })
        reservation.message_post(body=_('Booking request received from the website.'))
        return request.render('vehicle_rental_manager.vehicle_booked', {
            'reservation': reservation,
        })
