package com.chessduel.duel;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobCategory;

import java.util.Set;

/** Maps a mob to a chess AI strength level (1 = Novice ... 4 = Grandmaster). */
public final class DuelDifficulty {
    private static final Set<String> LEVEL_4 = Set.of(
            "warden", "wither", "ender_dragon", "elder_guardian");

    private static final Set<String> LEVEL_3 = Set.of(
            "enderman", "witch", "ravager", "piglin_brute", "blaze", "guardian", "evoker", "vindicator",
            "wither_skeleton", "shulker", "hoglin", "zoglin", "pillager", "illusioner", "breeze");

    private static final Set<String> LEVEL_2 = Set.of(
            "zombie", "skeleton", "spider", "creeper", "cave_spider", "husk", "stray", "drowned", "slime",
            "zombie_villager", "silverfish", "phantom", "zombified_piglin", "piglin", "magma_cube");

    private static final Set<String> LEVEL_1 = Set.of(
            "sheep", "cow", "chicken", "pig", "villager", "rabbit", "horse", "donkey", "mooshroom", "cat",
            "wandering_trader", "bat", "squid", "cod", "salmon", "turtle", "llama", "fox", "goat");

    private DuelDifficulty() {
    }

    public static int levelFor(Mob mob) {
        String id = BuiltInRegistries.ENTITY_TYPE.getKey(mob.getType()).getPath();
        if (LEVEL_4.contains(id)) return 4;
        if (LEVEL_3.contains(id)) return 3;
        if (LEVEL_2.contains(id)) return 2;
        if (LEVEL_1.contains(id)) return 1;
        double maxHealth = mob.getMaxHealth();
        if (maxHealth >= 100.0D) return 4;
        if (maxHealth >= 40.0D) return 3;
        MobCategory category = mob.getType().getCategory();
        if (category == MobCategory.MONSTER) {
            return maxHealth >= 30.0D ? 3 : 2;
        }
        if (category.isFriendly()) {
            return 1;
        }
        return 2;
    }
}
