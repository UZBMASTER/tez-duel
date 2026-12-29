import base64
import hashlib
import hmac
import json
import time


def issue_round_token(secret: str, user_id: int, duel_id: int | None, ttl_sec: int = 8) -> str:
    now_ms = int(time.time() * 1000)
    payload = {
        "uid": user_id,
        "did": duel_id,
        "iat": now_ms,
        "exp": now_ms + ttl_sec * 1000,
    }
    raw = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode()).decode()
    sig = hmac.new(secret.encode(), raw.encode(), hashlib.sha256).hexdigest()
    return f"{raw}.{sig}"

def verify_round_token(secret: str, token: str) -> dict:
    try:
        raw, sig = token.split(".", 1)
    except ValueError:
        raise ValueError("Invalid token format")

    expected_sig = hmac.new(secret.encode(), raw.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected_sig, sig):
        raise ValueError("Invalid token signature")

    payload = json.loads(base64.urlsafe_b64decode(raw.encode()).decode())
    now_ms = int(time.time() * 1000)
    if now_ms > payload["exp"]:
        raise ValueError("Round token expired")
    return payload