import os
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.auth import verify_telegram_init_data
from app.db import get_conn, init_db
from app.rounds import issue_round_token, verify_round_token

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ROUND_SECRET = os.getenv("ROUND_SIGNING_SECRET", "dev-secret")

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://tez-duel-2.onrender.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    init_db()


class AuthIn(BaseModel):
    init_data: str


class StartRoundIn(BaseModel):
    init_data: str
    duel_id: int | None = None


class SubmitRoundIn(BaseModel):
    init_data: str
    round_token: str
    score_ms: int


@app.post("/auth")
def auth(data: AuthIn):
    try:
        user = verify_telegram_init_data(data.init_data, BOT_TOKEN)
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))

    tg_id = int(user["id"])
    username = user.get("username", "")
    with get_conn() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO users (tg_id, username) VALUES (?, ?)",
            (tg_id, username),
        )
        row = conn.execute("SELECT * FROM users WHERE tg_id = ?", (tg_id,)).fetchone()
    return {"ok": True, "user": dict(row)}


@app.post("/round/start")
def start_round(data: StartRoundIn):
    try:
        user = verify_telegram_init_data(data.init_data, BOT_TOKEN)
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))

    user_id = int(user["id"])
    token = issue_round_token(ROUND_SECRET, user_id=user_id, duel_id=data.duel_id)
    return {"round_token": token}


@app.post("/round/submit")
def submit_round(data: SubmitRoundIn):
    try:
        user = verify_telegram_init_data(data.init_data, BOT_TOKEN)
        payload = verify_round_token(ROUND_SECRET, data.round_token)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    user_id = int(user["id"])
    if payload["uid"] != user_id:
        raise HTTPException(status_code=403, detail="Token user mismatch")

    if data.score_ms < 100 or data.score_ms > 5500:
        raise HTTPException(status_code=400, detail="Invalid score_ms")

    with get_conn() as conn:
        duel_id = payload.get("did")
        status = "won"
        if duel_id:
            duel = conn.execute(
                "SELECT target_score_ms FROM duels WHERE id = ?", (duel_id,)
            ).fetchone()
            if duel and data.score_ms >= duel["target_score_ms"]:
                status = "lost"

        conn.execute(
            "INSERT INTO attempts (user_id, duel_id, score_ms, status) VALUES (?, ?, ?, ?)",
            (user_id, duel_id, data.score_ms, status),
        )
        if status == "won":
            conn.execute(
                "UPDATE users SET streak = streak + 1, best_ms = MIN(COALESCE(best_ms, ?), ?) WHERE tg_id = ?",
                (data.score_ms, data.score_ms, user_id),
            )
        else:
            conn.execute("UPDATE users SET streak = 0 WHERE tg_id = ?", (user_id,))

    return {"ok": True, "status": status, "score_ms": data.score_ms}
from app.payments import REVIVE_AMOUNT_UZS, REVIVE_SKU, build_payment_payload


class CreateReviveIn(BaseModel):
    init_data: str
    provider: str = "click"  # "click" yoki "payme"


class ConfirmReviveIn(BaseModel):
    payment_id: int


@app.post("/payment/revive/create")
def create_revive_payment(data: CreateReviveIn):
    try:
        user = verify_telegram_init_data(data.init_data, BOT_TOKEN)
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))

    if data.provider not in ("click", "payme"):
        raise HTTPException(status_code=400, detail="Provider must be click or payme")

    tg_id = int(user["id"])
    payload = build_payment_payload(tg_id, data.provider)

    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO payments (user_id, sku, amount_uzs, provider, status) VALUES (?, ?, ?, ?, 'pending')",
            (payload["user_id"], payload["sku"], payload["amount_uzs"], payload["provider"]),
        )
        payment_id = cur.lastrowid

    return {
        "ok": True,
        "payment_id": payment_id,
        "sku": REVIVE_SKU,
        "amount_uzs": REVIVE_AMOUNT_UZS,
        "provider": data.provider,
    }


@app.post("/payment/revive/confirm-dev")
def confirm_revive_dev(data: ConfirmReviveIn):
    # Faqat lokal test uchun; haqiqiy Click/Payme webhook'da imzo tekshiriladi
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM payments WHERE id = ?", (data.payment_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Payment not found")
        conn.execute("UPDATE payments SET status = 'paid' WHERE id = ?", (data.payment_id,))
    return {"ok": True, "payment_id": data.payment_id, "status": "paid"}
