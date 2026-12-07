import chess
import pytest
from app.engine import apply_move, board_from_fen, outcome, pgn_text


def test_legal_move_updates_fen_and_pgn():
    board = board_from_fen(chess.STARTING_FEN)
    apply_move(board, "e2e4")
    assert board.piece_at(chess.E4) == chess.Piece(chess.PAWN, chess.WHITE)
    assert board.turn == chess.BLACK
    assert "1. e4" in pgn_text(board)


def test_illegal_move_is_rejected():
    board = chess.Board()
    with pytest.raises(ValueError, match="Noqonuniy"):
        apply_move(board, "e2e5")


def test_checkmate_is_reported():
    board = board_from_fen("7k/6Q1/6K1/8/8/8/8/8 b - - 0 1")
    result = outcome(board)
    assert result is not None
    assert result.winner is True
