import os

import requests

from odoo import _, models
from odoo.exceptions import UserError


class RentalReservationN8n(models.Model):
    """Intégration n8n : appel du webhook de génération du contrat."""
    _inherit = 'rental.reservation'

    def action_generate_contract(self):
        # URL et jeton lus dans les variables d'environnement (jamais dans le code)
        url = os.environ.get('N8N_WEBHOOK_URL')
        token = os.environ.get('N8N_WEBHOOK_TOKEN')
        if not url or not token:
            raise UserError(_("Intégration n8n non configurée (variables d'environnement absentes)."))
        for rec in self:
            try:
                resp = requests.post(
                    url,
                    json={'reservation_id': rec.id},
                    headers={'X-Rently-Token': token},
                    timeout=60,
                )
                resp.raise_for_status()
            except requests.RequestException as exc:
                rec.message_post(body=_("Échec de l'appel au workflow n8n : %s") % exc)
                raise UserError(_("Le workflow n8n n'a pas répondu : %s") % exc)
        return True
