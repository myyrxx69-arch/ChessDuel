package com.chessduel.network;

import com.chessduel.ChessDuelMod;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraftforge.network.ChannelBuilder;
import net.minecraftforge.network.NetworkDirection;
import net.minecraftforge.network.PacketDistributor;
import net.minecraftforge.network.SimpleChannel;

public final class ModNetwork {
    public static final SimpleChannel CHANNEL = ChannelBuilder
            .named(ResourceLocation.fromNamespaceAndPath(ChessDuelMod.MOD_ID, "main"))
            .networkProtocolVersion(1)
            .simpleChannel();

    private ModNetwork() {
    }

    public static void register() {
        CHANNEL.messageBuilder(OpenDuelPacket.class, NetworkDirection.PLAY_TO_CLIENT)
                .encoder(OpenDuelPacket::encode)
                .decoder(OpenDuelPacket::decode)
                .consumerMainThread(OpenDuelPacket::handle)
                .add();
        CHANNEL.messageBuilder(CoinResultPacket.class, NetworkDirection.PLAY_TO_CLIENT)
                .encoder(CoinResultPacket::encode)
                .decoder(CoinResultPacket::decode)
                .consumerMainThread(CoinResultPacket::handle)
                .add();
        CHANNEL.messageBuilder(GameStatePacket.class, NetworkDirection.PLAY_TO_CLIENT)
                .encoder(GameStatePacket::encode)
                .decoder(GameStatePacket::decode)
                .consumerMainThread(GameStatePacket::handle)
                .add();
        CHANNEL.messageBuilder(CoinChoicePacket.class, NetworkDirection.PLAY_TO_SERVER)
                .encoder(CoinChoicePacket::encode)
                .decoder(CoinChoicePacket::decode)
                .consumerMainThread(CoinChoicePacket::handle)
                .add();
        CHANNEL.messageBuilder(MovePacket.class, NetworkDirection.PLAY_TO_SERVER)
                .encoder(MovePacket::encode)
                .decoder(MovePacket::decode)
                .consumerMainThread(MovePacket::handle)
                .add();
        CHANNEL.messageBuilder(ResignPacket.class, NetworkDirection.PLAY_TO_SERVER)
                .encoder(ResignPacket::encode)
                .decoder(ResignPacket::decode)
                .consumerMainThread(ResignPacket::handle)
                .add();
    }

    public static void sendToServer(Object message) {
        CHANNEL.send(message, PacketDistributor.SERVER.noArg());
    }

    public static void sendToPlayer(ServerPlayer player, Object message) {
        CHANNEL.send(message, PacketDistributor.PLAYER.with(player));
    }
}
