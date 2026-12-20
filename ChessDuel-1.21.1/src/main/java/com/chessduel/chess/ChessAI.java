package com.chessduel.chess;

import java.util.Random;

/**
 * Minimax (negamax) with alpha-beta pruning and piece-square tables.
 * Level 1: depth 1 with random blunders. Level 2: depth 2. Level 3: depth 3 + quiescence + king safety.
 * Level 4: iterative deepening up to depth 5 (time limited), check extensions, quiescence, passed pawns,
 * king tropism, mop-up evaluation in endgames and contempt for draws (aggressive play).
 */
public final class ChessAI {
    private static final int INF = 1_000_000;
    private static final int MATE = 100_000;
    private static final int MAX_PLY = 64;

    private static final int[] VALUE = {0, 100, 320, 330, 500, 900, 0};

    private static final int[] PAWN_T = {
            0, 0, 0, 0, 0, 0, 0, 0,
            50, 50, 50, 50, 50, 50, 50, 50,
            10, 10, 20, 30, 30, 20, 10, 10,
            5, 5, 10, 25, 25, 10, 5, 5,
            0, 0, 0, 20, 20, 0, 0, 0,
            5, -5, -10, 0, 0, -10, -5, 5,
            5, 10, 10, -20, -20, 10, 10, 5,
            0, 0, 0, 0, 0, 0, 0, 0};
    private static final int[] KNIGHT_T = {
            -50, -40, -30, -30, -30, -30, -40, -50,
            -40, -20, 0, 0, 0, 0, -20, -40,
            -30, 0, 10, 15, 15, 10, 0, -30,
            -30, 5, 15, 20, 20, 15, 5, -30,
            -30, 0, 15, 20, 20, 15, 0, -30,
            -30, 5, 10, 15, 15, 10, 5, -30,
            -40, -20, 0, 5, 5, 0, -20, -40,
            -50, -40, -30, -30, -30, -30, -40, -50};
    private static final int[] BISHOP_T = {
            -20, -10, -10, -10, -10, -10, -10, -20,
            -10, 0, 0, 0, 0, 0, 0, -10,
            -10, 0, 5, 10, 10, 5, 0, -10,
            -10, 5, 5, 10, 10, 5, 5, -10,
            -10, 0, 10, 10, 10, 10, 0, -10,
            -10, 10, 10, 10, 10, 10, 10, -10,
            -10, 5, 0, 0, 0, 0, 5, -10,
            -20, -10, -10, -10, -10, -10, -10, -20};
    private static final int[] ROOK_T = {
            0, 0, 0, 0, 0, 0, 0, 0,
            5, 10, 10, 10, 10, 10, 10, 5,
            -5, 0, 0, 0, 0, 0, 0, -5,
            -5, 0, 0, 0, 0, 0, 0, -5,
            -5, 0, 0, 0, 0, 0, 0, -5,
            -5, 0, 0, 0, 0, 0, 0, -5,
            -5, 0, 0, 0, 0, 0, 0, -5,
            0, 0, 0, 5, 5, 0, 0, 0};
    private static final int[] QUEEN_T = {
            -20, -10, -10, -5, -5, -10, -10, -20,
            -10, 0, 0, 0, 0, 0, 0, -10,
            -10, 0, 5, 5, 5, 5, 0, -10,
            -5, 0, 5, 5, 5, 5, 0, -5,
            0, 0, 5, 5, 5, 5, 0, -5,
            -10, 5, 5, 5, 5, 5, 0, -10,
            -10, 0, 5, 0, 0, 0, 0, -10,
            -20, -10, -10, -5, -5, -10, -10, -20};
    private static final int[] KING_MG_T = {
            -30, -40, -40, -50, -50, -40, -40, -30,
            -30, -40, -40, -50, -50, -40, -40, -30,
            -30, -40, -40, -50, -50, -40, -40, -30,
            -30, -40, -40, -50, -50, -40, -40, -30,
            -20, -30, -30, -40, -40, -30, -30, -20,
            -10, -20, -20, -20, -20, -20, -20, -10,
            20, 20, 0, 0, 0, 0, 20, 20,
            20, 30, 10, 0, 0, 10, 30, 20};
    private static final int[] KING_EG_T = {
            -50, -40, -30, -20, -20, -30, -40, -50,
            -30, -20, -10, 0, 0, -10, -20, -30,
            -30, -10, 20, 30, 30, 20, -10, -30,
            -30, -10, 30, 40, 40, 30, -10, -30,
            -30, -10, 30, 40, 40, 30, -10, -30,
            -30, -10, 20, 30, 30, 20, -10, -30,
            -30, -30, 0, 0, 0, 0, -30, -30,
            -50, -30, -30, -30, -30, -30, -30, -50};
    private static final int[][] PST = {null, PAWN_T, KNIGHT_T, BISHOP_T, ROOK_T, QUEEN_T};
    private static final int[] TROPISM = {0, 0, 3, 1, 2, 4, 0};
    private static final int[] PASSED_BONUS = {0, 0, 10, 20, 35, 60, 100, 0};

    private final Board board;
    private final int level;
    private final Random rnd;
    private final boolean aiWhite;
    private final int contempt;
    private final int[][] moveBuf = new int[MAX_PLY][256];
    private final int[][] scoreBuf = new int[MAX_PLY][256];
    private final int[][] killers = new int[MAX_PLY][2];
    private final int[][] history = new int[64][64];
    private long deadline;
    private boolean useTime;
    private boolean timeUp;
    private long nodes;

    private ChessAI(Board board, int level, Random rnd) {
        this.board = board;
        this.level = level;
        this.rnd = rnd;
        this.aiWhite = board.whiteToMove;
        this.contempt = level >= 4 ? 25 : 0;
    }

    /** Returns the best encoded move for the side to move of {@code source}, or 0 if there is no legal move. */
    public static int chooseMove(Board source, int level, Random rnd) {
        int lvl = Math.max(1, Math.min(4, level));
        return new ChessAI(source.copy(), lvl, rnd).think();
    }

    private int think() {
        int[] root = new int[256];
        int[] rootScores = new int[256];
        int n = board.legalMoves(root);
        if (n == 0) {
            return 0;
        }
        if (n == 1) {
            return root[0];
        }
        if (level == 1 && rnd.nextDouble() < 0.30) {
            return root[rnd.nextInt(n)];
        }
        int maxDepth = level == 1 ? 1 : level == 2 ? 2 : level == 3 ? 3 : 5;
        long timeLimitMs = level == 4 ? 4000 : level == 3 ? 2500 : 0;
        int noise = level == 1 ? 60 : level == 2 ? 12 : level == 3 ? 3 : 0;
        deadline = System.nanoTime() + timeLimitMs * 1_000_000L;
        scoreMoves(root, rootScores, n, 0);
        sortAll(root, rootScores, n);
        int bestMove = root[0];
        for (int depth = 1; depth <= maxDepth; depth++) {
            useTime = timeLimitMs > 0 && depth > 1;
            timeUp = false;
            int alpha = -INF;
            int iterBest = 0;
            int iterScore = -INF;
            for (int i = 0; i < n; i++) {
                int m = root[i];
                board.makeMove(m);
                int score;
                if (level <= 2) {
                    score = -search(depth - 1, -INF, INF, 1);
                } else {
                    score = -search(depth - 1, -INF, -alpha, 1);
                }
                board.unmakeMove();
                if (timeUp) {
                    break;
                }
                if (noise > 0) {
                    score += rnd.nextInt(noise * 2 + 1) - noise;
                }
                if (score > iterScore) {
                    iterScore = score;
                    iterBest = m;
                }
                if (level > 2 && score > alpha) {
                    alpha = score;
                }
            }
            if (timeUp) {
                break;
            }
            bestMove = iterBest;
            if (Math.abs(iterScore) >= MATE - 100) {
                break;
            }
            // principal variation first on the next iteration
            int idx = 0;
            for (int i = 0; i < n; i++) {
                if (root[i] == bestMove) {
                    idx = i;
                    break;
                }
            }
            for (int i = idx; i > 0; i--) {
                root[i] = root[i - 1];
            }
            root[0] = bestMove;
        }
        return bestMove;
    }

    private int drawScore() {
        // contempt: the AI (level 4) avoids draws
        return board.whiteToMove == aiWhite ? -contempt : contempt;
    }

    private int search(int depth, int alpha, int beta, int ply) {
        if ((++nodes & 1023) == 0 && useTime && System.nanoTime() > deadline) {
            timeUp = true;
        }
        if (timeUp) {
            return 0;
        }
        boolean white = board.whiteToMove;
        boolean inCheck = board.isInCheck(white);
        if (inCheck && level >= 4 && ply < 12) {
            depth++;
        }
        if (depth <= 0 || ply >= MAX_PLY - 2) {
            return level >= 3 ? quiesce(alpha, beta, ply, 0) : evaluate();
        }
        if (board.halfmoveClock >= 100) {
            return drawScore();
        }
        int[] moves = moveBuf[ply];
        int[] scores = scoreBuf[ply];
        int n = board.generate(moves, false);
        scoreMoves(moves, scores, n, ply);
        int best = -INF;
        int legal = 0;
        for (int i = 0; i < n; i++) {
            int bi = i;
            for (int j = i + 1; j < n; j++) {
                if (scores[j] > scores[bi]) bi = j;
            }
            if (bi != i) {
                int tm = moves[i];
                moves[i] = moves[bi];
                moves[bi] = tm;
                int ts = scores[i];
                scores[i] = scores[bi];
                scores[bi] = ts;
            }
            int m = moves[i];
            boolean quiet = board.squares[Board.to(m)] == 0 && Board.promotion(m) == 0;
            board.makeMove(m);
            if (board.isAttacked(board.kingSquare(white), !white)) {
                board.unmakeMove();
                continue;
            }
            legal++;
            int score = -search(depth - 1, -beta, -alpha, ply + 1);
            board.unmakeMove();
            if (timeUp) {
                return 0;
            }
            if (score > best) {
                best = score;
            }
            if (score > alpha) {
                alpha = score;
            }
            if (alpha >= beta) {
                if (quiet) {
                    if (killers[ply][0] != m) {
                        killers[ply][1] = killers[ply][0];
                        killers[ply][0] = m;
                    }
                    int from = Board.from(m);
                    int to = Board.to(m);
                    history[from][to] = Math.min(400_000, history[from][to] + depth * depth);
                }
                break;
            }
        }
        if (legal == 0) {
            return inCheck ? -MATE + ply : drawScore();
        }
        return best;
    }

    private int quiesce(int alpha, int beta, int ply, int qd) {
        if ((++nodes & 1023) == 0 && useTime && System.nanoTime() > deadline) {
            timeUp = true;
        }
        if (timeUp) {
            return 0;
        }
        int stand = evaluate();
        if (stand >= beta) {
            return beta;
        }
        if (stand > alpha) {
            alpha = stand;
        }
        int limit = level >= 4 ? 8 : 4;
        if (qd >= limit || ply >= MAX_PLY - 2) {
            return alpha;
        }
        boolean white = board.whiteToMove;
        int[] moves = moveBuf[ply];
        int[] scores = scoreBuf[ply];
        int n = board.generate(moves, true);
        scoreMoves(moves, scores, n, ply);
        for (int i = 0; i < n; i++) {
            int bi = i;
            for (int j = i + 1; j < n; j++) {
                if (scores[j] > scores[bi]) bi = j;
            }
            if (bi != i) {
                int tm = moves[i];
                moves[i] = moves[bi];
                moves[bi] = tm;
                int ts = scores[i];
                scores[i] = scores[bi];
                scores[bi] = ts;
            }
            board.makeMove(moves[i]);
            if (board.isAttacked(board.kingSquare(white), !white)) {
                board.unmakeMove();
                continue;
            }
            int score = -quiesce(-beta, -alpha, ply + 1, qd + 1);
            board.unmakeMove();
            if (timeUp) {
                return 0;
            }
            if (score >= beta) {
                return beta;
            }
            if (score > alpha) {
                alpha = score;
            }
        }
        return alpha;
    }

    private void scoreMoves(int[] moves, int[] scores, int n, int ply) {
        int[] sq = board.squares;
        for (int i = 0; i < n; i++) {
            int m = moves[i];
            int from = Board.from(m);
            int to = Board.to(m);
            int promo = Board.promotion(m);
            int attacker = Math.abs(sq[from]);
            int victim = Math.abs(sq[to]);
            if (victim == 0 && attacker == Board.PAWN && (from & 7) != (to & 7)) {
                victim = Board.PAWN;
            }
            int s;
            if (victim != 0) {
                s = 1_000_000 + VALUE[victim] * 16 - attacker;
            } else if (promo != 0) {
                s = 900_000 + promo;
            } else if (m == killers[ply][0]) {
                s = 800_000;
            } else if (m == killers[ply][1]) {
                s = 700_000;
            } else {
                s = history[from][to];
            }
            scores[i] = s;
        }
    }

    private void sortAll(int[] moves, int[] scores, int n) {
        for (int i = 1; i < n; i++) {
            int m = moves[i];
            int s = scores[i];
            int j = i - 1;
            while (j >= 0 && scores[j] < s) {
                moves[j + 1] = moves[j];
                scores[j + 1] = scores[j];
                j--;
            }
            moves[j + 1] = m;
            scores[j + 1] = s;
        }
    }

    /** Static evaluation from the point of view of the side to move. */
    private int evaluate() {
        int[] sq = board.squares;
        int score = 0;
        int nonPawnMaterial = 0;
        int whiteMaterial = 0;
        int blackMaterial = 0;
        int whiteBishops = 0;
        int blackBishops = 0;
        int wk = board.kingSquare(true);
        int bk = board.kingSquare(false);
        for (int s = 0; s < 64; s++) {
            int p = sq[s];
            if (p == 0) continue;
            int type = p > 0 ? p : -p;
            if (type == Board.KING) continue;
            boolean white = p > 0;
            int r = s >> 3;
            int f = s & 7;
            int idx = white ? (7 - r) * 8 + f : r * 8 + f;
            int v = VALUE[type] + PST[type][idx];
            if (level >= 4) {
                if (type == Board.PAWN) {
                    v += passedPawnBonus(sq, white, r, f);
                } else {
                    int ek = white ? bk : wk;
                    int dist = Math.max(Math.abs((ek >> 3) - r), Math.abs((ek & 7) - f));
                    v += (7 - dist) * TROPISM[type];
                }
            }
            if (white) {
                score += v;
                whiteMaterial += VALUE[type];
            } else {
                score -= v;
                blackMaterial += VALUE[type];
            }
            if (type != Board.PAWN) {
                nonPawnMaterial += VALUE[type];
                if (type == Board.BISHOP) {
                    if (white) whiteBishops++;
                    else blackBishops++;
                }
            }
        }
        double endgame = nonPawnMaterial <= 1600 ? 1.0 : nonPawnMaterial >= 3600 ? 0.0 : (3600 - nonPawnMaterial) / 2000.0;
        int wkIdx = (7 - (wk >> 3)) * 8 + (wk & 7);
        int bkIdx = (bk >> 3) * 8 + (bk & 7);
        score += (int) (KING_MG_T[wkIdx] * (1 - endgame) + KING_EG_T[wkIdx] * endgame);
        score -= (int) (KING_MG_T[bkIdx] * (1 - endgame) + KING_EG_T[bkIdx] * endgame);
        if (level >= 3) {
            if (whiteBishops >= 2) score += 30;
            if (blackBishops >= 2) score -= 30;
            score += (int) (pawnShield(sq, true, wk) * (1 - endgame));
            score -= (int) (pawnShield(sq, false, bk) * (1 - endgame));
        }
        if (level >= 4 && endgame > 0.5) {
            int diff = whiteMaterial - blackMaterial;
            if (diff >= 300) {
                score += mopUp(wk, bk);
            } else if (diff <= -300) {
                score -= mopUp(bk, wk);
            }
        }
        return board.whiteToMove ? score : -score;
    }

    private static int pawnShield(int[] sq, boolean white, int kingSq) {
        int r = kingSq >> 3;
        int f = kingSq & 7;
        if (white ? r > 1 : r < 6) {
            return 0;
        }
        int dir = white ? 1 : -1;
        int own = white ? Board.PAWN : -Board.PAWN;
        int bonus = 0;
        for (int df = -1; df <= 1; df++) {
            int nf = f + df;
            if (nf < 0 || nf > 7) continue;
            int r1 = r + dir;
            int r2 = r + 2 * dir;
            if (r1 >= 0 && r1 < 8 && sq[r1 * 8 + nf] == own) {
                bonus += 10;
            } else if (r2 >= 0 && r2 < 8 && sq[r2 * 8 + nf] == own) {
                bonus += 5;
            }
        }
        return bonus;
    }

    private static int passedPawnBonus(int[] sq, boolean white, int r, int f) {
        int enemy = white ? -Board.PAWN : Board.PAWN;
        if (white) {
            for (int rr = r + 1; rr <= 6; rr++) {
                for (int ff = Math.max(0, f - 1); ff <= Math.min(7, f + 1); ff++) {
                    if (sq[rr * 8 + ff] == enemy) return 0;
                }
            }
            return PASSED_BONUS[r];
        }
        for (int rr = r - 1; rr >= 1; rr--) {
            for (int ff = Math.max(0, f - 1); ff <= Math.min(7, f + 1); ff++) {
                if (sq[rr * 8 + ff] == enemy) return 0;
            }
        }
        return PASSED_BONUS[7 - r];
    }

    private static int mopUp(int winnerKing, int loserKing) {
        int lr = loserKing >> 3;
        int lf = loserKing & 7;
        int centerDist = Math.max(3 - Math.min(lr, 7 - lr), 3 - Math.min(lf, 7 - lf));
        int kingDist = Math.abs((winnerKing >> 3) - lr) + Math.abs((winnerKing & 7) - lf);
        return centerDist * 10 + (14 - kingDist) * 4;
    }
}
