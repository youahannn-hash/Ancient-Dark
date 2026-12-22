package com.ancientdark.world;

import com.ancientdark.AncientDark;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.levelgen.feature.ConfiguredFeature;

public final class ModFeatures {
    public static final ResourceKey<Biome> ORDINARY_PLAIN =
            ResourceKey.create(Registries.BIOME, new ResourceLocation(AncientDark.MOD_ID, "ordinary_plain"));

    public static final ResourceKey<ConfiguredFeature<?, ?>> YEW_TREE = tree("yew_tree");
    public static final ResourceKey<ConfiguredFeature<?, ?>> YEW_TREE_OLD = tree("yew_tree_old");
    public static final ResourceKey<ConfiguredFeature<?, ?>> POPLAR_TREE = tree("poplar_tree");
    public static final ResourceKey<ConfiguredFeature<?, ?>> POPLAR_TREE_TALL = tree("poplar_tree_tall");
    public static final ResourceKey<ConfiguredFeature<?, ?>> ALDER_TREE = tree("alder_tree");
    public static final ResourceKey<ConfiguredFeature<?, ?>> ALDER_TREE_WIDE = tree("alder_tree_wide");
    public static final ResourceKey<ConfiguredFeature<?, ?>> ROWAN_TREE = tree("rowan_tree");
    public static final ResourceKey<ConfiguredFeature<?, ?>> ROWAN_TREE_OLD = tree("rowan_tree_old");

    private ModFeatures() {
    }

    private static ResourceKey<ConfiguredFeature<?, ?>> tree(String id) {
        return ResourceKey.create(Registries.CONFIGURED_FEATURE, new ResourceLocation(AncientDark.MOD_ID, id));
    }
}
