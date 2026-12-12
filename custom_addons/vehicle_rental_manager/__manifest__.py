# -*- coding: utf-8 -*-
{
    'name': 'Vehicle Rental Manager',
    'version': '19.0.1.1.0',
    'summary': 'Vehicle rental: reservations, availability, pricing, inspections (Rently)',
    'author': 'Group 5 - ISG Sousse',
    'category': 'Services/Rental',
    'license': 'LGPL-3',
    'depends': ['base', 'mail', 'fleet', 'sale_management', 'portal', 'website'],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'security/rental_portal_security.xml',
        'data/sequence.xml',
        'views/fleet_vehicle_views.xml',
        'views/rental_reservation_views.xml',
        'views/rental_reservation_n8n_views.xml',
        'views/rental_inspection_views.xml',
        'views/menus.xml',
        'views/rental_reporting_views.xml',
        'views/portal_templates.xml',
        'views/website_templates.xml',
    ],
    'demo': [
        'data/demo.xml',
    ],
    'application': True,
    'installable': True,
}
