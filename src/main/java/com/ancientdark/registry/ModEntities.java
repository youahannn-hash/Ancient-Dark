package com.ancientdark.registry;

import com.ancientdark.AncientDark;
import com.ancientdark.entity.UndeadKnightEntity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

public final class ModEntities {
    public static final DeferredRegister<EntityType<?>> ENTITY_TYPES =
            DeferredRegister.create(ForgeRegistries.ENTITY_TYPES, AncientDark.MOD_ID);

    public static final RegistryObject<EntityType<UndeadKnightEntity>> UNDEAD_KNIGHT =
            ENTITY_TYPES.register("undead_knight", () -> EntityType.Builder
                    .of(UndeadKnightEntity::new, MobCategory.MONSTER)
                    .sized(0.8F, 2.05F)
                    .clientTrackingRange(8)
                    .build(AncientDark.MOD_ID + ":undead_knight"));

    private ModEntities() {
    }
}
