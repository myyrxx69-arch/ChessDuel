package com.chessduel.network;

import com.chessduel.duel.DuelManager;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.server.level.ServerPlayer;
import net.minecraftforge.event.network.CustomPayloadEvent;

/** Client -> server: the player resigns (counts as a defeat). */
public record ResignPacket() {

    public static void encode(ResignPacket packet, FriendlyByteBuf buf) {
    }

    public static ResignPacket decode(FriendlyByteBuf buf) {
        return new ResignPacket();
    }

    public static void handle(ResignPacket packet, CustomPayloadEvent.Context context) {
        ServerPlayer sender = context.getSender();
        if (sender != null) {
            DuelManager.onResign(sender);
        }
    }
}
