package com.chessduel.network;

import com.chessduel.duel.DuelManager;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.server.level.ServerPlayer;
import net.minecraftforge.event.network.CustomPayloadEvent;

/** Client -> server: the player picked a side of the coin. */
public record CoinChoicePacket(boolean heads) {

    public static void encode(CoinChoicePacket packet, FriendlyByteBuf buf) {
        buf.writeBoolean(packet.heads);
    }

    public static CoinChoicePacket decode(FriendlyByteBuf buf) {
        return new CoinChoicePacket(buf.readBoolean());
    }

    public static void handle(CoinChoicePacket packet, CustomPayloadEvent.Context context) {
        ServerPlayer sender = context.getSender();
        if (sender != null) {
            DuelManager.onCoinChoice(sender, packet.heads);
        }
    }
}
