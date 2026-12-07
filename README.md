# Telegram Chess — MVP

Telegram bot + Mini App shaxmat loyihasi. Python 3.11, aiogram 3, FastAPI, WebSocket, SQLAlchemy, python-chess, Stockfish va Chessground.

## Tarkib
- Telegram bot buyruqlari: /start, /play, /bot, /friend, /profile, /top, /history, /puzzle, /settings, /help.
- Telegram WebApp initData HMAC tekshiruvi.
- Server tomonida python-chess yurish tekshiruvi.
- Stockfish bot uchun 8 darajali Skill Level/depth konfiguratsiyasi.
- FastAPI REST va WebSocket.
- PostgreSQL yoki SQLite konfiguratsiyasi, Docker Compose.
- Chessground doskasi, PGN eksport va taslim bo‘lish.

## Lokal ishga tushirish
1. Python 3.11, Node.js 20+ va Stockfish o‘rnating.
2. .env.example faylini .env ga nusxalang va BOT_TOKEN hamda TELEGRAM_WEBAPP_URL ni kiriting.
3. Backend: `pip install -r requirements.txt`, so‘ng `uvicorn app.api:app --reload`.
4. Bot: `python -m app.bot`.
5. Frontend: `cd web && npm install && npm run dev`.
6. Telegram BotFather'da Mini App URL uchun HTTPS frontend domenini belgilang.

## Docker
```bash
cp .env.example .env
# .env qiymatlarini to‘ldiring
docker compose up --build
```
API: http://localhost:8000/health, web: http://localhost:5173.

## Test
```bash
pytest -q
```

## MVP cheklovlari
Bu boshlang‘ich skelet, production-ready to‘liq platforma emas. Matchmaking juftlash, do‘st taklifini qabul qilish, rating yangilash, to‘liq server clock/reconnect, durang taklifi, bot undo, tahlil/puzzle, ko‘p tillilik, Redis rate-limit va webhook/Nginx konfiguratsiyasi keyingi iteratsiyada bajarilishi kerak. WebSocket endpointida hozircha auth yo‘q; ommaviy deploydan oldin o‘yin a'zoligini tekshirish shart. FEN orqali board qayta tiklanganda oldingi yurishlar tarixi yo‘qoladi, shuning uchun repetition qoidasi production versiyada PGN/move log bilan hisoblanishi kerak.

## Litsenziyalar
- python-chess: GPL-3.0-or-later.
- Stockfish: GPL-3.0.
- Chessground: GPL-3.0-or-later.
- Chessground ichidagi piece assetlari va qo‘shimcha Lichess to‘plamlari uchun upstream litsenziya/attribution shartlarini alohida tekshiring.
- Telegram Web Apps SDK Telegram shartlariga muvofiq.
