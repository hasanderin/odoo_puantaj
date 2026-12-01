import hmac
import ipaddress
import logging
from datetime import timedelta

import pytz

from odoo import fields, http
from odoo.exceptions import UserError, ValidationError
from odoo.http import request

_logger = logging.getLogger(__name__)

MAX_FAIL = 5          # bu kadar hatalı PIN'den sonra kilitle
LOCK_MINUTES = 10     # kilit süresi
DOUBLE_TAP_SECONDS = 60  # aynı kişinin art arda işlemini engelle


class QrPuantaj(http.Controller):

    # ---------- yardımcılar ----------
    def _client_ip(self):
        return request.httprequest.remote_addr or ""

    def _ip_allowed(self):
        ICP = request.env["ir.config_parameter"].sudo()
        if not ICP.get_param("qr_puantaj.ip_restrict"):
            return True  # kısıtlama kapalı: herkese açık
        raw = ICP.get_param("qr_puantaj.allowed_ips") or ""
        nets = []
        for part in raw.replace(";", ",").replace("\n", ",").split(","):
            part = part.strip()
            if not part:
                continue
            try:
                nets.append(ipaddress.ip_network(part, strict=False))
            except ValueError:
                _logger.warning("QR puantaj: geçersiz IP tanımı yok sayıldı: %s", part)
        if not nets:
            return False
        try:
            ip = ipaddress.ip_address(self._client_ip())
        except ValueError:
            return False
        if getattr(ip, "ipv4_mapped", None):
            ip = ip.ipv4_mapped
        return any(ip.version == n.version and ip in n for n in nets)

    def _employees(self):
        return request.env["hr.employee"].sudo().search([("pin", "!=", False)], order="name")

    def _local(self, dt, emp):
        tz = pytz.timezone(emp.tz or "Europe/Istanbul")
        return pytz.utc.localize(dt).astimezone(tz).strftime("%H:%M")

    def _render(self, **kw):
        values = {
            "employees": self._employees(),
            "employee_id": None,
            "message": None,
            "level": None,
        }
        values.update(kw)
        return request.render("qr_puantaj.page", values)

    # ---------- sayfa ----------
    @http.route("/puantaj", type="http", auth="public", methods=["GET", "POST"], csrf=True)
    def puantaj(self, **post):
        ip = self._client_ip()
        if not self._ip_allowed():
            return request.render("qr_puantaj.denied", {"ip": ip}, status=403)

        if request.httprequest.method != "POST":
            return self._render()

        try:
            emp_id = int(post.get("employee_id") or 0)
        except ValueError:
            emp_id = 0
        pin = (post.get("pin") or "").strip()
        Employee = request.env["hr.employee"].sudo()
        emp = Employee.browse(emp_id).exists()
        if not emp or not emp.pin:
            return self._render(message="Personel bulunamadı.", level="err")

        now = fields.Datetime.now()
        if emp.qr_lock_until and emp.qr_lock_until > now:
            kalan = int((emp.qr_lock_until - now).total_seconds() // 60) + 1
            return self._render(
                message="Çok fazla hatalı deneme. %s dk sonra tekrar deneyin." % kalan,
                level="err", employee_id=emp.id,
            )

        if not pin or not hmac.compare_digest(pin.encode(), emp.pin.encode()):
            fails = emp.qr_fail_count + 1
            if fails >= MAX_FAIL:
                emp.write({"qr_fail_count": 0, "qr_lock_until": now + timedelta(minutes=LOCK_MINUTES)})
                msg = "PIN hatalı. %s dk boyunca kilitlendi." % LOCK_MINUTES
            else:
                emp.write({"qr_fail_count": fails})
                msg = "PIN hatalı. Kalan deneme: %s" % (MAX_FAIL - fails)
            _logger.warning("QR puantaj: hatalı PIN employee=%s ip=%s", emp.id, ip)
            return self._render(message=msg, level="err", employee_id=emp.id)

        if emp.qr_fail_count or emp.qr_lock_until:
            emp.write({"qr_fail_count": 0, "qr_lock_until": False})

        # Art arda basmayı (çift tıklama / sayfa yenileme) engelle
        last = request.env["hr.attendance"].sudo().search(
            [("employee_id", "=", emp.id)], order="check_in desc", limit=1
        )
        if last:
            last_action = last.check_out or last.check_in
            if (now - last_action).total_seconds() < DOUBLE_TAP_SECONDS:
                yon = "çıkış" if last.check_out else "giriş"
                return self._render(
                    message="%s, az önce %s yaptınız (%s). Tekrar işlem için 1 dk bekleyin."
                    % (emp.name, yon, self._local(last_action, emp)),
                    level="warn", employee_id=emp.id,
                )

        try:
            att = emp._attendance_action_change()
        except (UserError, ValidationError) as e:
            return self._render(message=str(e.args[0] if e.args else e), level="err", employee_id=emp.id)

        _logger.info("QR puantaj: employee=%s attendance=%s ip=%s", emp.id, att.id, ip)
        if att.check_out:
            h = int(att.worked_hours)
            m = int(round((att.worked_hours - h) * 60))
            msg = "Güle güle %s. Çıkış: %s (çalışma süresi %s sa %s dk)" % (
                emp.name, self._local(att.check_out, emp), h, m)
        else:
            msg = "Hoş geldiniz %s. Giriş: %s" % (emp.name, self._local(att.check_in, emp))
        return self._render(message=msg, level="ok", employee_id=emp.id)
