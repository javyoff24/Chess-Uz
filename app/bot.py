import asyncio
from aiogram import Bot, Dispatcher, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
from app.config import settings

router = Router()

def app_button():
    if not settings.telegram_webapp_url:
        return None
    url = settings.telegram_webapp_url.strip()
    if not url.startswith(("https://", "http://")):
        url = f"https://{url}"
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="♟ Shaxmat o‘ynash", web_app=WebAppInfo(url=url))
    ]])

def app_unavailable_text():
    return "Mini App manzili hali sozlanmagan. Render’da TELEGRAM_WEBAPP_URL qiymatini kiriting."

@router.message(CommandStart())
async def start(message: Message):
    keyboard = app_button()
    text = "♟ <b>Telegram Chess</b>\n\nDo‘stlaringiz bilan yoki Stockfish botiga qarshi shaxmat o‘ynang."
    if keyboard is None:
        text += "\n\n" + app_unavailable_text()
    await message.answer(text, reply_markup=keyboard, parse_mode="HTML")

@router.message(Command("play"))
async def play(message: Message):
    keyboard = app_button()
    await message.answer("O‘yinni boshlash uchun Mini App’ni oching." if keyboard else app_unavailable_text(), reply_markup=keyboard)

@router.message(Command("bot"))
async def bot_game(message: Message):
    keyboard = app_button()
    await message.answer("Bot bilan o‘yin Mini App ichida mavjud." if keyboard else app_unavailable_text(), reply_markup=keyboard)

@router.message(Command("friend"))
async def friend(message: Message):
    keyboard = app_button()
    await message.answer("Do‘st bilan o‘ynash uchun Mini App ichida taklif yarating." if keyboard else app_unavailable_text(), reply_markup=keyboard)

@router.message(Command("profile"))
async def profile(message: Message):
    keyboard = app_button()
    await message.answer("Profil va reyting Mini App ichida ko‘rsatiladi." if keyboard else app_unavailable_text(), reply_markup=keyboard)

@router.message(Command("top"))
async def top(message: Message):
    keyboard = app_button()
    await message.answer("🏆 Reyting jadvali Mini App ichida mavjud." if keyboard else app_unavailable_text(), reply_markup=keyboard)

@router.message(Command("history"))
async def history(message: Message):
    await message.answer("Partiyalar tarixi MVP keyingi bosqichida ulanadi.")

@router.message(Command("puzzle"))
async def puzzle(message: Message):
    await message.answer("🧩 Kunlik masalalar keyingi bosqichda qo‘shiladi.")

@router.message(Command("settings"))
async def settings_cmd(message: Message):
    await message.answer("Til va vaqt sozlamalari Mini App ichida.")

@router.message(Command("help"))
async def help_cmd(message: Message):
    await message.answer("/play — o‘ynash\n/bot — bot bilan\n/friend — do‘st bilan\n/profile — profil\n/top — reyting\n/history — tarix\n/puzzle — masala\n/settings — sozlamalar")

async def main():
    if not settings.bot_token:
        raise RuntimeError("BOT_TOKEN .env faylida kiritilishi kerak")
    bot = Bot(settings.bot_token)
    dp = Dispatcher()
    dp.include_router(router)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
