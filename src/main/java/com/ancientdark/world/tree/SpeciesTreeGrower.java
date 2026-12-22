package com.ancientdark.world.tree;

import net.minecraft.resources.ResourceKey;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.grower.AbstractTreeGrower;
import net.minecraft.world.level.levelgen.feature.ConfiguredFeature;

public final class SpeciesTreeGrower extends AbstractTreeGrower {
    private final ResourceKey<ConfiguredFeature<?, ?>> primary;
    private final ResourceKey<ConfiguredFeature<?, ?>> alternate;

    public SpeciesTreeGrower(ResourceKey<ConfiguredFeature<?, ?>> primary,
                             ResourceKey<ConfiguredFeature<?, ?>> alternate) {
        this.primary = primary;
        this.alternate = alternate;
    }

    @Override
    protected ResourceKey<ConfiguredFeature<?, ?>> getConfiguredFeature(RandomSource random, boolean largeHive) {
        return random.nextFloat() < 0.2F ? alternate : primary;
    }
}
