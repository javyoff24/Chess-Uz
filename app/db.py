from pathlib import Path
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import inspect, text
from app.config import settings

database_url = settings.database_url
if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql+asyncpg://", 1)
elif database_url.startswith("postgresql://"):
    database_url = database_url.replace("postgresql://", "postgresql+asyncpg://", 1)

if database_url.startswith("sqlite+aiosqlite:///"):
    sqlite_path = database_url.removeprefix("sqlite+aiosqlite:///")
    if sqlite_path != ":memory:" and not sqlite_path.startswith("/"):
        Path(sqlite_path).parent.mkdir(parents=True, exist_ok=True)

engine = create_async_engine(database_url, echo=False)
Session = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

class Base(DeclarativeBase):
    pass

async def init_db():
    from app import models
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        def columns(sync_conn, table):
            return [col["name"] for col in inspect(sync_conn).get_columns(table)]
        game_columns = await conn.run_sync(lambda c: columns(c, "games"))
        migrations = {
            "level": "ALTER TABLE games ADD COLUMN level INTEGER NOT NULL DEFAULT 4",
            "result_recorded": "ALTER TABLE games ADD COLUMN result_recorded BOOLEAN NOT NULL DEFAULT 0",
            "draw_offer_by": "ALTER TABLE games ADD COLUMN draw_offer_by INTEGER",
        }
        for name, sql in migrations.items():
            if name not in game_columns:
                await conn.execute(text(sql))
