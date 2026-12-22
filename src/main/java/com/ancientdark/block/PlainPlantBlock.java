package com.ancientdark.block;

import com.ancientdark.registry.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.BushBlock;
import net.minecraft.world.level.block.state.BlockState;

public class PlainPlantBlock extends BushBlock {
    public PlainPlantBlock(Properties properties) {
        super(properties);
    }

    @Override
    protected boolean mayPlaceOn(BlockState state, BlockGetter level, BlockPos pos) {
        return state.is(ModBlocks.PLAIN_GRASS_BLOCK.get()) || state.is(ModBlocks.PLAIN_SOIL.get());
    }
}
