package com.ancientdark;

import com.ancientdark.entity.UndeadKnightEntity;
import com.ancientdark.registry.ModEntities;
import com.ancientdark.registry.ModBlocks;
import com.ancientdark.registry.ModCreativeTabs;
import com.ancientdark.registry.ModItems;
import com.ancientdark.registry.ModRegistries;
import com.ancientdark.registry.ModWoods;
import com.ancientdark.world.ModTerraBlender;
import com.mojang.logging.LogUtils;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.BuildCreativeModeTabContentsEvent;
import net.minecraftforge.event.entity.EntityAttributeCreationEvent;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.fml.event.lifecycle.FMLCommonSetupEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import org.slf4j.Logger;

@Mod(AncientDark.MOD_ID)
public final class AncientDark {
    public static final String MOD_ID = "ancientdark";
    public static final Logger LOGGER = LogUtils.getLogger();

    public AncientDark(FMLJavaModLoadingContext context) {
        IEventBus modBus = context.getModEventBus();
        ModBlocks.init();
        ModItems.init();
        ModWoods.init();
        ModCreativeTabs.init();
        ModRegistries.BLOCKS.register(modBus);
        ModRegistries.ITEMS.register(modBus);
        ModRegistries.TABS.register(modBus);
        ModEntities.ENTITY_TYPES.register(modBus);
        modBus.addListener(this::commonSetup);
        modBus.addListener(this::addCreativeTabItems);
        modBus.addListener(this::registerAttributes);
        MinecraftForge.EVENT_BUS.register(this);
    }

    private void commonSetup(final FMLCommonSetupEvent event) {
        event.enqueueWork(ModTerraBlender::register);
    }

    private void addCreativeTabItems(BuildCreativeModeTabContentsEvent event) {
        if (event.getTabKey() == CreativeModeTabs.SPAWN_EGGS) {
            event.accept(ModItems.UNDEAD_KNIGHT_SPAWN_EGG);
        }
    }

    private void registerAttributes(EntityAttributeCreationEvent event) {
        event.put(ModEntities.UNDEAD_KNIGHT.get(), UndeadKnightEntity.createAttributes().build());
    }
}
