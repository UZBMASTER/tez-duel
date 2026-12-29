import hashlib
import hmac

REVIVE_SKU = "revive"
REVIVE_AMOUNT_UZS = 5000


def build_payment_payload(user_id: int, provider: str) -> dict:
    return {
        "user_id": user_id,
        "sku": REVIVE_SKU,
        "amount_uzs": REVIVE_AMOUNT_UZS,
        "provider": provider,
    }


def verify_click_signature(
    secret_key: str,
    click_trans_id: str,
    service_id: str,
    merchant_trans_id: str,
    amount: str,
    action: str,
    sign_time: str,
    sign_string: str,
) -> bool:
    raw = f"{click_trans_id}{service_id}{secret_key}{merchant_trans_id}{amount}{action}{sign_time}"
    computed = hashlib.md5(raw.encode()).hexdigest()
    return hmac.compare_digest(computed, sign_string)