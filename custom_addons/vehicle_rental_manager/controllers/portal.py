# -*- coding: utf-8 -*-
import base64

from odoo import http
from odoo.exceptions import AccessError
from odoo.http import content_disposition, request
from odoo.addons.portal.controllers.portal import CustomerPortal


class RentalPortal(CustomerPortal):

    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        if 'reservation_count' in counters:
            Reservation = request.env['rental.reservation']
            values['reservation_count'] = (
                Reservation.search_count([]) if Reservation.has_access('read') else 0)
        return values

    def _get_reservation(self, reservation_id):
        reservation = request.env['rental.reservation'].browse(reservation_id).exists()
        if not reservation:
            return None
        try:
            reservation.check_access('read')
        except AccessError:
            return None
        return reservation

    @http.route('/my/reservations', type='http', auth='user', website=True)
    def portal_my_reservations(self, **kw):
        reservations = request.env['rental.reservation'].search(
            [], order='start_datetime desc', limit=100)
        return request.render('vehicle_rental_manager.portal_my_reservations', {
            'reservations': reservations,
            'page_name': 'reservations',
        })

    @http.route('/my/reservations/<int:reservation_id>', type='http',
                auth='user', website=True)
    def portal_reservation_detail(self, reservation_id, **kw):
        reservation = self._get_reservation(reservation_id)
        if not reservation:
            return request.redirect('/my')
        contracts = request.env['ir.attachment'].sudo().search([
            ('res_model', '=', 'rental.reservation'),
            ('res_id', '=', reservation.id),
            ('mimetype', '=', 'application/pdf'),
        ])
        return request.render('vehicle_rental_manager.portal_reservation_page', {
            'reservation': reservation,
            'contracts': contracts,
            'page_name': 'reservations',
        })

    @http.route('/my/reservations/<int:reservation_id>/contract/<int:attachment_id>',
                type='http', auth='user', website=True)
    def portal_reservation_contract(self, reservation_id, attachment_id, **kw):
        reservation = self._get_reservation(reservation_id)
        if not reservation:
            return request.redirect('/my')
        attachment = request.env['ir.attachment'].sudo().search([
            ('id', '=', attachment_id),
            ('res_model', '=', 'rental.reservation'),
            ('res_id', '=', reservation.id),
        ], limit=1)
        if not attachment:
            return request.not_found()
        content = base64.b64decode(attachment.datas or b'')
        return request.make_response(content, headers=[
            ('Content-Type', attachment.mimetype or 'application/pdf'),
            ('Content-Length', len(content)),
            ('Content-Disposition', content_disposition(attachment.name)),
        ])
