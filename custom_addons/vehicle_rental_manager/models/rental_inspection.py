# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

INSPECTION_TYPES = [
    ('entry', 'Handover (entry)'),
    ('exit', 'Return (exit)'),
]

DAMAGE_ZONES = [
    ('front_bumper', 'Front bumper'),
    ('rear_bumper', 'Rear bumper'),
    ('hood', 'Hood'),
    ('trunk', 'Trunk'),
    ('roof', 'Roof'),
    ('left_front_door', 'Left front door'),
    ('left_rear_door', 'Left rear door'),
    ('right_front_door', 'Right front door'),
    ('right_rear_door', 'Right rear door'),
    ('windshield', 'Windshield'),
    ('rear_window', 'Rear window'),
    ('wheels', 'Wheels / tires'),
    ('interior', 'Interior'),
    ('other', 'Other'),
]


class RentalInspection(models.Model):
    """Digital check-in / check-out report of a vehicle."""
    _name = 'rental.inspection'
    _description = 'Vehicle Inspection (Entry / Exit)'
    _order = 'inspection_date desc, id desc'

    name = fields.Char(compute='_compute_name', store=True)
    reservation_id = fields.Many2one(
        'rental.reservation', string='Reservation', required=True,
        ondelete='cascade', index=True,
    )
    vehicle_id = fields.Many2one(
        related='reservation_id.vehicle_id', store=True, string='Vehicle',
    )
    partner_id = fields.Many2one(
        related='reservation_id.partner_id', store=True, string='Customer',
    )
    inspection_type = fields.Selection(
        INSPECTION_TYPES, string='Type', required=True,
    )
    inspection_date = fields.Datetime(
        string='Date', default=fields.Datetime.now, required=True,
    )
    agent_id = fields.Many2one(
        'res.users', string='Agent', default=lambda self: self.env.user,
    )
    state = fields.Selection(
        [('draft', 'Draft'), ('done', 'Validated')],
        default='draft', required=True, copy=False,
    )

    odometer = fields.Integer(string='Mileage (km)')
    fuel_level = fields.Selection(
        [
            ('empty', 'Empty'),
            ('quarter', '1/4'),
            ('half', '1/2'),
            ('three_quarters', '3/4'),
            ('full', 'Full'),
        ],
        string='Fuel level', default='full', required=True,
    )
    notes = fields.Text(string='Remarks')

    customer_signature = fields.Binary(string='Customer signature', attachment=True)
    signed_on = fields.Datetime(string='Signed on', readonly=True, copy=False)

    damage_ids = fields.One2many(
        'rental.inspection.damage', 'inspection_id', string='Damages',
    )
    total_damage_cost = fields.Float(
        string='Estimated damage cost', compute='_compute_damage_totals',
    )

    # Entry vs exit comparison (meaningful on exit inspections)
    entry_inspection_id = fields.Many2one(
        'rental.inspection', string='Entry inspection',
        compute='_compute_comparison',
    )
    entry_odometer = fields.Integer(compute='_compute_comparison')
    entry_fuel_level = fields.Selection(
        [
            ('empty', 'Empty'),
            ('quarter', '1/4'),
            ('half', '1/2'),
            ('three_quarters', '3/4'),
            ('full', 'Full'),
        ],
        string='Fuel at handover', compute='_compute_comparison',
    )
    km_driven = fields.Integer(string='Distance driven (km)', compute='_compute_comparison')
    new_damage_cost = fields.Float(
        string='New damage cost', compute='_compute_comparison',
    )

    # ------------------------------------------------------------------
    @api.depends('reservation_id.name', 'inspection_type')
    def _compute_name(self):
        labels = dict(INSPECTION_TYPES)
        for rec in self:
            rec.name = '%s - %s' % (
                rec.reservation_id.name or '', labels.get(rec.inspection_type, ''))

    @api.depends('damage_ids.estimated_cost')
    def _compute_damage_totals(self):
        for rec in self:
            rec.total_damage_cost = sum(rec.damage_ids.mapped('estimated_cost'))

    @api.depends('inspection_type', 'odometer', 'reservation_id.inspection_ids',
                 'reservation_id.inspection_ids.odometer',
                 'reservation_id.inspection_ids.fuel_level',
                 'damage_ids.is_new', 'damage_ids.estimated_cost')
    def _compute_comparison(self):
        for rec in self:
            entry = self.env['rental.inspection']
            if rec.inspection_type == 'exit':
                entry = rec.reservation_id.inspection_ids.filtered(
                    lambda i: i.inspection_type == 'entry')[:1]
            rec.entry_inspection_id = entry
            rec.entry_odometer = entry.odometer if entry else 0
            rec.entry_fuel_level = entry.fuel_level if entry else False
            rec.km_driven = (rec.odometer - entry.odometer) if entry else 0
            rec.new_damage_cost = sum(
                rec.damage_ids.filtered('is_new').mapped('estimated_cost'))

    # ------------------------------------------------------------------
    @api.constrains('reservation_id', 'inspection_type')
    def _check_unique_per_type(self):
        for rec in self:
            dup = self.search_count([
                ('id', '!=', rec.id),
                ('reservation_id', '=', rec.reservation_id.id),
                ('inspection_type', '=', rec.inspection_type),
            ])
            if dup:
                raise ValidationError(_(
                    'This reservation already has an inspection of this type.'))

    @api.constrains('odometer')
    def _check_odometer(self):
        for rec in self:
            if rec.odometer < 0:
                raise ValidationError(_('Mileage cannot be negative.'))

    # ------------------------------------------------------------------
    def action_validate(self):
        for rec in self:
            if rec.state == 'done':
                continue
            if not rec.customer_signature:
                raise UserError(_('The customer signature is required to validate.'))
            if rec.inspection_type == 'exit' and rec.entry_inspection_id \
                    and rec.odometer < rec.entry_odometer:
                raise UserError(_(
                    'Return mileage cannot be lower than the handover mileage (%s km).',
                    rec.entry_odometer))
            reservation = rec.reservation_id
            if rec.inspection_type == 'entry':
                reservation._mark_ongoing()
            else:
                reservation._mark_returned()
            rec.write({'state': 'done', 'signed_on': fields.Datetime.now()})
            reservation.message_post(body=_(
                '%(type)s inspection validated: %(km)s km, fuel %(fuel)s, '
                '%(n)s damage(s) recorded.',
                type=dict(INSPECTION_TYPES)[rec.inspection_type],
                km=rec.odometer,
                fuel=dict(self._fields['fuel_level'].selection)[rec.fuel_level],
                n=len(rec.damage_ids),
            ))

    def action_reset_draft(self):
        for rec in self:
            if rec.reservation_id.state in ('closed', 'cancelled'):
                raise UserError(_('The reservation is closed.'))
            rec.write({'state': 'draft', 'signed_on': False})


class RentalInspectionDamage(models.Model):
    _name = 'rental.inspection.damage'
    _description = 'Inspection Damage Line'
    _order = 'inspection_id, zone, id'

    inspection_id = fields.Many2one(
        'rental.inspection', required=True, ondelete='cascade', index=True,
    )
    zone = fields.Selection(DAMAGE_ZONES, string='Zone', required=True)
    severity = fields.Selection(
        [('minor', 'Minor'), ('moderate', 'Moderate'), ('severe', 'Severe')],
        string='Severity', default='minor', required=True,
    )
    description = fields.Char(string='Description')
    photo = fields.Image(string='Photo', max_width=1024, max_height=1024)
    estimated_cost = fields.Float(string='Estimated cost')
    is_new = fields.Boolean(
        string='New damage', compute='_compute_is_new',
        help='On an exit inspection: damage in a zone that was clean at handover.',
    )

    @api.depends('zone', 'inspection_id.inspection_type',
                 'inspection_id.reservation_id.inspection_ids.damage_ids.zone')
    def _compute_is_new(self):
        for dmg in self:
            insp = dmg.inspection_id
            if insp.inspection_type == 'exit':
                entry = insp.reservation_id.inspection_ids.filtered(
                    lambda i: i.inspection_type == 'entry')[:1]
                dmg.is_new = dmg.zone not in entry.damage_ids.mapped('zone')
            else:
                dmg.is_new = False
