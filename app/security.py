import hashlib, hmac, json, time
from urllib.parse import parse_qsl
from fastapi import HTTPException
from app.config import settings

def validate_init_data(init_data: str, max_age: int = 86400) -> dict:
    """Validate Telegram WebApp initData using Telegram's HMAC-SHA256 scheme."""
    if not settings.bot_token:
        raise HTTPException(503, "Bot token sozlanmagan")
    pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = pairs.pop("hash", None)
    if not received_hash:
        raise HTTPException(401, "Telegram imzosi topilmadi")
    auth_date = int(pairs.get("auth_date", "0"))
    if auth_date <= 0 or time.time() - auth_date > max_age:
        raise HTTPException(401, "Telegram sessiyasi eskirgan")
    data_check = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret = hmac.new(b"WebAppData", settings.bot_token.encode(), hashlib.sha256).digest()
    expected = hmac.new(secret, data_check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, received_hash):
        raise HTTPException(401, "Telegram imzosi noto‘g‘ri")
    try:
        return json.loads(pairs["user"])
    except Exception:
        raise HTTPException(401, "Telegram foydalanuvchisi noto‘g‘ri")
