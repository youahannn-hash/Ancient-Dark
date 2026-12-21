package com.ancientdark.registry;

import com.ancientdark.AncientDark;
import net.minecraft.world.item.Item;
import net.minecraftforge.common.ForgeSpawnEggItem;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

public final class ModItems {
    public static final DeferredRegister<Item> ITEMS =
            DeferredRegister.create(ForgeRegistries.ITEMS, AncientDark.MOD_ID);

    public static final RegistryObject<Item> UNDEAD_KNIGHT_SPAWN_EGG =
            ITEMS.register("undead_knight_spawn_egg",
                    () -> new ForgeSpawnEggItem(ModEntities.UNDEAD_KNIGHT, 0x1B2428, 0x79E7C0, new Item.Properties()));

    private ModItems() {
    }
}
