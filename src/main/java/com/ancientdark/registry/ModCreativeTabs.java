package com.ancientdark.registry;

import net.minecraft.network.chat.Component;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.registries.RegistryObject;

public final class ModCreativeTabs {
    public static final RegistryObject<CreativeModeTab> MAIN = ModRegistries.TABS.register("main",
            () -> CreativeModeTab.builder()
                    .title(Component.translatable("itemGroup.ancientdark.main"))
                    .icon(() -> new ItemStack(ModBlocks.PLAIN_GRASS_BLOCK.get()))
                    .displayItems((parameters, output) -> ModItems.addCreativeTabItems(output))
                    .build());

    private ModCreativeTabs() {
    }

    public static void init() {
    }
}
