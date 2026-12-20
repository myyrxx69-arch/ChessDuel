package com.chessduel.network;

import com.chessduel.client.ClientPacketHandler;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraftforge.event.network.CustomPayloadEvent;

/** Server -> client: result of the coin toss. */
public record CoinResultPacket(boolean heads, boolean playerWhite) {

    public static void encode(CoinResultPacket packet, FriendlyByteBuf buf) {
        buf.writeBoolean(packet.heads);
        buf.writeBoolean(packet.playerWhite);
    }

    public static CoinResultPacket decode(FriendlyByteBuf buf) {
        return new CoinResultPacket(buf.readBoolean(), buf.readBoolean());
    }

    public static void handle(CoinResultPacket packet, CustomPayloadEvent.Context context) {
        ClientPacketHandler.coinResult(packet);
    }
}
