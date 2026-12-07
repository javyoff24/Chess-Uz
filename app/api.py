import asyncio
import logging
import os
import secrets
import uuid
from datetime import datetime, timezone, timedelta
from urllib.parse import quote

import chess
from aiogram import Bot, Dispatcher
from aiogram.types import Update, BotCommand
from fastapi import Depends, FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import desc, select, or_, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot import router as telegram_router
from app.config import settings
from app.db import Session, init_db
from app.engine import apply_move, board_from_fen, engine_move, outcome, pgn_text, analyse
from app.models import Game, User
from app.schemas import AuthIn, MoveIn, NewGameIn
from app.security import validate_init_data

logger = logging.getLogger(__name__)
app = FastAPI(title="Chess Uz API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=False,
                   allow_methods=["*"], allow_headers=["*"])
rooms: dict[str, set[WebSocket]] = {}
telegram_bot: Bot | None = None
telegram_dispatcher: Dispatcher | None = None
bot_username = ""

async def db_session():
    async with Session() as session:
        yield session

async def current_user(init_data: str, db: AsyncSession) -> User:
    tg = validate_init_data(init_data)
    user = (await db.execute(select(User).where(User.tg_id == tg["id"]))).scalar_one_or_none()
    if user is None:
        user = User(tg_id=tg["id"], username=tg.get("username") or tg.get("first_name", ""))
        db.add(user)
        await db.commit()
        await db.refresh(user)
    else:
        name = tg.get("username") or tg.get("first_name") or user.username
        if name and name != user.username:
            user.username = name[:64]
            await db.commit()
    return user

def game_payload(game: Game, user: User):
    color = "white" if user.id == game.white_id else "black"
    white_ms, black_ms = game.white_ms, game.black_ms
    if game.status == "active":
        started = game.turn_started.replace(tzinfo=timezone.utc) if game.turn_started.tzinfo is None else game.turn_started
        elapsed = max(0, int((datetime.now(timezone.utc) - started).total_seconds() * 1000))
        board = board_from_fen(game.fen)
        if board.turn == chess.WHITE:
            white_ms = max(0, white_ms - elapsed)
        else:
            black_ms = max(0, black_ms - elapsed)
    return {"id": game.id, "game_id": game.id, "fen": game.fen, "pgn": game.pgn,
            "status": game.status, "result": game.result, "color": color, "mode": game.mode,
            "white_ms": white_ms, "black_ms": black_ms,
            "invite_url": f"https://t.me/{bot_username}?startapp=join_{game.id}" if game.mode == "friend" and game.status == "waiting" and bot_username else None}

async def broadcast(game_id: str, payload: dict):
    dead = []
    for ws in list(rooms.get(game_id, set())):
        try:
            await ws.send_json(payload)
        except Exception:
            dead.append(ws)
    for ws in dead:
        rooms.get(game_id, set()).discard(ws)

async def finish_game(db: AsyncSession, game: Game, result: str):
    game.status, game.result = "finished", result
    game.draw_offer_by = None
    if not game.result_recorded:
        white = await db.get(User, game.white_id)
        black = await db.get(User, game.black_id) if game.black_id else None
        if result == "1/2-1/2":
            if white: white.draws += 1
            if black: black.draws += 1
        else:
            winner_id = game.white_id if result == "1-0" else game.black_id
            loser_id = game.black_id if result == "1-0" else game.white_id
            winner = await db.get(User, winner_id) if winner_id else None
            loser = await db.get(User, loser_id) if loser_id else None
            if winner:
                winner.wins += 1
                if game.mode != "bot" and loser:
                    winner.rating = max(100, winner.rating + 16)
            if loser:
                loser.losses += 1
                if game.mode != "bot":
                    loser.rating = max(100, loser.rating - 16)
        game.result_recorded = True
    await db.commit()

@app.on_event("startup")
async def startup():
    global telegram_bot, telegram_dispatcher, bot_username
    await init_db()
    if settings.bot_token:
        telegram_bot = Bot(settings.bot_token)
        telegram_dispatcher = Dispatcher()
        telegram_dispatcher.include_router(telegram_router)
        try:
            me = await telegram_bot.get_me()
            bot_username = me.username or ""
            await telegram_bot.set_my_commands([
                BotCommand(command="start", description="Shaxmatni boshlash"),
                __import__("aiogram").types.BotCommand(command="play", description="O‘yin menyusi"),
                __import__("aiogram").types.BotCommand(command="profile", description="Profilim"),
                __import__("aiogram").types.BotCommand(command="top", description="Reyting jadvali"),
                __import__("aiogram").types.BotCommand(command="history", description="Partiyalar tarixi"),
                __import__("aiogram").types.BotCommand(command="help", description="Yordam"),
            ])
            public_url = os.getenv("RENDER_EXTERNAL_URL", "").rstrip("/")
            if public_url and settings.telegram_webhook_secret:
                await telegram_bot.set_webhook(
                    f"{public_url}/telegram/webhook",
                    secret_token=settings.telegram_webhook_secret,
                    allowed_updates=telegram_dispatcher.resolve_used_update_types(),
                    drop_pending_updates=False,
                )
                logger.info("Telegram webhook set")
        except Exception:
            logger.exception("Telegram bot startup configuration failed")

@app.on_event("shutdown")
async def shutdown():
    if telegram_bot:
        await telegram_bot.session.close()

@app.get("/health")
async def health():
    return {"ok": True, "telegram_bot_configured": bool(settings.bot_token),
            "telegram_webhook": telegram_bot is not None, "stockfish": os.path.exists(settings.stockfish_path)}

@app.post("/telegram/webhook")
async def telegram_webhook(request: Request):
    if not telegram_bot or not telegram_dispatcher:
        raise HTTPException(503, "Telegram bot sozlanmagan")
    expected = settings.telegram_webhook_secret
    received = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
    if not expected or not secrets.compare_digest(received, expected):
        raise HTTPException(403, "Webhook secret noto‘g‘ri")
    update = Update.model_validate(await request.json(), context={"bot": telegram_bot})
    await telegram_dispatcher.feed_update(telegram_bot, update)
    return {"ok": True}

@app.post("/auth")
async def auth(body: AuthIn, db: AsyncSession = Depends(db_session)):
    user = await current_user(body.init_data, db)
    return {"id": user.id, "username": user.username, "rating": user.rating,
            "wins": user.wins, "draws": user.draws, "losses": user.losses}

@app.get("/profile")
async def profile(init_data: str, db: AsyncSession = Depends(db_session)):
    user = await current_user(init_data, db)
    return {"id": user.id, "username": user.username, "rating": user.rating,
            "wins": user.wins, "draws": user.draws, "losses": user.losses,
            "games": user.wins + user.draws + user.losses}

@app.post("/games")
async def create_game(body: NewGameIn, init_data: str, db: AsyncSession = Depends(db_session)):
    user = await current_user(init_data, db)
    if body.mode == "random":
        cutoff = datetime.now(timezone.utc).replace(tzinfo=None)
        waiting = (await db.execute(select(Game).where(
            Game.mode == "random", Game.status == "waiting", Game.black_id.is_(None),
            Game.white_id != user.id, Game.created_at >= cutoff.replace(microsecond=0) - timedelta(minutes=15)
        ).order_by(Game.created_at).limit(1))).scalar_one_or_none()
        if waiting:
            now = datetime.now(timezone.utc)
            claimed = await db.execute(update(Game).where(
                Game.id == waiting.id, Game.status == "waiting", Game.black_id.is_(None)
            ).values(black_id=user.id, status="active", turn_started=now))
            await db.commit()
            if claimed.rowcount == 1:
                await db.refresh(waiting)
                await broadcast(waiting.id, {"event": "joined", "game": {"id": waiting.id, "status": "active"}})
                return game_payload(waiting, user)
    gid = str(uuid.uuid4())
    is_waiting = body.mode in ("friend", "random")
    game = Game(id=gid, white_id=user.id, mode=body.mode, level=body.level,
                fen=chess.Board().fen(), status="waiting" if is_waiting else "active",
                white_ms=body.minutes * 60000, black_ms=body.minutes * 60000,
                increment_ms=body.increment * 1000)
    db.add(game)
    await db.commit()
    await db.refresh(game)
    payload = game_payload(game, user)
    if body.mode == "friend" and not payload["invite_url"]:
        payload["invite_url"] = None
    return payload

@app.post("/games/{game_id}/cancel")
async def cancel_waiting_game(game_id: str, init_data: str, db: AsyncSession = Depends(db_session)):
    user = await current_user(init_data, db)
    game = await db.get(Game, game_id)
    if not game or game.white_id != user.id:
        raise HTTPException(404, "Partiya topilmadi")
    if game.status != "waiting":
        raise HTTPException(409, "Faqat raqib kutilayotgan partiyani bekor qilish mumkin")
    game.status = "cancelled"
    await db.commit()
    await broadcast(game_id, {"event": "cancelled", "game_id": game_id})
    return {"status": "cancelled"}

@app.post("/games/{game_id}/join")
async def join_game(game_id: str, init_data: str, db: AsyncSession = Depends(db_session)):
    user = await current_user(init_data, db)
    game = await db.get(Game, game_id)
    if not game:
        raise HTTPException(404, "Taklif topilmadi")
    if user.id == game.white_id:
        return game_payload(game, user)
    if game.status != "waiting" or game.black_id is not None:
        raise HTTPException(409, "Bu partiyaga boshqa o‘yinchi qo‘shilgan yoki partiya tugagan")
    now = datetime.now(timezone.utc)
    claimed = await db.execute(update(Game).where(
        Game.id == game_id, Game.status == "waiting", Game.black_id.is_(None),
        Game.white_id != user.id
    ).values(black_id=user.id, status="active", turn_started=now))
    await db.commit()
    if claimed.rowcount != 1:
        raise HTTPException(409, "Bu partiyaga boshqa o‘yinchi qo‘shilib bo‘ldi")
    await db.refresh(game)
    await broadcast(game_id, {"event": "joined", "game": {"id": game.id, "status": game.status}})
    return game_payload(game, user)

@app.get("/games/{game_id}")
async def get_game(game_id: str, init_data: str, db: AsyncSession = Depends(db_session)):
    user = await current_user(init_data, db)
    game = await db.get(Game, game_id)
    if not game:
        raise HTTPException(404, "Partiya topilmadi")
    if user.id not in (game.white_id, game.black_id):
        raise HTTPException(403, "Siz bu partiyada emassiz")
    return game_payload(game, user)

@app.post("/games/{game_id}/move")
async def make_move(game_id: str, body: MoveIn, init_data: str, db: AsyncSession = Depends(db_session)):
    user = await current_user(init_data, db)
    game = await db.get(Game, game_id)
    if not game or game.status != "active":
        raise HTTPException(409, "Partiya hali boshlanmagan yoki tugagan")
    if user.id not in (game.white_id, game.black_id):
        raise HTTPException(403, "Siz bu partiyada emassiz")
    board = board_from_fen(game.fen)
    is_white = user.id == game.white_id
    if board.turn != is_white:
        raise HTTPException(409, "Hozir sizning navbatingiz emas")
    now = datetime.now(timezone.utc)
    started = game.turn_started.replace(tzinfo=timezone.utc) if game.turn_started.tzinfo is None else game.turn_started
    elapsed = max(0, int((now - started).total_seconds() * 1000))
    remaining = game.white_ms if is_white else game.black_ms
    remaining -= elapsed
    if remaining <= 0:
        await finish_game(db, game, "0-1" if is_white else "1-0")
        return {"status": "finished", "result": game.result, "reason": "Vaqt tugadi"}
    try:
        apply_move(board, body.uci)
    except (ValueError, chess.InvalidMoveError, chess.IllegalMoveError) as exc:
        raise HTTPException(400, str(exc))
    if is_white:
        game.white_ms = remaining + game.increment_ms
    else:
        game.black_ms = remaining + game.increment_ms
    game.fen, game.pgn, game.turn_started = board.fen(), pgn_text(board), now
    game.draw_offer_by = None
    result = outcome(board)
    if result:
        await finish_game(db, game, result.result())
    else:
        await db.commit()
    payload = {"event": "move", "game": game_payload(game, user),
               "last_move": body.uci}
    await broadcast(game_id, payload)
    if game.mode == "bot" and game.status == "active" and board.turn == chess.BLACK:
        try:
            engine_started = datetime.now(timezone.utc)
            uci = await asyncio.to_thread(engine_move, board, game.level)
            engine_elapsed = max(0, int((datetime.now(timezone.utc) - engine_started).total_seconds() * 1000))
            game.black_ms -= engine_elapsed
            if game.black_ms <= 0:
                await finish_game(db, game, "1-0")
                payload = {"event": "finished", "game": game_payload(game, user), "reason": "Bot vaqti tugadi"}
                await broadcast(game_id, payload)
                return {**game_payload(game, user), "reason": "Bot vaqti tugadi"}
            apply_move(board, uci)
            game.black_ms += game.increment_ms
            game.fen, game.pgn = board.fen(), pgn_text(board)
            game.turn_started = datetime.now(timezone.utc)
            result = outcome(board)
            if result:
                await finish_game(db, game, result.result())
            else:
                await db.commit()
            payload = {"event": "move", "game": game_payload(game, user), "last_move": uci}
            await broadcast(game_id, payload)
        except Exception:
            logger.exception("Stockfish move failed")
            raise HTTPException(503, "Shaxmat dvigateli hozir javob bermadi. Qayta urinib ko‘ring.")
    return {**game_payload(game, user), "last_move": payload.get("last_move")}

@app.post("/games/{game_id}/resign")
async def resign(game_id: str, init_data: str, db: AsyncSession = Depends(db_session)):
    user = await current_user(init_data, db)
    game = await db.get(Game, game_id)
    if not game or user.id not in (game.white_id, game.black_id):
        raise HTTPException(404, "Partiya topilmadi")
    if game.status != "active":
        raise HTTPException(409, "Faol partiya yo‘q")
    await finish_game(db, game, "0-1" if user.id == game.white_id else "1-0")
    payload = {"event": "finished", **game_payload(game, user), "reason": "Taslim bo‘lish"}
    await broadcast(game_id, payload)
    return payload

@app.post("/games/{game_id}/draw")
async def draw(game_id: str, init_data: str, db: AsyncSession = Depends(db_session)):
    user = await current_user(init_data, db)
    game = await db.get(Game, game_id)
    if not game or game.status != "active" or user.id not in (game.white_id, game.black_id):
        raise HTTPException(404, "Faol partiya topilmadi")
    if game.mode == "bot":
        raise HTTPException(400, "Bot bilan durang taklifi qo‘llanmaydi")
    if game.draw_offer_by and game.draw_offer_by != user.id:
        await finish_game(db, game, "1/2-1/2")
        payload = {"event": "finished", **game_payload(game, user), "reason": "Durang"}
    else:
        game.draw_offer_by = user.id
        await db.commit()
        payload = {"event": "draw_offer", "by": user.id}
    await broadcast(game_id, payload)
    return payload

@app.get("/leaderboard")
async def leaderboard(db: AsyncSession = Depends(db_session)):
    rows = (await db.execute(select(User).order_by(desc(User.rating), desc(User.wins)).limit(50))).scalars().all()
    return [{"username": u.username or "O‘yinchi", "rating": u.rating, "wins": u.wins,
             "draws": u.draws, "losses": u.losses} for u in rows]

@app.get("/history")
async def history(init_data: str, db: AsyncSession = Depends(db_session)):
    user = await current_user(init_data, db)
    rows = (await db.execute(select(Game).where(
        or_(Game.white_id == user.id, Game.black_id == user.id),
        Game.status == "finished").order_by(desc(Game.created_at)).limit(30))).scalars().all()
    return [{"id": g.id, "mode": g.mode, "result": g.result, "pgn": g.pgn,
             "created_at": g.created_at.isoformat(), "color": "white" if g.white_id == user.id else "black"}
            for g in rows]

@app.post("/games/{game_id}/analysis")
async def game_analysis(game_id: str, init_data: str, db: AsyncSession = Depends(db_session)):
    user = await current_user(init_data, db)
    game = await db.get(Game, game_id)
    if not game or user.id not in (game.white_id, game.black_id):
        raise HTTPException(404, "Partiya topilmadi")
    try:
        data = await asyncio.to_thread(analyse, board_from_fen(game.fen), 12)
        return {"pgn": game.pgn, **data}
    except Exception:
        logger.exception("Stockfish analysis unavailable")
        raise HTTPException(503, "Tahlil dvigateli hozircha mavjud emas")

@app.get("/puzzle")
async def daily_puzzle():
    puzzles = [
        {"id": "mate-one-a", "fen": "7k/8/5KQ1/8/8/8/8/8 w - - 0 1",
         "solution_uci": "g6g7", "solution": "Qg7#", "hint": "Vazirni shohga yaqinlashtiring."},
        {"id": "mate-one-b", "fen": "k7/8/1QK5/8/8/8/8/8 w - - 0 1",
         "solution_uci": "b6b7", "solution": "Qb7#", "hint": "Vazir bilan bir yurishda mot qiling."},
    ]
    day = datetime.now(timezone.utc).date().toordinal()
    puzzle = puzzles[day % len(puzzles)]
    return {**puzzle, "date": datetime.now(timezone.utc).date().isoformat(), "title": "Bir yurishda mot"}
    
@app.websocket("/ws/{game_id}")
async def websocket_game(ws: WebSocket, game_id: str):
    try:
        init_data = ws.query_params.get("init_data", "")
        async with Session() as db:
            user = await current_user(init_data, db)
            game = await db.get(Game, game_id)
            if not game or user.id not in (game.white_id, game.black_id):
                await ws.close(code=1008)
                return
    except Exception:
        await ws.close(code=1008)
        return
    await ws.accept()
    rooms.setdefault(game_id, set()).add(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        rooms.get(game_id, set()).discard(ws)
    finally:
        if not rooms.get(game_id):
            rooms.pop(game_id, None)
