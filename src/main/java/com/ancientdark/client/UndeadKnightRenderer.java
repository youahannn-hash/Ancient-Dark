package com.ancientdark.client;

import com.ancientdark.AncientDark;
import com.ancientdark.client.model.UndeadKnightModel;
import com.ancientdark.entity.UndeadKnightEntity;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.resources.ResourceLocation;

public class UndeadKnightRenderer extends MobRenderer<UndeadKnightEntity, UndeadKnightModel> {
    private static final ResourceLocation TEXTURE =
            new ResourceLocation(AncientDark.MOD_ID, "textures/entity/undead_knight.png");

    public UndeadKnightRenderer(EntityRendererProvider.Context context) {
        super(context, new UndeadKnightModel(context.bakeLayer(UndeadKnightModel.LAYER_LOCATION)), 0.55F);
    }

    @Override
    public ResourceLocation getTextureLocation(UndeadKnightEntity entity) {
        return TEXTURE;
    }
}
