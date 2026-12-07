import chess, chess.pgn, chess.engine, io
from app.config import settings

LEVELS = {1:(0,1), 2:(1,3), 3:(3,5), 4:(5,8), 5:(8,12), 6:(12,16), 7:(16,20), 8:(20,24)}

def board_from_fen(fen: str) -> chess.Board:
    return chess.Board(fen)

def apply_move(board: chess.Board, uci: str) -> chess.Board:
    move = chess.Move.from_uci(uci)
    if move not in board.legal_moves:
        raise ValueError("Noqonuniy yurish")
    board.push(move)
    return board

def outcome(board: chess.Board):
    return board.outcome(claim_draw=True)

def pgn_text(board: chess.Board) -> str:
    game = chess.pgn.Game.from_board(board)
    out = io.StringIO()
    print(game, file=out, end="")
    return out.getvalue()

def engine_move(board: chess.Board, level: int) -> str:
    skill, depth = LEVELS[max(1, min(8, level))]
    with chess.engine.SimpleEngine.popen_uci(settings.stockfish_path) as engine:
        try:
            engine.configure({"Skill Level": skill})
        except chess.engine.EngineError:
            pass
        return engine.play(board, chess.engine.Limit(depth=depth)).move.uci()

def analyse(board: chess.Board, depth: int = 14):
    with chess.engine.SimpleEngine.popen_uci(settings.stockfish_path) as engine:
        info = engine.analyse(board, chess.engine.Limit(depth=depth))
        return {"score_cp": info["score"].white().score(mate_score=100000), "depth": info.get("depth", depth)}
