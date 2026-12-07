from pydantic import BaseModel, Field

class AuthIn(BaseModel):
    init_data: str

class NewGameIn(BaseModel):
    mode: str = Field(pattern="^(bot|friend|random)$")
    minutes: int = Field(default=5, ge=1, le=180)
    increment: int = Field(default=0, ge=0, le=60)
    level: int = Field(default=4, ge=1, le=8)

class MoveIn(BaseModel):
    uci: str = Field(min_length=4, max_length=5)
