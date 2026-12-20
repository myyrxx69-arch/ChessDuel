package com.chessduel.network;

import com.chessduel.duel.DuelManager;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.server.level.ServerPlayer;
import net.minecraftforge.event.network.CustomPayloadEvent;

/** Client -> server: the player moves a piece. promotion = piece type (2..5) or 0. */
public record MovePacket(int from, int to, int promotion) {

    public static void encode(MovePacket packet, FriendlyByteBuf buf) {
        buf.writeVarInt(packet.from);
        buf.writeVarInt(packet.to);
        buf.writeVarInt(packet.promotion);
    }

    public static MovePacket decode(FriendlyByteBuf buf) {
        return new MovePacket(buf.readVarInt(), buf.readVarInt(), buf.readVarInt());
    }

    public static void handle(MovePacket packet, CustomPayloadEvent.Context context) {
        ServerPlayer sender = context.getSender();
        if (sender != null) {
            DuelManager.onMove(sender, packet.from, packet.to, packet.promotion);
        }
    }
}
