package com.chessduel.duel;

import com.chessduel.chess.Board;
import com.chessduel.chess.ChessAI;
import com.chessduel.chess.ChessGame;
import com.chessduel.network.CoinResultPacket;
import com.chessduel.network.GameStatePacket;
import com.chessduel.network.ModNetwork;
import com.chessduel.network.OpenDuelPacket;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.boss.enderdragon.EnderDragon;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.server.ServerLifecycleHooks;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.Map;
import java.util.Random;
import java.util.UUID;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * Server-side duel controller. Everything except the AI search runs on the server thread.
 * The chess AI is calculated on a worker thread and its result is queued back to the server thread.
 */
public final class DuelManager {
    public enum Outcome {
        PLAYER_WIN, PLAYER_LOSS, DRAW, ABORTED
    }

    private static final double FREEZE_RADIUS = 16.0D;
    private static final int COOLDOWN_TICKS = 200;
    private static final int COIN_TIMEOUT_TICKS = 1200;
    private static final long MIN_THINK_MS = 700L;

    private static final Random RANDOM = new Random();
    private static final Map<UUID, DuelSession> BY_PLAYER = new HashMap<>();
    private static final Map<UUID, UUID> FROZEN_MOBS = new HashMap<>();
    private static final Map<UUID, Long> COOLDOWNS = new HashMap<>();
    private static final ExecutorService AI_POOL = Executors.newFixedThreadPool(2, runnable -> {
        Thread thread = new Thread(runnable, "ChessDuel-AI");
        thread.setDaemon(true);
        return thread;
    });
    private static boolean bypass;

    private DuelManager() {
    }

    // ------------------------------------------------------------------ queries used by events

    /** True while the duel code itself is dealing damage (so the interception must let it pass). */
    public static boolean isBypass() {
        return bypass;
    }

    /** True for a mob frozen by a duel and for a player who is currently in a duel. */
    public static boolean isProtected(LivingEntity entity) {
        UUID id = entity.getUUID();
        return FROZEN_MOBS.containsKey(id) || BY_PLAYER.containsKey(id);
    }

    // ------------------------------------------------------------------ start

    public static void tryStart(ServerPlayer player, Mob mob) {
        if (BY_PLAYER.containsKey(player.getUUID()) || FROZEN_MOBS.containsKey(mob.getUUID())) {
            return;
        }
        if (mob.level() != player.level() || !mob.isAlive()) {
            return;
        }
        long now = player.serverLevel().getGameTime();
        Long until = COOLDOWNS.get(mob.getUUID());
        if (until != null) {
            if (now < until) {
                player.displayClientMessage(Component.translatable("chessduel.message.cooldown", mob.getDisplayName()), true);
                return;
            }
            COOLDOWNS.remove(mob.getUUID());
        }
        int difficulty = DuelDifficulty.levelFor(mob);
        DuelSession session = new DuelSession(player.getUUID(), mob.getUUID(), player.serverLevel(), difficulty,
                mob.getDisplayName().getString(), mob.getHealth(), mob.getMaxHealth());
        BY_PLAYER.put(player.getUUID(), session);

        freezeMob(session, mob);
        for (Mob other : session.level.getEntitiesOfClass(Mob.class, player.getBoundingBox().inflate(FREEZE_RADIUS))) {
            freezeMob(session, other);
        }

        String typeKey = BuiltInRegistries.ENTITY_TYPE.getKey(mob.getType()).toString();
        ModNetwork.sendToPlayer(player, new OpenDuelPacket(mob.getId(), session.mobName, typeKey,
                session.mobHealth, session.mobMaxHealth, difficulty));
    }

    private static void freezeMob(DuelSession session, Mob mob) {
        if (FROZEN_MOBS.containsKey(mob.getUUID())) {
            return;
        }
        session.frozen.put(mob.getUUID(), new DuelSession.FrozenState(mob.isNoAi(), mob.isNoGravity()));
        FROZEN_MOBS.put(mob.getUUID(), session.playerId);
        mob.getNavigation().stop();
        mob.setNoAi(true);
        mob.setNoGravity(true);
        mob.setDeltaMovement(Vec3.ZERO);
    }

    private static void unfreezeAll(DuelSession session) {
        for (Map.Entry<UUID, DuelSession.FrozenState> entry : session.frozen.entrySet()) {
            FROZEN_MOBS.remove(entry.getKey());
            Entity entity = session.level.getEntity(entry.getKey());
            if (entity instanceof Mob mob) {
                mob.setNoAi(entry.getValue().noAi());
                mob.setNoGravity(entry.getValue().noGravity());
            }
        }
        session.frozen.clear();
    }

    // ------------------------------------------------------------------ packets from the client

    public static void onCoinChoice(ServerPlayer player, boolean heads) {
        DuelSession session = BY_PLAYER.get(player.getUUID());
        if (session == null || session.finished || session.coinResolved) {
            return;
        }
        boolean flip = RANDOM.nextBoolean();
        session.coinResolved = true;
        session.playerWhite = (flip == heads);
        ModNetwork.sendToPlayer(player, new CoinResultPacket(flip, session.playerWhite));
        if (session.playerWhite) {
            sendState(player, session, 0, "");
        } else {
            startAi(player, session);
        }
    }

    public static void onMove(ServerPlayer player, int from, int to, int promotion) {
        DuelSession session = BY_PLAYER.get(player.getUUID());
        if (session == null || session.finished || !session.coinResolved || session.aiThinking) {
            return;
        }
        if (session.game.status() != ChessGame.Status.ONGOING
                || session.game.board().whiteToMove != session.playerWhite) {
            return;
        }
        if (from < 0 || from > 63 || to < 0 || to > 63 || !session.game.play(from, to, promotion)) {
            sendState(player, session, 0, "");
            return;
        }
        if (session.game.status() == ChessGame.Status.ONGOING) {
            startAi(player, session);
        } else {
            finishFromStatus(player, session);
        }
    }

    public static void onResign(ServerPlayer player) {
        DuelSession session = BY_PLAYER.get(player.getUUID());
        if (session != null && !session.finished) {
            finish(session, player, Outcome.PLAYER_LOSS, "chessduel.reason.resign");
        }
    }

    public static void onPlayerLeave(ServerPlayer player) {
        DuelSession session = BY_PLAYER.get(player.getUUID());
        if (session != null && !session.finished) {
            finish(session, null, Outcome.ABORTED, "chessduel.reason.aborted");
        }
    }

    public static void abortAll() {
        for (DuelSession session : new ArrayList<>(BY_PLAYER.values())) {
            finish(session, null, Outcome.ABORTED, "chessduel.reason.aborted");
        }
        BY_PLAYER.clear();
        FROZEN_MOBS.clear();
        COOLDOWNS.clear();
    }

    // ------------------------------------------------------------------ AI

    private static void startAi(ServerPlayer player, DuelSession session) {
        session.aiThinking = true;
        sendState(player, session, 0, "");
        Board copy = session.game.board().copy();
        int level = session.difficulty;
        MinecraftServer server = session.level.getServer();
        UUID playerId = session.playerId;
        CompletableFuture.supplyAsync(() -> {
            long start = System.currentTimeMillis();
            int move;
            try {
                move = ChessAI.chooseMove(copy, level, new Random());
            } catch (Throwable t) {
                move = 0;
            }
            long left = MIN_THINK_MS - (System.currentTimeMillis() - start);
            if (left > 0) {
                try {
                    Thread.sleep(left);
                } catch (InterruptedException ignored) {
                    Thread.currentThread().interrupt();
                }
            }
            return move;
        }, AI_POOL).thenAccept(move -> server.execute(() -> applyAiMove(server, playerId, session, move)));
    }

    private static void applyAiMove(MinecraftServer server, UUID playerId, DuelSession session, int move) {
        if (session.finished || BY_PLAYER.get(playerId) != session) {
            return;
        }
        session.aiThinking = false;
        ServerPlayer player = server.getPlayerList().getPlayer(playerId);
        if (player == null) {
            finish(session, null, Outcome.ABORTED, "chessduel.reason.aborted");
            return;
        }
        if (move == 0 || !session.game.playMove(move)) {
            int fallback = session.game.anyLegalMove();
            if (fallback == 0 || !session.game.playMove(fallback)) {
                finishFromStatus(player, session);
                return;
            }
        }
        if (session.game.status() == ChessGame.Status.ONGOING) {
            sendState(player, session, 0, "");
        } else {
            finishFromStatus(player, session);
        }
    }

    // ------------------------------------------------------------------ ticking

    public static void tick() {
        MinecraftServer server = ServerLifecycleHooks.getCurrentServer();
        if (server == null) {
            return;
        }
        if (server.getTickCount() % 200 == 0 && !COOLDOWNS.isEmpty()) {
            long now = server.overworld().getGameTime();
            COOLDOWNS.values().removeIf(until -> until < now);
        }
        if (BY_PLAYER.isEmpty()) {
            return;
        }
        for (DuelSession session : new ArrayList<>(BY_PLAYER.values())) {
            if (session.finished) {
                continue;
            }
            ServerPlayer player = server.getPlayerList().getPlayer(session.playerId);
            if (player == null || !player.isAlive() || player.serverLevel() != session.level) {
                finish(session, null, Outcome.ABORTED, "chessduel.reason.aborted");
                continue;
            }
            Entity target = session.level.getEntity(session.mobId);
            if (!(target instanceof Mob) || !target.isAlive()) {
                finish(session, player, Outcome.ABORTED, "chessduel.reason.aborted");
                continue;
            }
            for (UUID id : session.frozen.keySet()) {
                Entity frozen = session.level.getEntity(id);
                if (frozen != null) {
                    frozen.setDeltaMovement(Vec3.ZERO);
                }
            }
            if (!session.coinResolved && session.level.getGameTime() - session.startTick > COIN_TIMEOUT_TICKS) {
                finish(session, player, Outcome.ABORTED, "chessduel.reason.aborted");
            }
        }
    }

    // ------------------------------------------------------------------ results

    private static void finishFromStatus(ServerPlayer player, DuelSession session) {
        switch (session.game.status()) {
            case WHITE_WINS -> finish(session, player,
                    session.playerWhite ? Outcome.PLAYER_WIN : Outcome.PLAYER_LOSS, "chessduel.reason.checkmate");
            case BLACK_WINS -> finish(session, player,
                    session.playerWhite ? Outcome.PLAYER_LOSS : Outcome.PLAYER_WIN, "chessduel.reason.checkmate");
            case STALEMATE -> finish(session, player, Outcome.DRAW, "chessduel.reason.stalemate");
            case INSUFFICIENT_MATERIAL -> finish(session, player, Outcome.DRAW, "chessduel.reason.insufficient");
            case THREEFOLD_REPETITION -> finish(session, player, Outcome.DRAW, "chessduel.reason.repetition");
            case FIFTY_MOVE_RULE -> finish(session, player, Outcome.DRAW, "chessduel.reason.fifty");
            default -> {
            }
        }
    }

    private static void finish(DuelSession session, ServerPlayer player, Outcome outcome, String reason) {
        if (session.finished) {
            return;
        }
        session.finished = true;
        session.aiThinking = false;
        BY_PLAYER.remove(session.playerId);
        unfreezeAll(session);
        int code = switch (outcome) {
            case PLAYER_WIN -> 1;
            case PLAYER_LOSS -> 2;
            case DRAW -> 3;
            case ABORTED -> 4;
        };
        if (player != null) {
            sendState(player, session, code, reason);
        }
        switch (outcome) {
            case PLAYER_WIN -> {
                Entity entity = session.level.getEntity(session.mobId);
                if (player != null && entity instanceof Mob mob && mob.isAlive()) {
                    killMob(player, mob);
                }
            }
            case PLAYER_LOSS -> {
                if (player != null && player.isAlive()) {
                    killPlayer(player);
                }
            }
            case DRAW, ABORTED -> COOLDOWNS.put(session.mobId, session.level.getGameTime() + COOLDOWN_TICKS);
        }
    }

    private static void killMob(ServerPlayer player, Mob mob) {
        bypass = true;
        try {
            mob.setInvulnerable(false);
            DamageSource source = player.damageSources().playerAttack(player);
            if (mob instanceof EnderDragon dragon) {
                dragon.hurt(dragon.getSubEntities()[0], source, Float.MAX_VALUE);
            } else {
                mob.hurt(source, Float.MAX_VALUE);
                if (mob.isAlive()) {
                    mob.kill();
                }
            }
        } finally {
            bypass = false;
        }
    }

    private static void killPlayer(ServerPlayer player) {
        bypass = true;
        try {
            player.kill();
        } finally {
            bypass = false;
        }
    }

    private static void sendState(ServerPlayer player, DuelSession session, int status, String reason) {
        Entity entity = session.level.getEntity(session.mobId);
        if (entity instanceof LivingEntity living) {
            session.mobHealth = living.getHealth();
            session.mobMaxHealth = living.getMaxHealth();
        }
        ModNetwork.sendToPlayer(player, new GameStatePacket(
                session.game.board().toFen(), session.game.lastFrom(), session.game.lastTo(), status, reason,
                session.playerWhite, session.aiThinking, session.mobHealth, session.mobMaxHealth));
    }
}
