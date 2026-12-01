from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    qr_puantaj_ip_restrict = fields.Boolean(
        "QR Puantaj IP Kısıtlaması",
        config_parameter="qr_puantaj.ip_restrict",
        help="Açıksa /puantaj sayfası yalnızca aşağıdaki IP'lerden kullanılabilir.",
    )
    qr_puantaj_allowed_ips = fields.Char(
        "İzinli IP'ler",
        config_parameter="qr_puantaj.allowed_ips",
        help="Birden fazla IP virgülle ayrılır. Tek IP (85.105.1.2) veya ağ (192.168.1.0/24) yazılabilir.",
    )
