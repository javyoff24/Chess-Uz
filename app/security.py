import hashlib, hmac, json, time
from urllib.parse import parse_qsl
from fastapi import HTTPException
from app.config import settings

def validate_init_data(init_data: str, max_age: int = 86400) -> dict:
    """Validate Telegram WebApp initData using Telegram HMAC-SHA256."""
    if not settings.bot_token:
        raise HTTPException(503, "Bot token sozlanmagan")
    if not init_data:
        raise HTTPException(401, "Telegram Mini App ma'lumotlari topilmadi")
    pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = pairs.pop("hash", None)
    if not received_hash:
        raise HTTPException(401, "Telegram imzosi topilmadi")
    try:
        auth_date = int(pairs.get("auth_date", "0"))
    except (TypeError, ValueError):
        raise HTTPException(401, "Telegram sessiya sanasi noto'g'ri")
    now = int(time.time())
    if auth_date <= 0 or auth_date > now + 60 or now - auth_date > max_age:
        raise HTTPException(401, "Telegram sessiyasi eskirgan. Mini App ni qayta oching.")
    data_check = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret = hmac.new(b"WebAppData", settings.bot_token.encode(), hashlib.sha256).digest()
    expected = hmac.new(secret, data_check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, received_hash):
        raise HTTPException(401, "Telegram imzosi noto'g'ri")
    try:
        user = json.loads(pairs["user"])
        if not isinstance(user, dict) or not isinstance(user.get("id"), int):
            raise ValueError("Missing Telegram user id")
        return user
    except (KeyError, TypeError, ValueError, json.JSONDecodeError):
        raise HTTPException(401, "Telegram foydalanuvchisi noto'g'ri")
