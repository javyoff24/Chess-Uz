# Chess-Uz

Telegram bot va Telegram Mini App orqali shaxmat o'ynash uchun MVP. Stack: Python 3.11, aiogram 3, FastAPI, SQLAlchemy, SQLite, python-chess, Stockfish, Vite va Chessground.

## Mini App interfeysi
- Mobil-first bosh sahifa, o‘yin sozlamalari, shaxmat doskasi, profil, reyting, kunlik masala, tahlil va sozlamalar ekranlari.
- Telegram theme, safe-area, haptic feedback, back navigation va WebSocket reconnect.
- Chessground + chess.js: klient yurishlarni ko‘rsatadi, yakuniy tekshiruv serverdagi python-chess orqali amalga oshadi.
- Cburnett dona to‘plami Chessground bilan birga keladi. Merida/Alpha hozircha UI tanlovlariga ulanmagan.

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
Mini App'dagi do‘st bilan o‘ynash va random matchmaking tugmalari hozircha UI darajasida; backendda raqib qidirish, taklifni qabul qilish va partiyaga qo‘shilish endpointlari yo‘q. Rang tanlash bot partiyasiga hali uzatilmaydi. Server-side soat hisoblash bazaviy, lekin live countdown, durang taklifi, ratingni yangilash, o‘yin tarixini saqlash, puzzle endpointlari va Stockfish tahlili hali to‘liq bajarilmagan. Profil statistikasi va tahlil sahifalari hozircha tayyor UI/placeholder hisoblanadi. Shuning uchun bu versiyani to‘liq production o‘yin deb hisoblamang.

## Litsenziyalar
- python-chess: GPL-3.0-or-later.
- Stockfish: GPL-3.0.
- Chessground: GPL-3.0-or-later.
- Chessground assetlari uchun upstream attribution shartlarini tekshiring.
