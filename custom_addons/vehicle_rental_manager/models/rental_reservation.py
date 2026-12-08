# -*- coding: utf-8 -*-
import math

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

# States in which a reservation really blocks the vehicle.
BLOCKING_STATES = ('confirmed', 'ongoing')


class RentalReservation(models.Model):
    _name = 'rental.reservation'
    _description = 'Vehicle Rental Reservation'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'start_datetime desc, id desc'

    name = fields.Char(
        string='Reference', required=True, copy=False, readonly=True,
        default=lambda self: _('New'),
    )
    partner_id = fields.Many2one(
        'res.partner', string='Customer', required=True, tracking=True,
    )
    vehicle_id = fields.Many2one(
        'fleet.vehicle', string='Vehicle', required=True, tracking=True,
        domain="[('rental_available', '=', True)]",
    )
    user_id = fields.Many2one(
        'res.users', string='Agent', default=lambda self: self.env.user,
        tracking=True,
    )
    company_id = fields.Many2one(
        'res.company', string='Company', required=True,
        default=lambda self: self.env.company,
    )
    currency_id = fields.Many2one(
        'res.currency', related='company_id.currency_id', readonly=True,
    )

    start_datetime = fields.Datetime(
        string='Planned start', required=True, tracking=True,
        default=fields.Datetime.now,
    )
    end_datetime = fields.Datetime(
        string='Planned end', required=True, tracking=True,
    )
    actual_return_datetime = fields.Datetime(
        string='Actual return', readonly=True, copy=False,
    )

    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('confirmed', 'Confirmed'),
            ('ongoing', 'In progress'),
            ('returned', 'Returned'),
            ('closed', 'Closed'),
            ('cancelled', 'Cancelled'),
        ],
        string='Status', default='draft', required=True, copy=False,
        tracking=True,
    )

    duration_days = fields.Integer(
        string='Days', compute='_compute_duration_days', store=True,
    )
    daily_rate = fields.Float(
        string='Daily rate', related='vehicle_id.daily_rate', store=True,
    )
    total_amount = fields.Monetary(
        string='Total', compute='_compute_total_amount', store=True,
        currency_field='currency_id',
    )

    sale_order_id = fields.Many2one(
        'sale.order', string='Sale order', readonly=True, copy=False,
    )
    contract_sent = fields.Boolean(
        string='Contract sent', readonly=True, copy=False, tracking=True,
    )
    notes = fields.Text(string='Notes')

    inspection_ids = fields.One2many(
        'rental.inspection', 'reservation_id', string='Inspections',
    )
    inspection_count = fields.Integer(compute='_compute_inspection_count')

    # ------------------------------------------------------------------
    # Computes
    # ------------------------------------------------------------------
    @api.depends('start_datetime', 'end_datetime')
    def _compute_duration_days(self):
        for rec in self:
            if rec.start_datetime and rec.end_datetime and \
                    rec.end_datetime > rec.start_datetime:
                hours = (rec.end_datetime - rec.start_datetime).total_seconds() / 3600
                rec.duration_days = max(1, math.ceil(hours / 24))
            else:
                rec.duration_days = 0

    @api.depends('duration_days', 'daily_rate')
    def _compute_total_amount(self):
        # Seasonal / duration coefficients (rental.pricing.rule) come later.
        for rec in self:
            rec.total_amount = rec.duration_days * rec.daily_rate

    @api.depends('inspection_ids')
    def _compute_inspection_count(self):
        for rec in self:
            rec.inspection_count = len(rec.inspection_ids)

    # ------------------------------------------------------------------
    # Constraints
    # ------------------------------------------------------------------
    @api.constrains('start_datetime', 'end_datetime')
    def _check_dates(self):
        for rec in self:
            if rec.start_datetime and rec.end_datetime and \
                    rec.end_datetime <= rec.start_datetime:
                raise ValidationError(_('The end date must be after the start date.'))

    @api.constrains('vehicle_id', 'start_datetime', 'end_datetime', 'state')
    def _check_vehicle_overlap(self):
        """A vehicle cannot have two confirmed/ongoing reservations that overlap."""
        for rec in self:
            if rec.state not in BLOCKING_STATES:
                continue
            conflict = self.search([
                ('id', '!=', rec.id),
                ('vehicle_id', '=', rec.vehicle_id.id),
                ('state', 'in', BLOCKING_STATES),
                ('start_datetime', '<', rec.end_datetime),
                ('end_datetime', '>', rec.start_datetime),
            ], limit=1)
            if conflict:
                raise ValidationError(_(
                    'Vehicle %(vehicle)s is already reserved (%(ref)s) '
                    'during this period.',
                    vehicle=rec.vehicle_id.display_name, ref=conflict.name,
                ))

    # ------------------------------------------------------------------
    # ORM
    # ------------------------------------------------------------------
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code(
                    'rental.reservation') or _('New')
        return super().create(vals_list)

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------
    def action_confirm(self):
        for rec in self:
            if rec.state != 'draft':
                raise UserError(_('Only draft reservations can be confirmed.'))
            rec.state = 'confirmed'  # overlap constraint runs here
        # TODO (n8n step): call the webhook to generate the contract.

    def _open_inspection(self, inspection_type):
        """Open (creating it if needed) the entry or exit inspection."""
        self.ensure_one()
        inspection = self.inspection_ids.filtered(
            lambda i: i.inspection_type == inspection_type)[:1]
        if not inspection:
            inspection = self.env['rental.inspection'].create({
                'reservation_id': self.id,
                'inspection_type': inspection_type,
                'odometer': int(self.vehicle_id.odometer or 0),
            })
        return {
            'type': 'ir.actions.act_window',
            'name': _('Inspection'),
            'res_model': 'rental.inspection',
            'res_id': inspection.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_start(self):
        """Hand over the vehicle: opens the entry inspection.
        The reservation becomes 'In progress' when that inspection is validated."""
        self.ensure_one()
        if self.state != 'confirmed':
            raise UserError(_('Only confirmed reservations can start.'))
        return self._open_inspection('entry')

    def action_return(self):
        """Register the return: opens the exit inspection.
        The reservation becomes 'Returned' when that inspection is validated."""
        self.ensure_one()
        if self.state != 'ongoing':
            raise UserError(_('Only ongoing rentals can be returned.'))
        return self._open_inspection('exit')

    def _mark_ongoing(self):
        for rec in self:
            if rec.state != 'confirmed':
                raise UserError(_('The reservation must be confirmed before handover.'))
            rec.state = 'ongoing'

    def _mark_returned(self):
        for rec in self:
            if rec.state != 'ongoing':
                raise UserError(_('The rental must be in progress to be returned.'))
            rec.write({
                'state': 'returned',
                'actual_return_datetime': fields.Datetime.now(),
            })
        # TODO: return wizard -> generate the invoice.

    def action_view_inspections(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Inspections'),
            'res_model': 'rental.inspection',
            'view_mode': 'list,form',
            'domain': [('reservation_id', '=', self.id)],
            'context': {'default_reservation_id': self.id},
        }

    def action_close(self):
        for rec in self:
            if rec.state != 'returned':
                raise UserError(_('Only returned rentals can be closed.'))
            rec.state = 'closed'

    def action_cancel(self):
        for rec in self:
            if rec.state in ('returned', 'closed'):
                raise UserError(_('A returned or closed rental cannot be cancelled.'))
            rec.state = 'cancelled'

    def action_draft(self):
        for rec in self:
            if rec.state not in ('cancelled', 'confirmed'):
                raise UserError(_('Only confirmed or cancelled reservations can go back to draft.'))
            rec.state = 'draft'
