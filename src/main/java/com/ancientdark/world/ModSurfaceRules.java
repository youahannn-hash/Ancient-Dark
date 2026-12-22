package com.ancientdark.world;

import com.ancientdark.registry.ModBlocks;
import net.minecraft.world.level.levelgen.SurfaceRules;

public final class ModSurfaceRules {
    private ModSurfaceRules() {
    }

    public static SurfaceRules.RuleSource makeRules() {
        SurfaceRules.RuleSource grass = SurfaceRules.state(ModBlocks.PLAIN_GRASS_BLOCK.get().defaultBlockState());
        SurfaceRules.RuleSource soil = SurfaceRules.state(ModBlocks.PLAIN_SOIL.get().defaultBlockState());

        return SurfaceRules.sequence(
                SurfaceRules.ifTrue(
                        SurfaceRules.abovePreliminarySurface(),
                        SurfaceRules.ifTrue(
                                SurfaceRules.isBiome(ModFeatures.ORDINARY_PLAIN),
                                SurfaceRules.sequence(
                                        SurfaceRules.ifTrue(
                                                SurfaceRules.ON_FLOOR,
                                                SurfaceRules.ifTrue(
                                                        SurfaceRules.waterBlockCheck(-1, 0),
                                                        grass)),
                                        SurfaceRules.ifTrue(SurfaceRules.UNDER_FLOOR, soil)
                                )
                        )
                )
        );
    }
}
