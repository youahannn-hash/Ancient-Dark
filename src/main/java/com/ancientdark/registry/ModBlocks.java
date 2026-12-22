package com.ancientdark.registry;

import com.ancientdark.block.PlainPlantBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.GrassBlock;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.material.PushReaction;
import net.minecraftforge.registries.RegistryObject;

public final class ModBlocks {
    public static final RegistryObject<GrassBlock> PLAIN_GRASS_BLOCK = ModRegistries.BLOCKS.register(
            "plain_grass_block", () -> new GrassBlock(BlockBehaviour.Properties.copy(Blocks.GRASS_BLOCK)));
    public static final RegistryObject<Block> PLAIN_SOIL = ModRegistries.BLOCKS.register(
            "plain_soil", () -> new Block(BlockBehaviour.Properties.copy(Blocks.DIRT)));

    public static final RegistryObject<PlainPlantBlock> FEATHER_GRASS = plant("feather_grass");
    public static final RegistryObject<PlainPlantBlock> BLUE_SEDGE = plant("blue_sedge");
    public static final RegistryObject<PlainPlantBlock> GOLDEN_FESCUE = plant("golden_fescue");
    public static final RegistryObject<PlainPlantBlock> CRIMSON_CLOVER = plant("crimson_clover");

    private ModBlocks() {
    }

    private static RegistryObject<PlainPlantBlock> plant(String name) {
        return ModRegistries.BLOCKS.register(name, () -> new PlainPlantBlock(BlockBehaviour.Properties.of()
                .mapColor(MapColor.PLANT)
                .replaceable()
                .noCollission()
                .instabreak()
                .sound(SoundType.GRASS)
                .offsetType(BlockBehaviour.OffsetType.XZ)
                .pushReaction(PushReaction.DESTROY)
                .noOcclusion()));
    }

    public static void init() {
    }
}
