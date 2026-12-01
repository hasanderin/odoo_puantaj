from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    qr_puantaj_allowed_ips = fields.Char(
        "QR Puantaj İzinli IP'ler",
        config_parameter="qr_puantaj.allowed_ips",
        help="Virgülle ayırın. Tek IP (85.105.1.2) veya ağ (192.168.1.0/24) yazılabilir. "
        "Boş bırakılırsa sayfa kimseye açılmaz.",
    )
