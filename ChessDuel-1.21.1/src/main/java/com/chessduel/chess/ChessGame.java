package com.chessduel.chess;

import java.util.ArrayList;
import java.util.List;

/** A full chess game: board + history + automatic detection of mate, stalemate and draws. */
public final class ChessGame {
    public enum Status {
        ONGOING, WHITE_WINS, BLACK_WINS, STALEMATE, INSUFFICIENT_MATERIAL, THREEFOLD_REPETITION, FIFTY_MOVE_RULE;

        public boolean isOver() {
            return this != ONGOING;
        }

        public boolean isDraw() {
            return this != ONGOING && this != WHITE_WINS && this != BLACK_WINS;
        }
    }

    private final Board board = Board.startPosition();
    private final List<String> history = new ArrayList<>();
    private Status status = Status.ONGOING;
    private int lastFrom = -1;
    private int lastTo = -1;

    public ChessGame() {
        history.add(board.positionKey());
        updateStatus();
    }

    public Board board() {
        return board;
    }

    public Status status() {
        return status;
    }

    public int lastFrom() {
        return lastFrom;
    }

    public int lastTo() {
        return lastTo;
    }

    /** Plays a move given by squares; promotion is a piece type (2..5) or 0 (queen is used when needed). */
    public boolean play(int from, int to, int promotion) {
        if (status != Status.ONGOING) {
            return false;
        }
        int[] moves = new int[256];
        int n = board.legalMoves(moves);
        int wanted = (promotion >= Board.KNIGHT && promotion <= Board.QUEEN) ? promotion : Board.QUEEN;
        for (int i = 0; i < n; i++) {
            int m = moves[i];
            if (Board.from(m) != from || Board.to(m) != to) {
                continue;
            }
            int mp = Board.promotion(m);
            if (mp == 0 || mp == wanted) {
                applyMove(m);
                return true;
            }
        }
        return false;
    }

    /** Plays an already encoded move if it is legal. */
    public boolean playMove(int move) {
        if (status != Status.ONGOING) {
            return false;
        }
        int[] moves = new int[256];
        int n = board.legalMoves(moves);
        for (int i = 0; i < n; i++) {
            if (moves[i] == move) {
                applyMove(move);
                return true;
            }
        }
        return false;
    }

    /** First legal move of the side to move or 0 when there is none. */
    public int anyLegalMove() {
        int[] moves = new int[256];
        int n = board.legalMoves(moves);
        return n == 0 ? 0 : moves[0];
    }

    private void applyMove(int m) {
        board.makeMove(m);
        lastFrom = Board.from(m);
        lastTo = Board.to(m);
        history.add(board.positionKey());
        updateStatus();
    }

    private void updateStatus() {
        int[] moves = new int[256];
        int n = board.legalMoves(moves);
        if (n == 0) {
            if (board.isInCheck(board.whiteToMove)) {
                status = board.whiteToMove ? Status.BLACK_WINS : Status.WHITE_WINS;
            } else {
                status = Status.STALEMATE;
            }
            return;
        }
        if (board.isInsufficientMaterial()) {
            status = Status.INSUFFICIENT_MATERIAL;
            return;
        }
        String key = history.get(history.size() - 1);
        int count = 0;
        for (String k : history) {
            if (k.equals(key)) {
                count++;
            }
        }
        if (count >= 3) {
            status = Status.THREEFOLD_REPETITION;
            return;
        }
        if (board.halfmoveClock >= 100) {
            status = Status.FIFTY_MOVE_RULE;
            return;
        }
        status = Status.ONGOING;
    }
}
