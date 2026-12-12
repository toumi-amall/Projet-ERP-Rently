import logging
import os
import threading

import requests

from odoo import _, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


def _call_webhook(url, token, reservation_id):
    """Appelle le webhook n8n (exécuté dans un fil séparé, après le commit)."""
    try:
        resp = requests.post(
            url,
            json={'reservation_id': reservation_id},
            headers={'X-Rently-Token': token},
            timeout=120,
        )
        resp.raise_for_status()
    except requests.RequestException as exc:
        _logger.warning(
            "n8n: échec du webhook pour la réservation %s : %s", reservation_id, exc)


class RentalReservationN8n(models.Model):
    """Intégration n8n : génération du contrat à la confirmation ou sur demande."""
    _inherit = 'rental.reservation'

    def _n8n_config(self):
        # URL et jeton lus dans les variables d'environnement (jamais dans le code)
        return os.environ.get('N8N_WEBHOOK_URL'), os.environ.get('N8N_WEBHOOK_TOKEN')

    def action_generate_contract(self):
        """Bouton manuel : appel synchrone, avec message d'erreur pour l'agent."""
        url, token = self._n8n_config()
        if not url or not token:
            raise UserError(
                _("Intégration n8n non configurée (variables d'environnement absentes)."))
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

    def action_confirm(self):
        """Confirme, puis déclenche le contrat une fois la transaction validée."""
        res = super().action_confirm()
        url, token = self._n8n_config()
        ids = self.filtered(lambda r: not r.contract_sent).ids
        if url and token and ids:
            def _fire():
                for rid in ids:
                    threading.Thread(
                        target=_call_webhook, args=(url, token, rid), daemon=True,
                    ).start()
            self.env.cr.postcommit.add(_fire)
        return res
