package com.atmheadstart;

import java.util.List;

import net.neoforged.neoforge.common.ModConfigSpec;

/** Everything is in config/atm_headstart-common.toml; the defaults aim at "less grind" without skipping the pack. */
public final class HeadStartConfig {
    private static final ModConfigSpec.Builder BUILDER = new ModConfigSpec.Builder();

    static {
        BUILDER.comment("Starter kit, given once per player per world on their first join.").push("starterKit");
    }

    public static final ModConfigSpec.BooleanValue GIVE_KIT = BUILDER
            .comment("Give the starter kit on a player's first join in a world.")
            .define("enabled", true);

    public static final ModConfigSpec.ConfigValue<List<? extends String>> KIT_ITEMS = BUILDER
            .comment("Items in the kit, as \"namespace:item count\". Items from mods that are not installed are skipped.")
            .defineListAllowEmpty("items", List.of(
                    "minecraft:iron_pickaxe 1",
                    "minecraft:iron_axe 1",
                    "minecraft:iron_shovel 1",
                    "minecraft:iron_sword 1",
                    "minecraft:iron_hoe 1",
                    "minecraft:shield 1",
                    "minecraft:iron_helmet 1",
                    "minecraft:iron_chestplate 1",
                    "minecraft:iron_leggings 1",
                    "minecraft:iron_boots 1",
                    "minecraft:cooked_beef 32",
                    "minecraft:golden_carrot 16",
                    "minecraft:bread 16",
                    "minecraft:wheat_seeds 16",
                    "minecraft:carrot 8",
                    "minecraft:potato 8",
                    "minecraft:water_bucket 1",
                    "minecraft:oak_log 64",
                    "minecraft:cobblestone 64",
                    "minecraft:torch 64",
                    "minecraft:coal 32",
                    "minecraft:iron_ingot 16",
                    "minecraft:crafting_table 1",
                    "minecraft:furnace 2",
                    "minecraft:chest 2",
                    "minecraft:white_bed 1",
                    "minecraft:diamond 3",
                    "sophisticatedbackpacks:backpack 1"
            ), () -> "minecraft:stone 1", HeadStartConfig::isKitEntry);

    static {
        BUILDER.pop();
        BUILDER.comment("Boosts that last for each player's first in-game days.").push("earlyGame");
    }

    public static final ModConfigSpec.DoubleValue EARLY_GAME_DAYS = BUILDER
            .comment("How many in-game days of a player's own play time the boosts last (one day = 20 minutes). 0 = forever.")
            .defineInRange("days", 10.0, 0.0, 10000.0);

    public static final ModConfigSpec.DoubleValue MINING_SPEED = BUILDER
            .comment("Mining speed multiplier during the early game (1.0 = normal).")
            .defineInRange("miningSpeedMultiplier", 1.5, 1.0, 10.0);

    public static final ModConfigSpec.DoubleValue ORE_BONUS_CHANCE = BUILDER
            .comment("Chance that a mined ore (anything tagged c:ores) drops its loot twice.")
            .defineInRange("oreDoubleDropChance", 0.5, 0.0, 1.0);

    public static final ModConfigSpec.DoubleValue ANIMAL_FOOD_BONUS_CHANCE = BUILDER
            .comment("Chance that an animal you kill drops its food twice.")
            .defineInRange("animalFoodDoubleDropChance", 0.5, 0.0, 1.0);

    public static final ModConfigSpec.IntValue HUNGER_REGEN_SECONDS = BUILDER
            .comment("Every this many seconds, restore half a hunger shank when not full. 0 = off.")
            .defineInRange("hungerRegenSeconds", 45, 0, 3600);

    static {
        BUILDER.pop();
        BUILDER.comment("Crop growth, for the whole world.").push("crops");
    }

    public static final ModConfigSpec.DoubleValue CROP_BONUS_CHANCE = BUILDER
            .comment("Chance that a crop growing a stage grows one extra stage (wheat, carrots, potatoes, beetroot and modded crops built the same way).")
            .defineInRange("extraGrowthChance", 0.5, 0.0, 1.0);

    public static final ModConfigSpec.BooleanValue CROPS_EARLY_GAME_ONLY = BUILDER
            .comment("Only boost crops during the world's first early-game days (same length as earlyGame.days). false = always.")
            .define("onlyDuringEarlyGame", false);

    static {
        BUILDER.pop();
    }

    public static final ModConfigSpec SPEC = BUILDER.build();

    private HeadStartConfig() {
    }

    private static boolean isKitEntry(Object o) {
        return o instanceof String s && s.trim().matches("[a-z0-9_.-]+:[a-z0-9_./-]+( +[0-9]+)?");
    }
}
