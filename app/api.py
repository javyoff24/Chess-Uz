import uuid, chess
from datetime import datetime, timezone
from fastapi import FastAPI, Depends, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession
from app.db import Session, init_db
from app.models import User, Game
from app.schemas import AuthIn, NewGameIn, MoveIn
from app.security import validate_init_data
from app.engine import board_from_fen, apply_move, outcome, engine_move, pgn_text

app = FastAPI(title="Telegram Chess API")
rooms: dict[str, set[WebSocket]] = {}

async def db_session():
    async with Session() as s:
        yield s

@app.on_event("startup")
async def startup():
    await init_db()

async def current_user(init_data: str, db: AsyncSession):
    tg = validate_init_data(init_data)
    result = await db.execute(select(User).where(User.tg_id == tg["id"]))
    user = result.scalar_one_or_none()
    if user is None:
        user = User(tg_id=tg["id"], username=tg.get("username", ""))
        db.add(user)
        await db.commit()
        await db.refresh(user)
    return user

@app.get("/health")
async def health():
    return {"ok": True}

@app.post("/auth")
async def auth(body: AuthIn, db: AsyncSession = Depends(db_session)):
    user = await current_user(body.init_data, db)
    return {"id": user.id, "username": user.username, "rating": user.rating}

@app.post("/games")
async def create_game(body: NewGameIn, init_data: str, db: AsyncSession = Depends(db_session)):
    user = await current_user(init_data, db)
    gid = str(uuid.uuid4())
    game = Game(id=gid, white_id=user.id, mode=body.mode, fen=chess.Board().fen(),
                white_ms=body.minutes*60000, black_ms=body.minutes*60000,
                increment_ms=body.increment*1000)
    db.add(game)
    await db.commit()
    return {"game_id": gid, "fen": game.fen, "color": "white",
            "invite_url": f"https://t.me/your_bot?start=join_{gid}" if body.mode == "friend" else None}

@app.get("/games/{game_id}")
async def get_game(game_id: str, init_data: str, db: AsyncSession = Depends(db_session)):
    await current_user(init_data, db)
    game = await db.get(Game, game_id)
    if not game: raise HTTPException(404, "Partiya topilmadi")
    return {"id":game.id,"fen":game.fen,"status":game.status,"result":game.result,
            "white_ms":game.white_ms,"black_ms":game.black_ms,"pgn":game.pgn}

@app.post("/games/{game_id}/move")
async def make_move(game_id: str, body: MoveIn, init_data: str, db: AsyncSession = Depends(db_session)):
    user = await current_user(init_data, db)
    game = await db.get(Game, game_id)
    if not game or game.status != "active": raise HTTPException(404, "Faol partiya topilmadi")
    if user.id not in (game.white_id, game.black_id): raise HTTPException(403, "Siz bu partiyada emassiz")
    board = board_from_fen(game.fen)
    is_white = user.id == game.white_id
    if board.turn != is_white: raise HTTPException(409, "Hozir sizning navbatingiz emas")
    now = datetime.now(timezone.utc)
    started = game.turn_started.replace(tzinfo=timezone.utc) if game.turn_started.tzinfo is None else game.turn_started
    elapsed = max(0, int((now-started).total_seconds()*1000))
    if is_white: game.white_ms -= elapsed
    else: game.black_ms -= elapsed
    if (game.white_ms if is_white else game.black_ms) <= 0:
        game.status, game.result = "finished", "0-1" if is_white else "1-0"
        await db.commit()
        return {"status":game.status,"result":game.result,"reason":"timeout"}
    try: apply_move(board, body.uci)
    except Exception as e: raise HTTPException(400, str(e))
    if is_white: game.white_ms += game.increment_ms
    else: game.black_ms += game.increment_ms
    game.fen, game.pgn, game.turn_started = board.fen(), pgn_text(board), now
    result = outcome(board)
    if result:
        game.status, game.result = "finished", result.result()
    await db.commit()
    payload = {"fen":game.fen,"pgn":game.pgn,"status":game.status,"result":game.result,
               "white_ms":game.white_ms,"black_ms":game.black_ms,"last_move":body.uci}
    for ws in list(rooms.get(game_id, set())):
        try: await ws.send_json(payload)
        except Exception: rooms[game_id].discard(ws)
    if game.mode == "bot" and game.status == "active" and board.turn == chess.BLACK:
        import asyncio
        uci = await asyncio.to_thread(engine_move, board, 4)
        apply_move(board, uci)
        game.fen, game.pgn, game.turn_started = board.fen(), pgn_text(board), datetime.now(timezone.utc)
        result = outcome(board)
        if result: game.status, game.result = "finished", result.result()
        await db.commit()
        payload.update({"fen":game.fen,"pgn":game.pgn,"status":game.status,"result":game.result,"last_move":uci})
        for ws in list(rooms.get(game_id, set())):
            try: await ws.send_json(payload)
            except Exception: rooms[game_id].discard(ws)
    return payload

@app.post("/games/{game_id}/resign")
async def resign(game_id: str, init_data: str, db: AsyncSession = Depends(db_session)):
    user = await current_user(init_data, db)
    game = await db.get(Game, game_id)
    if not game or user.id not in (game.white_id, game.black_id): raise HTTPException(404, "Partiya topilmadi")
    game.status, game.result = "finished", "0-1" if user.id == game.white_id else "1-0"
    await db.commit()
    return {"status":game.status,"result":game.result}

@app.get("/leaderboard")
async def leaderboard(db: AsyncSession = Depends(db_session)):
    rows = (await db.execute(select(User).order_by(desc(User.rating)).limit(50))).scalars().all()
    return [{"username":u.username,"rating":u.rating,"wins":u.wins} for u in rows]

@app.websocket("/ws/{game_id}")
async def websocket_game(ws: WebSocket, game_id: str):
    await ws.accept()
    rooms.setdefault(game_id, set()).add(ws)
    try:
        while True: await ws.receive_text()
    except WebSocketDisconnect:
        rooms.get(game_id, set()).discard(ws)
