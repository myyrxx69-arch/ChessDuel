package com.chessduel;

import com.chessduel.event.ServerEvents;
import com.chessduel.network.ModNetwork;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.fml.common.Mod;

@Mod(ChessDuelMod.MOD_ID)
public class ChessDuelMod {
    public static final String MOD_ID = "chessduel";

    public ChessDuelMod() {
        ModNetwork.register();
        MinecraftForge.EVENT_BUS.register(ServerEvents.class);
    }
}
