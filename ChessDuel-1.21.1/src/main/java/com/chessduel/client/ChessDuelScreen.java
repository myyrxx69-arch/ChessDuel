package com.chessduel.client;

import com.chessduel.chess.Board;
import com.chessduel.network.CoinChoicePacket;
import com.chessduel.network.CoinResultPacket;
import com.chessduel.network.GameStatePacket;
import com.chessduel.network.ModNetwork;
import com.chessduel.network.MovePacket;
import com.chessduel.network.OpenDuelPacket;
import com.chessduel.network.ResignPacket;
import com.mojang.blaze3d.systems.RenderSystem;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;

import java.util.Random;

/**
 * The chess duel screen: coin toss (heads or tails) followed by an 8x8 board with highlighting.
 * ESC is blocked while the game is running; the only way out is the "Resign" button.
 */
public class ChessDuelScreen extends Screen {
    private static final String[] PIECE_NAMES = {"", "pawn", "knight", "bishop", "rook", "queen", "king"};
    private static final ResourceLocation[][] TEXTURES = new ResourceLocation[2][7];

    static {
        for (int color = 0; color < 2; color++) {
            for (int type = 1; type <= 6; type++) {
                TEXTURES[color][type] = ResourceLocation.fromNamespaceAndPath("chessduel",
                        "textures/gui/pieces/" + (color == 0 ? "white" : "black") + "_" + PIECE_NAMES[type] + ".png");
            }
        }
    }

    private static final int LIGHT_SQUARE = 0xFFF0D9B5;
    private static final int DARK_SQUARE = 0xFFB58863;
    private static final int[] PROMOTION_CHOICES = {Board.QUEEN, Board.ROOK, Board.BISHOP, Board.KNIGHT};
    private static final long COIN_ANIM_MS = 2400L;
    private static final long COIN_HOLD_MS = 1600L;

    private enum Phase {
        COIN_CHOICE, COIN_WAIT, COIN_ANIM, GAME
    }

    private final String mobName;
    private final int difficulty;
    private float mobHealth;
    private float mobMaxHealth;

    private Phase phase = Phase.COIN_CHOICE;
    private Board board = Board.startPosition();
    private boolean playerWhite = true;
    private boolean thinking;
    private int status;
    private String reasonKey = "";
    private int lastFrom = -1;
    private int lastTo = -1;

    private int selected = -1;
    private final int[] legalMoves = new int[256];
    private int legalCount;
    private int promoFrom = -1;
    private int promoTo = -1;

    private boolean coinHeads;
    private long coinStart;
    private GameStatePacket pendingState;

    private int cell;
    private int boardX;
    private int boardY;
    private int panelX;
    private static final int PANEL_WIDTH = 150;

    public ChessDuelScreen(OpenDuelPacket info) {
        super(Component.translatable("chessduel.title"));
        this.mobName = info.mobName();
        this.difficulty = info.level();
        this.mobHealth = info.health();
        this.mobMaxHealth = info.maxHealth();
    }

    // ------------------------------------------------------------------ screen behaviour

    @Override
    public boolean isPauseScreen() {
        return true;
    }

    @Override
    public boolean shouldCloseOnEsc() {
        return status != 0;
    }

    @Override
    protected void init() {
        computeLayout();
        int cx = this.width / 2;
        if (phase == Phase.COIN_CHOICE) {
            this.addRenderableWidget(Button.builder(Component.translatable("chessduel.coin.heads"), b -> chooseCoin(true))
                    .bounds(cx - 160, this.height / 2 + 40, 100, 20).build());
            this.addRenderableWidget(Button.builder(Component.translatable("chessduel.coin.tails"), b -> chooseCoin(false))
                    .bounds(cx - 50, this.height / 2 + 40, 100, 20).build());
            this.addRenderableWidget(Button.builder(Component.translatable("chessduel.coin.random"),
                            b -> chooseCoin(new Random().nextBoolean()))
                    .bounds(cx + 60, this.height / 2 + 40, 100, 20).build());
            this.addRenderableWidget(Button.builder(Component.translatable("chessduel.button.resign"), b -> resign())
                    .bounds(cx - 50, this.height / 2 + 72, 100, 20).build());
        } else if (phase == Phase.GAME) {
            int by = boardY + cell * 8 - 20;
            if (status == 0) {
                this.addRenderableWidget(Button.builder(Component.translatable("chessduel.button.resign"), b -> resign())
                        .bounds(panelX, by, PANEL_WIDTH, 20).build());
            } else {
                this.addRenderableWidget(Button.builder(Component.translatable("chessduel.button.close"), b -> this.onClose())
                        .bounds(panelX, by, PANEL_WIDTH, 20).build());
            }
        }
    }

    private void computeLayout() {
        int avail = Math.min(this.height - 56, this.width - PANEL_WIDTH - 40);
        cell = Math.max(20, avail / 8);
        int totalWidth = cell * 8 + 14 + PANEL_WIDTH;
        boardX = (this.width - totalWidth) / 2;
        boardY = (this.height - cell * 8) / 2 + 8;
        panelX = boardX + cell * 8 + 14;
    }

    @Override
    public void tick() {
        super.tick();
        if (phase == Phase.COIN_ANIM && System.currentTimeMillis() - coinStart > COIN_ANIM_MS + COIN_HOLD_MS) {
            phase = Phase.GAME;
            if (pendingState != null) {
                applyState(pendingState);
                pendingState = null;
            }
            this.rebuildWidgets();
        }
    }

    // ------------------------------------------------------------------ packets

    public void onCoinResult(CoinResultPacket packet) {
        coinHeads = packet.heads();
        playerWhite = packet.playerWhite();
        coinStart = System.currentTimeMillis();
        phase = Phase.COIN_ANIM;
        this.rebuildWidgets();
    }

    public void onGameState(GameStatePacket packet) {
        if (phase == Phase.COIN_ANIM && packet.status() == 0) {
            pendingState = packet;
            return;
        }
        boolean wasOver = status != 0;
        applyState(packet);
        if (phase != Phase.GAME && status != 0) {
            phase = Phase.GAME;
            this.rebuildWidgets();
        } else if (!wasOver && status != 0) {
            this.rebuildWidgets();
        }
    }

    private void applyState(GameStatePacket packet) {
        board = Board.fromFen(packet.fen());
        lastFrom = packet.lastFrom();
        lastTo = packet.lastTo();
        status = packet.status();
        reasonKey = packet.reason();
        playerWhite = packet.playerWhite();
        thinking = packet.thinking();
        mobHealth = packet.mobHealth();
        mobMaxHealth = packet.mobMaxHealth();
        selected = -1;
        promoFrom = -1;
        promoTo = -1;
        legalCount = 0;
        if (status == 0 && board.whiteToMove == playerWhite && !thinking) {
            legalCount = board.legalMoves(legalMoves);
        }
    }

    // ------------------------------------------------------------------ actions

    private void chooseCoin(boolean heads) {
        if (phase != Phase.COIN_CHOICE) {
            return;
        }
        phase = Phase.COIN_WAIT;
        this.rebuildWidgets();
        ModNetwork.sendToServer(new CoinChoicePacket(heads));
    }

    private void resign() {
        ModNetwork.sendToServer(new ResignPacket());
    }

    private boolean isMyTurn() {
        return phase == Phase.GAME && status == 0 && !thinking && board.whiteToMove == playerWhite;
    }

    private void sendMove(int from, int to, int promotion) {
        ModNetwork.sendToServer(new MovePacket(from, to, promotion));
        for (int i = 0; i < legalCount; i++) {
            int m = legalMoves[i];
            if (Board.from(m) == from && Board.to(m) == to && (Board.promotion(m) == 0 || Board.promotion(m) == promotion)) {
                board.makeMove(m);
                break;
            }
        }
        lastFrom = from;
        lastTo = to;
        thinking = true;
        selected = -1;
        promoFrom = -1;
        promoTo = -1;
        legalCount = 0;
    }

    private int squareAt(double mx, double my) {
        int col = (int) Math.floor((mx - boardX) / cell);
        int row = (int) Math.floor((my - boardY) / cell);
        if (col < 0 || col > 7 || row < 0 || row > 7 || mx < boardX || my < boardY) {
            return -1;
        }
        int file = playerWhite ? col : 7 - col;
        int rank = playerWhite ? 7 - row : row;
        return rank * 8 + file;
    }

    @Override
    public boolean mouseClicked(double mx, double my, int button) {
        if (super.mouseClicked(mx, my, button)) {
            return true;
        }
        if (button != 0 || phase != Phase.GAME || status != 0) {
            return true;
        }
        if (promoFrom >= 0) {
            int px = boardX + cell * 2;
            int py = boardY + cell * 3 + cell / 2;
            if (my >= py && my < py + cell && mx >= px && mx < px + cell * 4) {
                int choice = PROMOTION_CHOICES[(int) ((mx - px) / cell)];
                sendMove(promoFrom, promoTo, choice);
            } else {
                promoFrom = -1;
                promoTo = -1;
            }
            return true;
        }
        if (!isMyTurn()) {
            return true;
        }
        int sq = squareAt(mx, my);
        if (sq < 0) {
            selected = -1;
            return true;
        }
        int piece = board.squares[sq];
        if (piece != 0 && (piece > 0) == playerWhite) {
            selected = (selected == sq) ? -1 : sq;
            return true;
        }
        if (selected >= 0) {
            boolean found = false;
            boolean needsPromotion = false;
            for (int i = 0; i < legalCount; i++) {
                int m = legalMoves[i];
                if (Board.from(m) == selected && Board.to(m) == sq) {
                    found = true;
                    if (Board.promotion(m) != 0) {
                        needsPromotion = true;
                    }
                }
            }
            if (!found) {
                selected = -1;
            } else if (needsPromotion) {
                promoFrom = selected;
                promoTo = sq;
            } else {
                sendMove(selected, sq, 0);
            }
        }
        return true;
    }

    // ------------------------------------------------------------------ rendering

    @Override
    public void render(GuiGraphics g, int mouseX, int mouseY, float partialTick) {
        this.renderBackground(g, mouseX, mouseY, partialTick);
        if (phase == Phase.GAME) {
            renderGame(g);
        } else {
            renderCoin(g);
        }
        super.render(g, mouseX, mouseY, partialTick);
    }

    private void drawScaled(GuiGraphics g, Component text, int cx, int y, float scale, int color) {
        g.pose().pushPose();
        g.pose().translate(cx, y, 0);
        g.pose().scale(scale, scale, 1.0F);
        g.drawCenteredString(this.font, text, 0, 0, color);
        g.pose().popPose();
    }

    private void drawCoin(GuiGraphics g, int cx, int cy, int radius, double scaleY, boolean headsFace) {
        int ry = Math.max(1, (int) (radius * scaleY));
        int rim = 0xFF8A5A00;
        int face = headsFace ? 0xFFF2C94C : 0xFFD9A441;
        for (int dy = -ry; dy <= ry; dy++) {
            double k = (double) dy / ry;
            int hw = (int) (radius * Math.sqrt(Math.max(0.0D, 1.0D - k * k)));
            g.fill(cx - hw, cy + dy, cx + hw, cy + dy + 1, rim);
        }
        int innerR = radius - 4;
        int innerRy = Math.max(0, ry - 3);
        for (int dy = -innerRy; dy <= innerRy; dy++) {
            double k = innerRy == 0 ? 0.0D : (double) dy / innerRy;
            int hw = (int) (innerR * Math.sqrt(Math.max(0.0D, 1.0D - k * k)));
            g.fill(cx - hw, cy + dy, cx + hw, cy + dy + 1, face);
        }
        if (scaleY > 0.3D) {
            Component letter = Component.translatable(headsFace ? "chessduel.coin.heads.short" : "chessduel.coin.tails.short");
            g.pose().pushPose();
            g.pose().translate(cx, cy, 0);
            g.pose().scale(2.4F, (float) (2.4D * scaleY), 1.0F);
            g.drawCenteredString(this.font, letter, 0, -4, 0xFF5A3A00);
            g.pose().popPose();
        }
    }

    private void renderCoin(GuiGraphics g) {
        int cx = this.width / 2;
        int cy = this.height / 2;
        drawScaled(g, Component.translatable("chessduel.title"), cx, cy - 110, 2.0F, 0xFFFFFFFF);
        drawScaled(g, Component.translatable("chessduel.coin.title"), cx, cy - 80, 1.5F, 0xFFFFD75E);
        g.drawCenteredString(this.font, Component.translatable("chessduel.coin.subtitle"), cx, cy - 60, 0xFFC8C8C8);
        g.drawCenteredString(this.font,
                Component.literal(mobName).append(Component.literal("  -  "))
                        .append(Component.translatable("chessduel.level", difficulty, Component.translatable("chessduel.level." + difficulty))),
                cx, cy - 46, 0xFFFFFFFF);

        if (phase == Phase.COIN_CHOICE) {
            drawCoin(g, cx, cy - 4, 26, 1.0D, true);
        } else if (phase == Phase.COIN_WAIT) {
            drawCoin(g, cx, cy - 4, 26, 1.0D, true);
            g.drawCenteredString(this.font, Component.translatable("chessduel.coin.flipping"), cx, cy + 36, 0xFFFFFFFF);
        } else {
            long elapsed = System.currentTimeMillis() - coinStart;
            double p = Math.min(1.0D, (double) elapsed / COIN_ANIM_MS);
            double eased = 1.0D - Math.pow(1.0D - p, 2.0D);
            double angle = eased * Math.PI * 12.0D + (coinHeads ? 0.0D : Math.PI);
            double cos = Math.cos(angle);
            int lift = (int) (Math.sin(Math.PI * p) * 70.0D);
            drawCoin(g, cx, cy - 4 - lift, 26, Math.abs(cos), cos > 0.0D);
            if (p >= 1.0D) {
                g.drawCenteredString(this.font,
                        Component.translatable(coinHeads ? "chessduel.coin.result.heads" : "chessduel.coin.result.tails"),
                        cx, cy + 30, 0xFFFFD75E);
                g.drawCenteredString(this.font,
                        Component.translatable(playerWhite ? "chessduel.coin.you_white" : "chessduel.coin.you_black"),
                        cx, cy + 44, playerWhite ? 0xFFFFFFFF : 0xFFB0B0B0);
            } else {
                g.drawCenteredString(this.font, Component.translatable("chessduel.coin.flipping"), cx, cy + 36, 0xFFFFFFFF);
            }
        }
    }

    private void drawPiece(GuiGraphics g, int piece, int x, int y, int size) {
        int type = Math.abs(piece);
        int color = piece > 0 ? 0 : 1;
        RenderSystem.enableBlend();
        RenderSystem.defaultBlendFunc();
        g.blit(TEXTURES[color][type], x, y, size, size, 0.0F, 0.0F, 64, 64, 64, 64);
    }

    private void renderGame(GuiGraphics g) {
        boolean flipped = !playerWhite;
        int kingSquare = board.isInCheck(board.whiteToMove) ? board.kingSquare(board.whiteToMove) : -1;
        int margin = 3;
        g.fill(boardX - margin, boardY - margin, boardX + cell * 8 + margin, boardY + cell * 8 + margin, 0xFF2B1B0E);

        for (int row = 0; row < 8; row++) {
            for (int col = 0; col < 8; col++) {
                int file = flipped ? 7 - col : col;
                int rank = flipped ? row : 7 - row;
                int sq = rank * 8 + file;
                int x = boardX + col * cell;
                int y = boardY + row * cell;
                boolean light = ((rank + file) & 1) == 1;
                g.fill(x, y, x + cell, y + cell, light ? LIGHT_SQUARE : DARK_SQUARE);
                if (sq == lastFrom || sq == lastTo) {
                    g.fill(x, y, x + cell, y + cell, 0x88F6F669);
                }
                if (sq == selected) {
                    g.fill(x, y, x + cell, y + cell, 0xAA5AC85A);
                }
                if (sq == kingSquare) {
                    g.fill(x, y, x + cell, y + cell, 0xAAE03030);
                }
                int piece = board.squares[sq];
                if (piece != 0) {
                    drawPiece(g, piece, x, y, cell);
                }
                if (col == 0) {
                    g.drawString(this.font, String.valueOf(rank + 1), x + 2, y + 2, light ? 0xFF8B5A2B : 0xFFF0D9B5, false);
                }
                if (row == 7) {
                    g.drawString(this.font, String.valueOf((char) ('a' + file)), x + cell - 7, y + cell - 10,
                            light ? 0xFF8B5A2B : 0xFFF0D9B5, false);
                }
            }
        }

        if (selected >= 0 && isMyTurn()) {
            for (int i = 0; i < legalCount; i++) {
                int m = legalMoves[i];
                if (Board.from(m) != selected) continue;
                int to = Board.to(m);
                int file = to & 7;
                int rank = to >> 3;
                int col = flipped ? 7 - file : file;
                int row = flipped ? rank : 7 - rank;
                int x = boardX + col * cell;
                int y = boardY + row * cell;
                boolean capture = board.squares[to] != 0
                        || (Math.abs(board.squares[selected]) == Board.PAWN && (selected & 7) != file);
                if (capture) {
                    int t = Math.max(2, cell / 12);
                    int color = 0xCCC03030;
                    g.fill(x, y, x + cell, y + t, color);
                    g.fill(x, y + cell - t, x + cell, y + cell, color);
                    g.fill(x, y, x + t, y + cell, color);
                    g.fill(x + cell - t, y, x + cell, y + cell, color);
                } else {
                    int r = Math.max(3, cell / 7);
                    g.fill(x + cell / 2 - r, y + cell / 2 - r, x + cell / 2 + r, y + cell / 2 + r, 0xAA2E7D32);
                }
            }
        }

        renderPanel(g);

        if (promoFrom >= 0) {
            int px = boardX + cell * 2;
            int py = boardY + cell * 3 + cell / 2;
            g.fill(px - 4, py - 16, px + cell * 4 + 4, py + cell + 4, 0xEE202020);
            g.drawCenteredString(this.font, Component.translatable("chessduel.promotion.title"), px + cell * 2, py - 12, 0xFFFFFFFF);
            for (int i = 0; i < 4; i++) {
                g.fill(px + i * cell, py, px + (i + 1) * cell, py + cell, (i & 1) == 0 ? LIGHT_SQUARE : DARK_SQUARE);
                drawPiece(g, playerWhite ? PROMOTION_CHOICES[i] : -PROMOTION_CHOICES[i], px + i * cell, py, cell);
            }
        }

        if (status != 0) {
            int by = boardY + cell * 3;
            g.fill(boardX, by, boardX + cell * 8, by + cell * 2, 0xCC101010);
            int color;
            String key;
            switch (status) {
                case 1 -> {
                    color = 0xFF55FF55;
                    key = "chessduel.end.win";
                }
                case 2 -> {
                    color = 0xFFFF5555;
                    key = "chessduel.end.loss";
                }
                case 3 -> {
                    color = 0xFFFFFF55;
                    key = "chessduel.end.draw";
                }
                default -> {
                    color = 0xFFAAAAAA;
                    key = "chessduel.end.aborted";
                }
            }
            drawScaled(g, Component.translatable(key), boardX + cell * 4, by + cell / 2 - 6, 2.2F, color);
            if (!reasonKey.isEmpty()) {
                g.drawCenteredString(this.font, Component.translatable(reasonKey), boardX + cell * 4, by + cell + cell / 3, 0xFFFFFFFF);
            }
        }
    }

    private void renderPanel(GuiGraphics g) {
        int x = panelX;
        int y = boardY;
        g.drawString(this.font, Component.translatable("chessduel.title"), x, y - 14, 0xFFFFD75E, true);
        g.drawString(this.font, Component.translatable("chessduel.opponent"), x, y, 0xFFAAAAAA, false);
        g.drawString(this.font, Component.literal(mobName), x, y + 12, 0xFFFFFFFF, true);
        g.drawString(this.font, Component.translatable("chessduel.level", difficulty,
                Component.translatable("chessduel.level." + difficulty)), x, y + 24, 0xFFFFAA55, false);

        int barY = y + 40;
        float ratio = mobMaxHealth <= 0.0F ? 0.0F : Math.max(0.0F, Math.min(1.0F, mobHealth / mobMaxHealth));
        g.fill(x, barY, x + PANEL_WIDTH, barY + 8, 0xFF303030);
        g.fill(x + 1, barY + 1, x + 1 + (int) ((PANEL_WIDTH - 2) * ratio), barY + 7, 0xFFC02828);
        g.drawString(this.font, Component.translatable("chessduel.health", String.format("%.1f", mobHealth),
                String.format("%.1f", mobMaxHealth)), x, barY + 11, 0xFFE0E0E0, false);

        g.drawString(this.font, Component.translatable("chessduel.you_play",
                Component.translatable(playerWhite ? "chessduel.side.white" : "chessduel.side.black")), x, y + 70, 0xFFFFFFFF, false);
        g.drawString(this.font, Component.translatable("chessduel.move", board.fullmoveNumber), x, y + 82, 0xFFAAAAAA, false);

        if (status == 0) {
            Component text;
            int color;
            if (thinking) {
                text = Component.translatable("chessduel.status.thinking");
                color = 0xFFFFAA55;
            } else if (board.whiteToMove == playerWhite) {
                text = Component.translatable("chessduel.status.your_turn");
                color = 0xFF55FF55;
            } else {
                text = Component.translatable("chessduel.status.waiting");
                color = 0xFFAAAAAA;
            }
            g.drawString(this.font, text, x, y + 100, color, true);
            if (board.isInCheck(board.whiteToMove)) {
                g.drawString(this.font, Component.translatable("chessduel.status.check"), x, y + 114, 0xFFFF5555, true);
            }
        }
    }
}
