package com.atmheadstart;

import java.util.ArrayList;
import java.util.List;

import org.slf4j.Logger;

import com.mojang.logging.LogUtils;

import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.component.DataComponents;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.CropBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.common.Mod;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.common.Tags;
import net.neoforged.neoforge.event.entity.living.LivingDropsEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.level.BlockDropsEvent;
import net.neoforged.neoforge.event.level.block.CropGrowEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

@Mod(HeadStart.MODID)
public class HeadStart {
    public static final String MODID = "atm_headstart";
    private static final Logger LOGGER = LogUtils.getLogger();

    private static final long TICKS_PER_DAY = 24000L;
    // Per-player progress, kept in the player's persistent data and copied across deaths.
    private static final String TAG = MODID;
    private static final String KIT_GIVEN = "kitGiven";
    private static final String PLAY_TICKS = "playTicks";
    private static final String ENDED_NOTICE = "endedNotice";

    public HeadStart(IEventBus modEventBus, ModContainer modContainer) {
        modContainer.registerConfig(ModConfig.Type.COMMON, HeadStartConfig.SPEC);
        NeoForge.EVENT_BUS.addListener(this::onLogin);
        NeoForge.EVENT_BUS.addListener(this::onClone);
        NeoForge.EVENT_BUS.addListener(this::onPlayerTick);
        NeoForge.EVENT_BUS.addListener(this::onBreakSpeed);
        NeoForge.EVENT_BUS.addListener(this::onBlockDrops);
        NeoForge.EVENT_BUS.addListener(this::onLivingDrops);
        NeoForge.EVENT_BUS.addListener(this::onCropGrow);
        LOGGER.info("Head Start loaded");
    }

    // ---- per-player state ----

    private static CompoundTag data(Player player) {
        CompoundTag root = player.getPersistentData();
        CompoundTag tag = root.getCompoundOrEmpty(TAG);
        root.put(TAG, tag);
        return tag;
    }

    private static boolean inEarlyGame(Player player) {
        double days = HeadStartConfig.EARLY_GAME_DAYS.get();
        if (days <= 0) {
            return true;
        }
        return data(player).getLongOr(PLAY_TICKS, 0L) < (long) (days * TICKS_PER_DAY);
    }

    private static long ticksLeft(Player player) {
        long total = (long) (HeadStartConfig.EARLY_GAME_DAYS.get() * TICKS_PER_DAY);
        return Math.max(0L, total - data(player).getLongOr(PLAY_TICKS, 0L));
    }

    private static String minutes(long ticks) {
        return (ticks / 1200L) + " minutes";
    }

    // ---- first join: the starter kit ----

    private void onLogin(PlayerEvent.PlayerLoggedInEvent event) {
        if (!(event.getEntity() instanceof ServerPlayer player)) {
            return;
        }
        CompoundTag tag = data(player);
        if (HeadStartConfig.GIVE_KIT.get() && !tag.getBooleanOr(KIT_GIVEN, false)) {
            int given = giveKit(player);
            tag.putBoolean(KIT_GIVEN, true);
            player.sendSystemMessage(Component.literal("Head Start: you received a starter kit (" + given + " stacks).")
                    .withStyle(ChatFormatting.GOLD));
        }
        if (inEarlyGame(player)) {
            String left = HeadStartConfig.EARLY_GAME_DAYS.get() <= 0 ? "for good" : "for another " + minutes(ticksLeft(player)) + " of play";
            player.sendSystemMessage(Component.literal("Head Start is active " + left
                    + ": faster mining, extra ore and animal drops, slow hunger regeneration.").withStyle(ChatFormatting.GREEN));
        }
    }

    private static int giveKit(ServerPlayer player) {
        int given = 0;
        for (String entry : HeadStartConfig.KIT_ITEMS.get()) {
            String[] parts = entry.trim().split(" +");
            Identifier id = Identifier.tryParse(parts[0]);
            if (id == null) {
                continue;
            }
            Item item = BuiltInRegistries.ITEM.getOptional(id).orElse(null);
            if (item == null) {
                LOGGER.info("Head Start: skipping {} (not installed)", parts[0]);
                continue;
            }
            int count = 1;
            if (parts.length > 1) {
                try {
                    count = Math.max(1, Integer.parseInt(parts[1]));
                } catch (NumberFormatException ignored) {
                    count = 1;
                }
            }
            // Split into stacks the item allows, so 64 torches or 32 steaks arrive whole.
            while (count > 0) {
                ItemStack stack = new ItemStack(item);
                int n = Math.min(count, stack.getMaxStackSize());
                stack.setCount(n);
                count -= n;
                if (!player.getInventory().add(stack)) {
                    player.drop(stack, false);
                }
                given++;
            }
        }
        return given;
    }

    private void onClone(PlayerEvent.Clone event) {
        CompoundTag old = event.getOriginal().getPersistentData().getCompoundOrEmpty(TAG);
        event.getEntity().getPersistentData().put(TAG, old.copy());
    }

    // ---- early-game clock and hunger ----

    private void onPlayerTick(PlayerTickEvent.Post event) {
        if (!(event.getEntity() instanceof ServerPlayer player)) {
            return;
        }
        CompoundTag tag = data(player);
        long ticks = tag.getLongOr(PLAY_TICKS, 0L) + 1L;
        tag.putLong(PLAY_TICKS, ticks);

        boolean early = inEarlyGame(player);
        if (!early) {
            if (!tag.getBooleanOr(ENDED_NOTICE, false)) {
                tag.putBoolean(ENDED_NOTICE, true);
                player.sendSystemMessage(Component.literal("Head Start has ended. Good luck!").withStyle(ChatFormatting.GOLD));
            }
            return;
        }
        int every = HeadStartConfig.HUNGER_REGEN_SECONDS.get();
        if (every > 0 && ticks % (every * 20L) == 0L && player.getFoodData().needsFood()) {
            player.getFoodData().eat(1, 0.5F);
        }
    }

    private void onBreakSpeed(PlayerEvent.BreakSpeed event) {
        if (inEarlyGame(event.getEntity())) {
            event.setNewSpeed((float) (event.getNewSpeed() * HeadStartConfig.MINING_SPEED.get()));
        }
    }

    // ---- extra drops ----

    private void onBlockDrops(BlockDropsEvent event) {
        if (!(event.getBreaker() instanceof Player player) || !inEarlyGame(player)) {
            return;
        }
        if (!event.getState().is(Tags.Blocks.ORES)) {
            return;
        }
        if (player.getRandom().nextDouble() >= HeadStartConfig.ORE_BONUS_CHANCE.get()) {
            return;
        }
        duplicate(event.getLevel(), event.getDrops());
    }

    private void onLivingDrops(LivingDropsEvent event) {
        if (!(event.getEntity() instanceof Animal)) {
            return;
        }
        if (!(event.getSource().getEntity() instanceof Player player) || !inEarlyGame(player)) {
            return;
        }
        if (player.getRandom().nextDouble() >= HeadStartConfig.ANIMAL_FOOD_BONUS_CHANCE.get()) {
            return;
        }
        List<ItemEntity> food = new ArrayList<>();
        for (ItemEntity drop : event.getDrops()) {
            if (drop.getItem().has(DataComponents.FOOD)) {
                food.add(drop);
            }
        }
        duplicate(event.getEntity().level(), food, event.getDrops());
    }

    private static void duplicate(Level level, List<ItemEntity> drops) {
        duplicate(level, new ArrayList<>(drops), drops);
    }

    private static void duplicate(Level level, List<ItemEntity> from, java.util.Collection<ItemEntity> into) {
        for (ItemEntity drop : from) {
            ItemEntity copy = new ItemEntity(level, drop.getX(), drop.getY(), drop.getZ(), drop.getItem().copy());
            copy.setDefaultPickUpDelay();
            into.add(copy);
        }
    }

    // ---- crops ----

    private void onCropGrow(CropGrowEvent.Post event) {
        double chance = HeadStartConfig.CROP_BONUS_CHANCE.get();
        if (chance <= 0) {
            return;
        }
        LevelAccessor level = event.getLevel();
        if (level.isClientSide()) {
            return;
        }
        if (HeadStartConfig.CROPS_EARLY_GAME_ONLY.get() && HeadStartConfig.EARLY_GAME_DAYS.get() > 0
                && level.getLevelData().getGameTime() > (long) (HeadStartConfig.EARLY_GAME_DAYS.get() * TICKS_PER_DAY)) {
            return;
        }
        BlockPos pos = event.getPos();
        BlockState now = level.getBlockState(pos);
        if (now.getBlock() instanceof CropBlock crop && !crop.isMaxAge(now) && level.getRandom().nextDouble() < chance) {
            level.setBlock(pos, crop.getStateForAge(crop.getAge(now) + 1), 2);
        }
    }
}
