# -*- coding: utf-8 -*-
from odoo.tests import tagged
from odoo.tests.common import new_test_user

from .common import RentalCommon


@tagged('post_install', '-at_install')
class TestPortalAccess(RentalCommon):

    def test_portal_user_sees_only_own_reservations(self):
        portal_user = new_test_user(
            self.env, login='rently_portal_test', groups='base.group_portal')
        own = self.make_reservation(partner=portal_user.partner_id)
        other = self.make_reservation(start_offset=20)
        visible = self.env['rental.reservation'].with_user(portal_user).search([])
        self.assertIn(own, visible)
        self.assertNotIn(other, visible)
