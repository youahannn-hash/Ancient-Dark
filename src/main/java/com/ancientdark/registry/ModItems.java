package com.ancientdark.registry;

import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.block.Block;
import net.minecraftforge.common.ForgeSpawnEggItem;
import net.minecraftforge.registries.RegistryObject;

public final class ModItems {
    public static final RegistryObject<Item> UNDEAD_KNIGHT_SPAWN_EGG =
            ModRegistries.ITEMS.register("undead_knight_spawn_egg",
                    () -> new ForgeSpawnEggItem(ModEntities.UNDEAD_KNIGHT, 0x1B2428, 0x79E7C0, new Item.Properties()));

    public static final RegistryObject<Item> PLAIN_GRASS_BLOCK = blockItem("plain_grass_block", ModBlocks.PLAIN_GRASS_BLOCK);
    public static final RegistryObject<Item> PLAIN_SOIL = blockItem("plain_soil", ModBlocks.PLAIN_SOIL);
    public static final RegistryObject<Item> FEATHER_GRASS = blockItem("feather_grass", ModBlocks.FEATHER_GRASS);
    public static final RegistryObject<Item> BLUE_SEDGE = blockItem("blue_sedge", ModBlocks.BLUE_SEDGE);
    public static final RegistryObject<Item> GOLDEN_FESCUE = blockItem("golden_fescue", ModBlocks.GOLDEN_FESCUE);
    public static final RegistryObject<Item> CRIMSON_CLOVER = blockItem("crimson_clover", ModBlocks.CRIMSON_CLOVER);

    private ModItems() {
    }

    private static RegistryObject<Item> blockItem(String id, RegistryObject<? extends Block> block) {
        return ModRegistries.ITEMS.register(id, () -> new BlockItem(block.get(), new Item.Properties()));
    }

    public static void init() {
    }

    public static void addCreativeTabItems(CreativeModeTab.Output output) {
        output.accept(UNDEAD_KNIGHT_SPAWN_EGG.get());
        output.accept(PLAIN_GRASS_BLOCK.get());
        output.accept(PLAIN_SOIL.get());
        output.accept(FEATHER_GRASS.get());
        output.accept(BLUE_SEDGE.get());
        output.accept(GOLDEN_FESCUE.get());
        output.accept(CRIMSON_CLOVER.get());
        for (WoodSet wood : ModWoods.ALL) {
            for (RegistryObject<Item> item : wood.items) {
                output.accept(item.get());
            }
        }
    }
}
