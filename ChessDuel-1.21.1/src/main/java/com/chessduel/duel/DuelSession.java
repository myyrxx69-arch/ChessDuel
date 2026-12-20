package com.chessduel.duel;

import com.chessduel.chess.ChessGame;
import net.minecraft.server.level.ServerLevel;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/** State of one running duel (server side only). */
public final class DuelSession {
    public record FrozenState(boolean noAi, boolean noGravity) {
    }

    public final UUID playerId;
    public final UUID mobId;
    public final ServerLevel level;
    public final int difficulty;
    public final String mobName;
    public final long startTick;
    public final ChessGame game = new ChessGame();
    public final Map<UUID, FrozenState> frozen = new HashMap<>();

    public float mobHealth;
    public float mobMaxHealth;
    public boolean coinResolved;
    public boolean playerWhite = true;
    public boolean aiThinking;
    public boolean finished;

    public DuelSession(UUID playerId, UUID mobId, ServerLevel level, int difficulty, String mobName,
                       float mobHealth, float mobMaxHealth) {
        this.playerId = playerId;
        this.mobId = mobId;
        this.level = level;
        this.difficulty = difficulty;
        this.mobName = mobName;
        this.mobHealth = mobHealth;
        this.mobMaxHealth = mobMaxHealth;
        this.startTick = level.getGameTime();
    }
}
