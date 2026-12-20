package com.chessduel.network;

import com.chessduel.client.ClientPacketHandler;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraftforge.event.network.CustomPayloadEvent;

/**
 * Server -> client: full state of the game.
 * status: 0 = ongoing, 1 = player won, 2 = player lost, 3 = draw, 4 = duel aborted.
 */
public record GameStatePacket(String fen, int lastFrom, int lastTo, int status, String reason, boolean playerWhite,
                              boolean thinking, float mobHealth, float mobMaxHealth) {

    public static void encode(GameStatePacket packet, FriendlyByteBuf buf) {
        buf.writeUtf(packet.fen);
        buf.writeVarInt(packet.lastFrom + 1);
        buf.writeVarInt(packet.lastTo + 1);
        buf.writeVarInt(packet.status);
        buf.writeUtf(packet.reason);
        buf.writeBoolean(packet.playerWhite);
        buf.writeBoolean(packet.thinking);
        buf.writeFloat(packet.mobHealth);
        buf.writeFloat(packet.mobMaxHealth);
    }

    public static GameStatePacket decode(FriendlyByteBuf buf) {
        return new GameStatePacket(buf.readUtf(), buf.readVarInt() - 1, buf.readVarInt() - 1, buf.readVarInt(),
                buf.readUtf(), buf.readBoolean(), buf.readBoolean(), buf.readFloat(), buf.readFloat());
    }

    public static void handle(GameStatePacket packet, CustomPayloadEvent.Context context) {
        ClientPacketHandler.gameState(packet);
    }
}
