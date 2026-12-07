import chess
import pytest
from app.engine import apply_move, outcome

def test_legal_move():
    board = chess.Board()
    apply_move(board, "e2e4")
    assert board.peek() == chess.Move.from_uci("e2e4")

def test_reject_illegal_move():
    board = chess.Board()
    with pytest.raises(ValueError):
        apply_move(board, "e2e5")

def test_checkmate():
    board = chess.Board()
    for uci in ["f2f3","e7e5","g2g4","d8h4"]:
        apply_move(board, uci)
    result = outcome(board)
    assert result is not None and result.winner is False
