package com.chessduel.network;

import com.chessduel.client.ClientPacketHandler;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraftforge.event.network.CustomPayloadEvent;

/** Server -> client: open the chess duel screen. */
public record OpenDuelPacket(int mobId, String mobName, String mobTypeKey, float health, float maxHealth, int level) {

    public static void encode(OpenDuelPacket packet, FriendlyByteBuf buf) {
        buf.writeVarInt(packet.mobId);
        buf.writeUtf(packet.mobName);
        buf.writeUtf(packet.mobTypeKey);
        buf.writeFloat(packet.health);
        buf.writeFloat(packet.maxHealth);
        buf.writeVarInt(packet.level);
    }

    public static OpenDuelPacket decode(FriendlyByteBuf buf) {
        return new OpenDuelPacket(buf.readVarInt(), buf.readUtf(), buf.readUtf(), buf.readFloat(), buf.readFloat(),
                buf.readVarInt());
    }

    public static void handle(OpenDuelPacket packet, CustomPayloadEvent.Context context) {
        ClientPacketHandler.openDuel(packet);
    }
}
