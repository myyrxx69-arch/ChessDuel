package com.chessduel.event;

import com.chessduel.duel.DuelManager;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraftforge.common.util.FakePlayer;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.living.LivingAttackEvent;
import net.minecraftforge.event.entity.player.PlayerEvent;
import net.minecraftforge.event.server.ServerStoppingEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;

/** Static event handlers (registered with MinecraftForge.EVENT_BUS.register(ServerEvents.class)). */
public final class ServerEvents {
    private ServerEvents() {
    }

    @SubscribeEvent
    public static void onLivingAttack(LivingAttackEvent event) {
        LivingEntity victim = event.getEntity();
        if (victim.level().isClientSide() || DuelManager.isBypass()) {
            return;
        }
        DamageSource source = event.getSource();

        // Frozen duel mobs and duelling players cannot be hurt from outside (but /kill and the void still work).
        if (DuelManager.isProtected(victim)) {
            if (!source.is(DamageTypeTags.BYPASSES_INVULNERABILITY)) {
                event.setCanceled(true);
            }
            return;
        }

        if (!(victim instanceof Mob mob) || victim.isDeadOrDying()) {
            return;
        }
        if (!(source.getEntity() instanceof ServerPlayer player) || player instanceof FakePlayer || player.isSpectator()) {
            return;
        }
        // Melee or ranged attack of a player on a mob: cancel the damage and start a chess duel.
        event.setCanceled(true);
        DuelManager.tryStart(player, mob);
    }

    @SubscribeEvent
    public static void onServerTick(TickEvent.ServerTickEvent event) {
        if (event.phase == TickEvent.Phase.END) {
            DuelManager.tick();
        }
    }

    @SubscribeEvent
    public static void onPlayerLogout(PlayerEvent.PlayerLoggedOutEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            DuelManager.onPlayerLeave(player);
        }
    }

    @SubscribeEvent
    public static void onServerStopping(ServerStoppingEvent event) {
        DuelManager.abortAll();
    }
}
