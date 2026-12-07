import asyncio
from aiogram import Bot, Dispatcher, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
from app.config import settings

router = Router()

def mini_app_url():
    url = (settings.telegram_webapp_url or "").strip()
    if not url:
        return ""
    return url if url.startswith("https://") else "https://" + url

def app_button():
    url = mini_app_url()
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
        text="♟ Shaxmat o‘ynash", web_app=WebAppInfo(url=url))]]) if url else None

def menu_text():
    return ("♟ <b>Chess Uz</b>\n\n"
            "Do‘stlar bilan yoki Stockfish botiga qarshi shaxmat o‘ynang.\n\n"
            "♟ <b>Buyruqlar</b>\n/play — o‘yinni ochish\n/profile — profil\n"
            "/top — reyting\n/history — partiyalar tarixi\n/help — yordam")

@router.message(CommandStart())
async def start(message: Message):
    payload = (message.text or "").split(maxsplit=1)
    deep = payload[1] if len(payload) > 1 else ""
    keyboard = app_button()
    text = menu_text()
    if deep.startswith("join_"):
        text = "♟ Sizga shaxmat taklifi yuborildi! Mini App’ni ochib, partiyaga qo‘shiling.\n\n" + text
    if not keyboard:
        text += "\n\n⚠️ Mini App manzili sozlanmagan. Render’da TELEGRAM_WEBAPP_URL ni tekshiring."
    await message.answer(text, reply_markup=keyboard, parse_mode="HTML")

@router.message(Command("play"))
@router.message(Command("bot"))
@router.message(Command("friend"))
async def play(message: Message):
    keyboard = app_button()
    await message.answer("O‘yinni tanlang va sozlang:" if keyboard else
                         "Mini App manzili sozlanmagan. Render’da TELEGRAM_WEBAPP_URL ni tekshiring.",
                         reply_markup=keyboard)

@router.message(Command("profile"))
async def profile(message: Message):
    await message.answer("Profilingiz, ELO reytingi va natijalar Mini App ichida ko‘rinadi.", reply_markup=app_button())

@router.message(Command("top"))
async def top(message: Message):
    await message.answer("🏆 Reyting jadvalini oching:", reply_markup=app_button())

@router.message(Command("history"))
async def history(message: Message):
    await message.answer("♟ Oxirgi partiyalar tarixini ko‘rish:", reply_markup=app_button())

@router.message(Command("puzzle"))
async def puzzle(message: Message):
    await message.answer("🧩 Kunlik shaxmat masalalari Mini App ichida ochiladi.", reply_markup=app_button())

@router.message(Command("settings"))
async def settings_cmd(message: Message):
    await message.answer("⚙️ Mavzu, doska va tovush sozlamalari:", reply_markup=app_button())

@router.message(Command("help"))
async def help_cmd(message: Message):
    await message.answer(menu_text(), reply_markup=app_button(), parse_mode="HTML")

async def main():
    if not settings.bot_token:
        raise RuntimeError("BOT_TOKEN muhit o‘zgaruvchisiga kiritilishi kerak")
    bot = Bot(settings.bot_token)
    dp = Dispatcher()
    dp.include_router(router)
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())
