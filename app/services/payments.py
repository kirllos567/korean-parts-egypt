"""Payment providers.

Rule: an order becomes 'paid' only through (a) a Paymob server callback whose HMAC,
order reference, amount and currency all check out, or (b) an authorised admin
recording money actually received (audited). Browser redirects never change state.

Paymob adapter follows the public Intention API / Unified Checkout and transaction
callback HMAC documentation. It has NOT been exercised against a real Paymob account.
"""
import hashlib
import hmac
import json
import secrets
import urllib.request
from decimal import Decimal

HMAC_FIELDS = ("amount_cents", "created_at", "currency", "error_occured", "has_parent_transaction", "id",
               "integration_id", "is_3d_secure", "is_auth", "is_capture", "is_refunded", "is_standalone_payment",
               "is_voided", "order.id", "owner", "pending", "source_data.pan", "source_data.sub_type",
               "source_data.type", "success")


class PaymentError(Exception):
    pass


class Paymob:
    def __init__(self, cfg):
        self.secret = cfg.get("PAYMOB_SECRET_KEY")
        self.public = cfg.get("PAYMOB_PUBLIC_KEY")
        self.hmac_secret = cfg.get("PAYMOB_HMAC_SECRET")
        self.integration_ids = [int(x) for x in (cfg.get("PAYMOB_INTEGRATION_IDS") or "").split(",") if x.strip().isdigit()]
        self.base = (cfg.get("PAYMOB_BASE_URL") or "https://accept.paymob.com").rstrip("/")

    @property
    def configured(self):
        return bool(self.secret and self.public and self.hmac_secret and self.integration_ids)

    def create_checkout(self, order, notify_url, return_url):
        """Return (redirect_url, paymob_order_id)."""
        if not self.configured:
            raise PaymentError("Paymob is not configured")
        cents = int(order["total"] * 100)
        first, _, last = order["full_name"].partition(" ")
        body = {
            "amount": cents, "currency": "EGP", "payment_methods": self.integration_ids,
            "items": [{"name": f"Order {order['number']}", "amount": cents, "quantity": 1}],
            "billing_data": {"first_name": first or "-", "last_name": last or first or "-",
                             "phone_number": "+2" + order["phone"], "email": order["email"] or "NA", "country": "EGY"},
            # Unique per attempt; the order number is the part before '.'.
            "special_reference": f"{order['number']}.{secrets.token_hex(3)}",
            "notification_url": notify_url, "redirection_url": return_url,
        }
        request = urllib.request.Request(self.base + "/v1/intention/", data=json.dumps(body).encode(), method="POST",
                                         headers={"Authorization": f"Token {self.secret}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                data = json.load(response)
            client_secret = data["client_secret"]
            provider_order = str(int(data["intention_order_id"]))  # without it a callback cannot be trusted
        except Exception as exc:
            raise PaymentError(f"Paymob request failed: {type(exc).__name__}") from exc
        from urllib.parse import urlencode
        url = f"{self.base}/unifiedcheckout/?" + urlencode({"publicKey": self.public, "clientSecret": client_secret})
        return url, provider_order

    def signature(self, obj):
        parts = []
        for field in HMAC_FIELDS:
            value = obj
            for key in field.split("."):
                value = value.get(key) if isinstance(value, dict) else None
            if value is None:
                parts.append("")
            elif isinstance(value, bool):
                parts.append("true" if value else "false")
            else:
                parts.append(str(value))
        return hmac.new(self.hmac_secret.encode(), "".join(parts).encode(), hashlib.sha512).hexdigest()

    def verify(self, obj, received):
        return bool(self.hmac_secret and received) and hmac.compare_digest(self.signature(obj).encode(), received.lower().encode())


def record_transaction(db, obj):
    """Apply a verified Paymob transaction. Returns a short outcome string."""
    # merchant_order_id is NOT covered by the HMAC, so it is never used to pick the order.
    # order.id is signed; we match it to the id Paymob gave us when we created the payment.
    provider_order = str((obj.get("order") or {}).get("id"))
    txn = str(obj.get("id"))
    with db.transaction():
        order = db.one("""SELECT o.* FROM orders o JOIN payments p ON p.order_id=o.id
            WHERE p.provider='paymob_intent' AND p.provider_txn_id=$1 FOR UPDATE OF o""", provider_order)
        if not order:
            return "unknown order"
        amount = Decimal(int(obj.get("amount_cents") or 0)) / 100
        refunded = bool(obj.get("is_refunded") or obj.get("is_voided"))
        success = obj.get("success") is True and obj.get("pending") is False and not obj.get("error_occured")
        if refunded:
            status = "refunded"
        elif success and not obj.get("is_auth"):
            status = "paid" if amount == order["total"] and obj.get("currency") == "EGP" else "mismatch"
        else:
            status = "pending" if obj.get("pending") else "failed"
        db.execute("""INSERT INTO payments (order_id, provider, provider_txn_id, amount, status, details)
            VALUES ($1,'paymob',$2,$3,$4,$5) ON CONFLICT (provider, provider_txn_id) DO UPDATE SET status=EXCLUDED.status""",
                   order["id"], txn, amount, status, {"currency": obj.get("currency"), "success": obj.get("success")})
        if status == "paid" and order["payment_status"] != "refunded":
            db.update("orders", "id", order["id"], {"payment_status": "paid"})
            if order["status"] == "awaiting_payment":
                db.update("orders", "id", order["id"], {"status": "confirmed"})
                db.insert("order_events", {"order_id": order["id"], "status": "confirmed", "note": "payment verified"})
        elif status == "refunded" and order["payment_status"] == "paid":
            db.update("orders", "id", order["id"], {"payment_status": "refunded"})
        elif status == "failed" and order["payment_status"] == "unpaid":
            db.update("orders", "id", order["id"], {"payment_status": "failed"})
        return status
