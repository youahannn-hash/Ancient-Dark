package com.ancientdark.world;

import com.ancientdark.AncientDark;
import com.mojang.datafixers.util.Pair;
import net.minecraft.core.Registry;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.biome.Climate;
import terrablender.api.ParameterUtils;
import terrablender.api.Region;
import terrablender.api.RegionType;
import terrablender.api.Regions;
import terrablender.api.SurfaceRuleManager;

import java.util.function.Consumer;

public final class ModTerraBlender {
    private ModTerraBlender() {
    }

    public static void register() {
        Regions.register(new Region(new ResourceLocation(AncientDark.MOD_ID, "ordinary_plain"), RegionType.OVERWORLD, 8) {
            @Override
            public void addBiomes(Registry<Biome> registry,
                                  Consumer<Pair<Climate.ParameterPoint, ResourceKey<Biome>>> mapper) {
                this.addBiome(
                        mapper,
                        ParameterUtils.Temperature.NEUTRAL,
                        ParameterUtils.Humidity.NEUTRAL,
                        ParameterUtils.Continentalness.INLAND,
                        ParameterUtils.Erosion.EROSION_1,
                        ParameterUtils.Weirdness.MID_SLICE_NORMAL_ASCENDING,
                        ParameterUtils.Depth.SURFACE,
                        0.0F,
                        ModFeatures.ORDINARY_PLAIN
                );
            }
        });
        SurfaceRuleManager.addSurfaceRules(
                SurfaceRuleManager.RuleCategory.OVERWORLD,
                AncientDark.MOD_ID,
                ModSurfaceRules.makeRules()
        );
    }
}
