package com.chessduel.chess;

import java.util.Arrays;

/**
 * Mailbox chess board. Square index = rank * 8 + file (a1 = 0, h1 = 7, a8 = 56, h8 = 63).
 * White pieces are positive numbers, black pieces are negative numbers.
 * Moves are encoded as ints: from | to << 6 | promotionPieceType << 12.
 */
public final class Board {
    public static final int EMPTY = 0;
    public static final int PAWN = 1;
    public static final int KNIGHT = 2;
    public static final int BISHOP = 3;
    public static final int ROOK = 4;
    public static final int QUEEN = 5;
    public static final int KING = 6;

    public static final int CASTLE_WK = 1;
    public static final int CASTLE_WQ = 2;
    public static final int CASTLE_BK = 4;
    public static final int CASTLE_BQ = 8;

    public static final String START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";

    // directions: 0 north, 1 south, 2 east, 3 west, 4 north-east, 5 north-west, 6 south-east, 7 south-west
    private static final int[] DIR_RANK = {1, -1, 0, 0, 1, 1, -1, -1};
    private static final int[] DIR_FILE = {0, 0, 1, -1, 1, -1, 1, -1};
    private static final int[] KNIGHT_RANK = {1, 2, 2, 1, -1, -2, -2, -1};
    private static final int[] KNIGHT_FILE = {2, 1, -1, -2, -2, -1, 1, 2};

    static final int[][] KNIGHT_TARGETS = new int[64][];
    static final int[][] KING_TARGETS = new int[64][];
    static final int[][][] RAYS = new int[64][8][];
    private static final int[] CASTLE_MASK = new int[64];

    static {
        for (int s = 0; s < 64; s++) {
            int r = s >> 3;
            int f = s & 7;
            int[] tmp = new int[8];
            int n = 0;
            for (int i = 0; i < 8; i++) {
                int nr = r + KNIGHT_RANK[i];
                int nf = f + KNIGHT_FILE[i];
                if (nr >= 0 && nr < 8 && nf >= 0 && nf < 8) {
                    tmp[n++] = nr * 8 + nf;
                }
            }
            KNIGHT_TARGETS[s] = Arrays.copyOf(tmp, n);
            n = 0;
            for (int i = 0; i < 8; i++) {
                int nr = r + DIR_RANK[i];
                int nf = f + DIR_FILE[i];
                if (nr >= 0 && nr < 8 && nf >= 0 && nf < 8) {
                    tmp[n++] = nr * 8 + nf;
                }
            }
            KING_TARGETS[s] = Arrays.copyOf(tmp, n);
            for (int d = 0; d < 8; d++) {
                int[] ray = new int[7];
                int len = 0;
                int nr = r + DIR_RANK[d];
                int nf = f + DIR_FILE[d];
                while (nr >= 0 && nr < 8 && nf >= 0 && nf < 8) {
                    ray[len++] = nr * 8 + nf;
                    nr += DIR_RANK[d];
                    nf += DIR_FILE[d];
                }
                RAYS[s][d] = Arrays.copyOf(ray, len);
            }
        }
        Arrays.fill(CASTLE_MASK, 15);
        CASTLE_MASK[0] = 15 & ~CASTLE_WQ;
        CASTLE_MASK[4] = 15 & ~(CASTLE_WK | CASTLE_WQ);
        CASTLE_MASK[7] = 15 & ~CASTLE_WK;
        CASTLE_MASK[56] = 15 & ~CASTLE_BQ;
        CASTLE_MASK[60] = 15 & ~(CASTLE_BK | CASTLE_BQ);
        CASTLE_MASK[63] = 15 & ~CASTLE_BK;
    }

    public final int[] squares = new int[64];
    public boolean whiteToMove = true;
    public int castling;
    public int epSquare = -1;
    public int halfmoveClock;
    public int fullmoveNumber = 1;
    private final int[] kingSquare = {4, 60};

    private int ply;
    private int[] undoMove = new int[256];
    private int[] undoCaptured = new int[256];
    private int[] undoCastling = new int[256];
    private int[] undoEp = new int[256];
    private int[] undoHalf = new int[256];

    public Board() {
    }

    public static Board startPosition() {
        return fromFen(START_FEN);
    }

    // ------------------------------------------------------------------ move encoding

    public static int encode(int from, int to, int promotion) {
        return from | (to << 6) | (promotion << 12);
    }

    public static int from(int move) {
        return move & 63;
    }

    public static int to(int move) {
        return (move >> 6) & 63;
    }

    public static int promotion(int move) {
        return (move >> 12) & 7;
    }

    public static String squareName(int sq) {
        return "" + (char) ('a' + (sq & 7)) + (char) ('1' + (sq >> 3));
    }

    public static String moveToString(int move) {
        String s = squareName(from(move)) + squareName(to(move));
        int p = promotion(move);
        if (p != 0) {
            s += "?nbrq".charAt(p - 1 + 1 > 5 ? 5 : p - 1 + 1 - 0);
        }
        return s;
    }

    public int kingSquare(boolean white) {
        return kingSquare[white ? 0 : 1];
    }

    // ------------------------------------------------------------------ copy / FEN

    public Board copy() {
        Board b = new Board();
        System.arraycopy(squares, 0, b.squares, 0, 64);
        b.whiteToMove = whiteToMove;
        b.castling = castling;
        b.epSquare = epSquare;
        b.halfmoveClock = halfmoveClock;
        b.fullmoveNumber = fullmoveNumber;
        b.kingSquare[0] = kingSquare[0];
        b.kingSquare[1] = kingSquare[1];
        return b;
    }

    public static Board fromFen(String fen) {
        Board b = new Board();
        String[] parts = fen.trim().split("\\s+");
        String[] ranks = parts[0].split("/");
        for (int i = 0; i < 8; i++) {
            int rank = 7 - i;
            int file = 0;
            for (char c : ranks[i].toCharArray()) {
                if (c >= '1' && c <= '8') {
                    file += c - '0';
                } else {
                    int sign = Character.isUpperCase(c) ? 1 : -1;
                    int type;
                    switch (Character.toLowerCase(c)) {
                        case 'p': type = PAWN; break;
                        case 'n': type = KNIGHT; break;
                        case 'b': type = BISHOP; break;
                        case 'r': type = ROOK; break;
                        case 'q': type = QUEEN; break;
                        default: type = KING; break;
                    }
                    int sq = rank * 8 + file;
                    b.squares[sq] = sign * type;
                    if (type == KING) {
                        b.kingSquare[sign > 0 ? 0 : 1] = sq;
                    }
                    file++;
                }
            }
        }
        b.whiteToMove = parts.length < 2 || parts[1].equals("w");
        b.castling = 0;
        if (parts.length > 2) {
            for (char c : parts[2].toCharArray()) {
                if (c == 'K') b.castling |= CASTLE_WK;
                if (c == 'Q') b.castling |= CASTLE_WQ;
                if (c == 'k') b.castling |= CASTLE_BK;
                if (c == 'q') b.castling |= CASTLE_BQ;
            }
        }
        b.epSquare = -1;
        if (parts.length > 3 && parts[3].length() == 2) {
            b.epSquare = (parts[3].charAt(1) - '1') * 8 + (parts[3].charAt(0) - 'a');
        }
        b.halfmoveClock = parts.length > 4 ? Integer.parseInt(parts[4]) : 0;
        b.fullmoveNumber = parts.length > 5 ? Integer.parseInt(parts[5]) : 1;
        return b;
    }

    private void appendPlacement(StringBuilder sb) {
        for (int rank = 7; rank >= 0; rank--) {
            int empty = 0;
            for (int file = 0; file < 8; file++) {
                int p = squares[rank * 8 + file];
                if (p == 0) {
                    empty++;
                    continue;
                }
                if (empty > 0) {
                    sb.append(empty);
                    empty = 0;
                }
                char c = "pnbrqk".charAt(Math.abs(p) - 1);
                sb.append(p > 0 ? Character.toUpperCase(c) : c);
            }
            if (empty > 0) {
                sb.append(empty);
            }
            if (rank > 0) {
                sb.append('/');
            }
        }
    }

    private void appendCastling(StringBuilder sb) {
        if (castling == 0) {
            sb.append('-');
            return;
        }
        if ((castling & CASTLE_WK) != 0) sb.append('K');
        if ((castling & CASTLE_WQ) != 0) sb.append('Q');
        if ((castling & CASTLE_BK) != 0) sb.append('k');
        if ((castling & CASTLE_BQ) != 0) sb.append('q');
    }

    public String toFen() {
        StringBuilder sb = new StringBuilder();
        appendPlacement(sb);
        sb.append(whiteToMove ? " w " : " b ");
        appendCastling(sb);
        sb.append(' ');
        sb.append(epSquare >= 0 ? squareName(epSquare) : "-");
        sb.append(' ').append(halfmoveClock).append(' ').append(fullmoveNumber);
        return sb.toString();
    }

    /** Key used for threefold repetition detection (en passant only counts if a pawn could capture). */
    public String positionKey() {
        StringBuilder sb = new StringBuilder();
        appendPlacement(sb);
        sb.append(whiteToMove ? " w " : " b ");
        appendCastling(sb);
        sb.append(' ');
        sb.append(epCapturePossible() ? squareName(epSquare) : "-");
        return sb.toString();
    }

    private boolean epCapturePossible() {
        if (epSquare < 0) {
            return false;
        }
        int f = epSquare & 7;
        int own = whiteToMove ? PAWN : -PAWN;
        int base = whiteToMove ? epSquare - 8 : epSquare + 8;
        if (f > 0 && squares[base - 1] == own) return true;
        return f < 7 && squares[base + 1] == own;
    }

    // ------------------------------------------------------------------ attacks

    public boolean isAttacked(int sq, boolean byWhite) {
        int r = sq >> 3;
        int f = sq & 7;
        int sign = byWhite ? 1 : -1;
        int pr = byWhite ? r - 1 : r + 1;
        if (pr >= 0 && pr < 8) {
            if (f > 0 && squares[pr * 8 + f - 1] == sign * PAWN) return true;
            if (f < 7 && squares[pr * 8 + f + 1] == sign * PAWN) return true;
        }
        for (int t : KNIGHT_TARGETS[sq]) {
            if (squares[t] == sign * KNIGHT) return true;
        }
        for (int t : KING_TARGETS[sq]) {
            if (squares[t] == sign * KING) return true;
        }
        for (int d = 0; d < 8; d++) {
            for (int t : RAYS[sq][d]) {
                int p = squares[t];
                if (p == 0) continue;
                if (p * sign > 0) {
                    int type = Math.abs(p);
                    if (type == QUEEN || (d < 4 ? type == ROOK : type == BISHOP)) return true;
                }
                break;
            }
        }
        return false;
    }

    public boolean isInCheck(boolean white) {
        return isAttacked(kingSquare[white ? 0 : 1], !white);
    }

    // ------------------------------------------------------------------ move generation

    /** Generates pseudo-legal moves (may leave the king in check). Returns the number of moves. */
    public int generate(int[] out, boolean capturesOnly) {
        int n = 0;
        int sign = whiteToMove ? 1 : -1;
        for (int from = 0; from < 64; from++) {
            int p = squares[from];
            if (p * sign <= 0) continue;
            int type = Math.abs(p);
            switch (type) {
                case PAWN:
                    n = generatePawn(out, n, from, sign, capturesOnly);
                    break;
                case KNIGHT:
                    for (int t : KNIGHT_TARGETS[from]) {
                        int q = squares[t];
                        if (q == 0) {
                            if (!capturesOnly) out[n++] = encode(from, t, 0);
                        } else if (q * sign < 0) {
                            out[n++] = encode(from, t, 0);
                        }
                    }
                    break;
                case KING:
                    for (int t : KING_TARGETS[from]) {
                        int q = squares[t];
                        if (q == 0) {
                            if (!capturesOnly) out[n++] = encode(from, t, 0);
                        } else if (q * sign < 0) {
                            out[n++] = encode(from, t, 0);
                        }
                    }
                    if (!capturesOnly) {
                        n = generateCastling(out, n, from, sign);
                    }
                    break;
                default: {
                    int dStart = type == BISHOP ? 4 : 0;
                    int dEnd = type == ROOK ? 4 : 8;
                    for (int d = dStart; d < dEnd; d++) {
                        for (int t : RAYS[from][d]) {
                            int q = squares[t];
                            if (q == 0) {
                                if (!capturesOnly) out[n++] = encode(from, t, 0);
                                continue;
                            }
                            if (q * sign < 0) out[n++] = encode(from, t, 0);
                            break;
                        }
                    }
                    break;
                }
            }
        }
        return n;
    }

    private int generatePawn(int[] out, int n, int from, int sign, boolean capturesOnly) {
        int r = from >> 3;
        int f = from & 7;
        int promoRank = sign > 0 ? 7 : 0;
        int startRank = sign > 0 ? 1 : 6;
        int nr = r + sign;
        int to = nr * 8 + f;
        if (squares[to] == 0) {
            if (nr == promoRank) {
                if (capturesOnly) {
                    out[n++] = encode(from, to, QUEEN);
                } else {
                    out[n++] = encode(from, to, QUEEN);
                    out[n++] = encode(from, to, ROOK);
                    out[n++] = encode(from, to, BISHOP);
                    out[n++] = encode(from, to, KNIGHT);
                }
            } else if (!capturesOnly) {
                out[n++] = encode(from, to, 0);
                if (r == startRank && squares[to + 8 * sign] == 0) {
                    out[n++] = encode(from, to + 8 * sign, 0);
                }
            }
        }
        for (int df = -1; df <= 1; df += 2) {
            int nf = f + df;
            if (nf < 0 || nf > 7) continue;
            int t = nr * 8 + nf;
            int q = squares[t];
            if (q * sign < 0) {
                if (nr == promoRank) {
                    out[n++] = encode(from, t, QUEEN);
                    out[n++] = encode(from, t, ROOK);
                    out[n++] = encode(from, t, BISHOP);
                    out[n++] = encode(from, t, KNIGHT);
                } else {
                    out[n++] = encode(from, t, 0);
                }
            } else if (q == 0 && t == epSquare) {
                out[n++] = encode(from, t, 0);
            }
        }
        return n;
    }

    private int generateCastling(int[] out, int n, int from, int sign) {
        if (sign > 0 && from == 4) {
            if ((castling & CASTLE_WK) != 0 && squares[5] == 0 && squares[6] == 0 && squares[7] == ROOK
                    && !isAttacked(4, false) && !isAttacked(5, false) && !isAttacked(6, false)) {
                out[n++] = encode(4, 6, 0);
            }
            if ((castling & CASTLE_WQ) != 0 && squares[1] == 0 && squares[2] == 0 && squares[3] == 0 && squares[0] == ROOK
                    && !isAttacked(4, false) && !isAttacked(3, false) && !isAttacked(2, false)) {
                out[n++] = encode(4, 2, 0);
            }
        } else if (sign < 0 && from == 60) {
            if ((castling & CASTLE_BK) != 0 && squares[61] == 0 && squares[62] == 0 && squares[63] == -ROOK
                    && !isAttacked(60, true) && !isAttacked(61, true) && !isAttacked(62, true)) {
                out[n++] = encode(60, 62, 0);
            }
            if ((castling & CASTLE_BQ) != 0 && squares[57] == 0 && squares[58] == 0 && squares[59] == 0 && squares[56] == -ROOK
                    && !isAttacked(60, true) && !isAttacked(59, true) && !isAttacked(58, true)) {
                out[n++] = encode(60, 58, 0);
            }
        }
        return n;
    }

    /** Fully legal moves of the side to move. Returns the number of moves written to {@code out}. */
    public int legalMoves(int[] out) {
        int[] pseudo = new int[256];
        int n = generate(pseudo, false);
        int count = 0;
        boolean mover = whiteToMove;
        for (int i = 0; i < n; i++) {
            makeMove(pseudo[i]);
            if (!isAttacked(kingSquare[mover ? 0 : 1], !mover)) {
                out[count++] = pseudo[i];
            }
            unmakeMove();
        }
        return count;
    }

    // ------------------------------------------------------------------ make / unmake

    private void growUndo() {
        int size = undoMove.length * 2;
        undoMove = Arrays.copyOf(undoMove, size);
        undoCaptured = Arrays.copyOf(undoCaptured, size);
        undoCastling = Arrays.copyOf(undoCastling, size);
        undoEp = Arrays.copyOf(undoEp, size);
        undoHalf = Arrays.copyOf(undoHalf, size);
    }

    public void makeMove(int m) {
        if (ply == undoMove.length) {
            growUndo();
        }
        int from = from(m);
        int to = to(m);
        int promo = promotion(m);
        int piece = squares[from];
        int sign = whiteToMove ? 1 : -1;
        int type = piece * sign;
        int captured = squares[to];
        undoMove[ply] = m;
        undoCastling[ply] = castling;
        undoEp[ply] = epSquare;
        undoHalf[ply] = halfmoveClock;
        boolean pawnMove = type == PAWN;
        boolean capture = captured != 0;
        squares[from] = 0;
        squares[to] = piece;
        if (pawnMove && to == epSquare && (from & 7) != (to & 7) && captured == 0) {
            int capSq = to - 8 * sign;
            captured = squares[capSq];
            squares[capSq] = 0;
            capture = true;
        }
        undoCaptured[ply] = captured;
        if (promo != 0) {
            squares[to] = sign * promo;
        }
        if (type == KING) {
            kingSquare[whiteToMove ? 0 : 1] = to;
            if (to - from == 2) {
                squares[from + 1] = squares[from + 3];
                squares[from + 3] = 0;
            } else if (from - to == 2) {
                squares[from - 1] = squares[from - 4];
                squares[from - 4] = 0;
            }
        }
        castling &= CASTLE_MASK[from] & CASTLE_MASK[to];
        epSquare = (pawnMove && Math.abs(to - from) == 16) ? (from + to) / 2 : -1;
        halfmoveClock = (pawnMove || capture) ? 0 : halfmoveClock + 1;
        if (!whiteToMove) {
            fullmoveNumber++;
        }
        whiteToMove = !whiteToMove;
        ply++;
    }

    public void unmakeMove() {
        ply--;
        int m = undoMove[ply];
        whiteToMove = !whiteToMove;
        int sign = whiteToMove ? 1 : -1;
        int from = from(m);
        int to = to(m);
        int promo = promotion(m);
        int piece = squares[to];
        if (promo != 0) {
            piece = sign * PAWN;
        }
        int type = piece * sign;
        int captured = undoCaptured[ply];
        squares[from] = piece;
        squares[to] = 0;
        if (type == PAWN && to == undoEp[ply] && (from & 7) != (to & 7)) {
            squares[to - 8 * sign] = captured;
        } else {
            squares[to] = captured;
        }
        if (type == KING) {
            kingSquare[whiteToMove ? 0 : 1] = from;
            if (to - from == 2) {
                squares[from + 3] = squares[from + 1];
                squares[from + 1] = 0;
            } else if (from - to == 2) {
                squares[from - 4] = squares[from - 1];
                squares[from - 1] = 0;
            }
        }
        castling = undoCastling[ply];
        epSquare = undoEp[ply];
        halfmoveClock = undoHalf[ply];
        if (!whiteToMove) {
            fullmoveNumber--;
        }
    }

    // ------------------------------------------------------------------ misc rules

    public boolean isInsufficientMaterial() {
        int knights = 0;
        int lightBishops = 0;
        int darkBishops = 0;
        for (int s = 0; s < 64; s++) {
            int p = Math.abs(squares[s]);
            if (p == PAWN || p == ROOK || p == QUEEN) {
                return false;
            }
            if (p == KNIGHT) {
                knights++;
            } else if (p == BISHOP) {
                if ((((s >> 3) + (s & 7)) & 1) == 0) {
                    darkBishops++;
                } else {
                    lightBishops++;
                }
            }
        }
        int minors = knights + lightBishops + darkBishops;
        if (minors <= 1) {
            return true;
        }
        return knights == 0 && (lightBishops == 0 || darkBishops == 0);
    }
}
