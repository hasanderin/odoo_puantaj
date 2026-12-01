from odoo import fields, models


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    qr_fail_count = fields.Integer(
        "QR Puantaj Hatalı PIN", default=0, copy=False, groups="hr.group_hr_user"
    )
    qr_lock_until = fields.Datetime(
        "QR Puantaj Kilit Bitişi", copy=False, groups="hr.group_hr_user"
    )
