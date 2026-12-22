package com.ancientdark.client;

import com.ancientdark.AncientDark;
import com.ancientdark.client.model.UndeadKnightModel;
import com.ancientdark.registry.ModBlocks;
import com.ancientdark.registry.ModEntities;
import com.ancientdark.registry.ModWoods;
import com.ancientdark.registry.WoodSet;
import net.minecraft.client.renderer.ItemBlockRenderTypes;
import net.minecraft.client.renderer.RenderType;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.EntityRenderersEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.event.lifecycle.FMLClientSetupEvent;

@Mod.EventBusSubscriber(modid = AncientDark.MOD_ID, bus = Mod.EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
public final class ClientEvents {
    private ClientEvents() {
    }

    @SubscribeEvent
    public static void registerLayers(EntityRenderersEvent.RegisterLayerDefinitions event) {
        event.registerLayerDefinition(UndeadKnightModel.LAYER_LOCATION, UndeadKnightModel::createBodyLayer);
    }

    @SubscribeEvent
    public static void registerRenderers(EntityRenderersEvent.RegisterRenderers event) {
        event.registerEntityRenderer(ModEntities.UNDEAD_KNIGHT.get(), UndeadKnightRenderer::new);
    }

    @SubscribeEvent
    public static void clientSetup(FMLClientSetupEvent event) {
        event.enqueueWork(() -> {
            ItemBlockRenderTypes.setRenderLayer(ModBlocks.FEATHER_GRASS.get(), RenderType.cutout());
            ItemBlockRenderTypes.setRenderLayer(ModBlocks.BLUE_SEDGE.get(), RenderType.cutout());
            ItemBlockRenderTypes.setRenderLayer(ModBlocks.GOLDEN_FESCUE.get(), RenderType.cutout());
            ItemBlockRenderTypes.setRenderLayer(ModBlocks.CRIMSON_CLOVER.get(), RenderType.cutout());
            for (WoodSet wood : ModWoods.ALL) {
                ItemBlockRenderTypes.setRenderLayer(wood.leaves.get(), RenderType.cutoutMipped());
                ItemBlockRenderTypes.setRenderLayer(wood.sapling.get(), RenderType.cutout());
                ItemBlockRenderTypes.setRenderLayer(wood.door.get(), RenderType.cutout());
                ItemBlockRenderTypes.setRenderLayer(wood.trapdoor.get(), RenderType.cutout());
            }
        });
    }
}
