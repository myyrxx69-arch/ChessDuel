package com.chessduel.client;

import com.chessduel.network.CoinResultPacket;
import com.chessduel.network.GameStatePacket;
import com.chessduel.network.OpenDuelPacket;
import net.minecraft.client.Minecraft;

/** Client-only entry points called from the packet handlers (never loaded on a dedicated server). */
public final class ClientPacketHandler {
    private ClientPacketHandler() {
    }

    public static void openDuel(OpenDuelPacket packet) {
        Minecraft minecraft = Minecraft.getInstance();
        if (minecraft.screen instanceof ChessDuelScreen) {
            return;
        }
        minecraft.setScreen(new ChessDuelScreen(packet));
    }

    public static void coinResult(CoinResultPacket packet) {
        Minecraft minecraft = Minecraft.getInstance();
        if (minecraft.screen instanceof ChessDuelScreen screen) {
            screen.onCoinResult(packet);
        }
    }

    public static void gameState(GameStatePacket packet) {
        Minecraft minecraft = Minecraft.getInstance();
        if (minecraft.screen instanceof ChessDuelScreen screen) {
            screen.onGameState(packet);
        }
    }
}
