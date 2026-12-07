# Chess-Uz

Telegram bot va Telegram Mini App orqali shaxmat o'ynash uchun MVP. Stack: Python 3.11, aiogram 3, FastAPI, SQLAlchemy, SQLite, python-chess, Stockfish, Vite va Chessground.

## Hozirgi imkoniyatlar
- Telegram Mini App initData imzosini serverda tekshirish.
- Serverda python-chess orqali yurishlarni tekshirish.
- Stockfish bilan 8 darajali bot rejimi.
- O'yin yaratish, yurish, taslim bo'lish va PGN eksport.
- FastAPI REST API va autentifikatsiyalangan WebSocket.
- Reyting jadvali API.

## Render deploy
1. Render Blueprint sahifasini ochib, yangi sync rejasini ko'ring.
2. chess-uz-api servisidagi BOT_TOKEN qiymatini BotFather tokeniga almashtiring.
3. Saqlash/redeploy qiling. TELEGRAM_WEBHOOK_SECRET avtomatik yaratiladi.
4. TELEGRAM_WEBAPP_URL Render static sayt domenidan avtomatik olinadi.
5. BotFather'da Mini App domeni sifatida chess-uz-web.onrender.com ni sozlang.

## Lokal ishga tushirish
1. Python 3.11, Node.js 20+ va Stockfish o'rnating.
2. .env.example faylini .env ga nusxalang va BOT_TOKEN ni kiriting.
3. Backend uchun: pip install -r requirements.txt
4. API: uvicorn app.api:app --reload
5. Bot polling: python -m app.bot
6. Frontend: web papkasida npm install va npm run dev.
7. Docker Compose ishlatilsa, SQLite ma'lumotlari ./data papkasida saqlanadi.

## Ma'lumotlar bazasi
PostgreSQL olib tashlangan, SQLite ishlatiladi. Render Free serverining fayl tizimi doimiy emas; restart, redeploy yoki instance almashganda SQLite ma'lumotlari yo'qolishi mumkin. Lokal Docker Compose esa ./data papkasini volume sifatida saqlaydi. Doimiy production ma'lumotlari uchun keyinchalik persistent disk yoki tashqi DB kerak bo'ladi.

## MVP cheklovlari
Do'stga taklifni qabul qilish va random matchmaking hali to'liq ulanmagan. Ratingni avtomatik hisoblash, server-side to'liq soat nazorati, durang taklifi, o'yin tarixini to'liq PGN sifatida saqlash va puzzle rejimi keyingi bosqichda bajarilishi kerak.

## Litsenziyalar
- python-chess: GPL-3.0-or-later.
- Stockfish: GPL-3.0.
- Chessground: GPL-3.0-or-later.
- Chessground assetlari uchun upstream attribution shartlarini tekshiring.
