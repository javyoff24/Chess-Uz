# Chess Uz

Telegram bot va Telegram Mini App orqali shaxmat o‘ynash loyihasi. Stack: Python 3.11, aiogram 3, FastAPI, SQLAlchemy, SQLite, python-chess, Stockfish, Vite, chess.js va Chessground.

## Ishlaydigan imkoniyatlar
- Telegram WebApp initData imzosini serverda tekshirish.
- Stockfish botiga qarshi o‘yin (8 daraja), server tomonda python-chess bilan yurish tekshiruvi.
- Do‘stga taklif havolasi yuborish va Mini App orqali partiyaga qo‘shilish.
- Tasodifiy raqib qidirish: navbatda kutish va raqib qo‘shilganda WebSocket orqali yangilanish.
- Yurishlar, PGN, taslim bo‘lish, durang taklifi/qabul qilish.
- Partiya tugaganda natija va ELO statistikalarini yangilash (online partiyalar uchun).
- Profil, partiyalar tarixi va reyting jadvali API.
- REST API, Telegram webhook va autentifikatsiyalangan WebSocket.
- Light/dark theme, Telegram safe-area, haptic feedback va responsive Mini App.

## Render sozlash
1. Render Blueprint orqali chess-uz-api va chess-uz-web servislarini yarating.
2. chess-uz-api servisida BOT_TOKEN ni BotFather tokeni bilan to‘ldiring. Tokenni GitHub’ga yozmang.
3. TELEGRAM_WEBHOOK_SECRET avtomatik generatsiya qilinadi.
4. TELEGRAM_WEBAPP_URL frontend static domenidan olinadi.
5. BotFather’da Mini App domenini chess-uz-web.onrender.com (yoki sizning domeningiz) qilib sozlang.
6. GitHub main branch push qilinganda Render auto-deploy yoqilgan bo‘lsa servislar yangilanadi.

## Lokal ishga tushirish
- Python 3.11, Node.js 20+ va Stockfish o‘rnating.
- .env.example ni .env ga nusxalang va BOT_TOKEN ni kiriting.
- API: pip install -r requirements.txt so‘ng uvicorn app.api:app --reload.
- Lokal bot polling: python -m app.bot (API lokal rejimda RENDER_EXTERNAL_URL bo‘lmasa webhook o‘rnatmaydi).
- Frontend: cd web && npm install && npm run dev.
- Docker Compose: docker compose up --build.

## Ma’lumotlar bazasi
PostgreSQL ishlatilmaydi; SQLite ishlatiladi. Render Free fayl tizimi doimiy emas, shuning uchun restart/redeploy/instance almashtirilganda partiyalar va reytinglar yo‘qolishi mumkin. Production uchun Render persistent disk yoki tashqi PostgreSQL kerak. Joriy Blueprint bepul va disksiz holatda qoladi.

## Hozirgi cheklovlar
- Bot bilan o‘yinda foydalanuvchi oq donalarda o‘ynaydi; rang tanlash hozircha qo‘llanmaydi.
- Cheksiz vaqt nazorati yo‘q; 1–180 daqiqali partiyalar ishlaydi.
- Kunlik puzzle hozircha ikki dona mate-in-one masalasini kunma-kun almashtiradi; katta puzzle katalogi va progress statistikasi hali yo‘q. Stockfish tahlili joriy pozitsiyani baholaydi, yurishma-yurish tahlil emas.
- Durang taklifi Mini App ochiq turgan ikki o‘yinchi orasida ishlaydi; raqib taklifni yana bosib qabul qiladi.
- ELO online (friend/random) partiyalarda oddiy ±16 qadam bilan o‘zgaradi; bot o‘yinlari ELO ga ta’sir qilmaydi.
- Render Free + SQLite doimiy ma’lumot saqlash uchun production darajasida emas.

## Testlar
GitHub Actions backend sintaksisi/unit testlarini va frontend Vite build'ini tekshiradi.
