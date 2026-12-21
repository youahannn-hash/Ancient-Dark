package com.ancientdark.client.model;

import com.ancientdark.AncientDark;
import com.ancientdark.entity.UndeadKnightEntity;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.model.EntityModel;
import net.minecraft.client.model.geom.ModelLayerLocation;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.model.geom.PartPose;
import net.minecraft.client.model.geom.builders.CubeDeformation;
import net.minecraft.client.model.geom.builders.CubeListBuilder;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.geom.builders.MeshDefinition;
import net.minecraft.client.model.geom.builders.PartDefinition;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;

public class UndeadKnightModel extends EntityModel<UndeadKnightEntity> {
    public static final ModelLayerLocation LAYER_LOCATION =
            new ModelLayerLocation(new ResourceLocation(AncientDark.MOD_ID, "undead_knight"), "main");

    private final ModelPart body;
    private final ModelPart head;
    private final ModelPart right_arm;
    private final ModelPart sword;
    private final ModelPart left_arm;
    private final ModelPart shield;
    private final ModelPart cape;
    private final ModelPart right_leg;
    private final ModelPart left_leg;

    public UndeadKnightModel(ModelPart root) {
        this.body = root.getChild("body");
        this.head = this.body.getChild("head");
        this.right_arm = this.body.getChild("right_arm");
        this.sword = this.right_arm.getChild("sword");
        this.left_arm = this.body.getChild("left_arm");
        this.shield = this.left_arm.getChild("shield");
        this.cape = this.body.getChild("cape");
        this.right_leg = this.body.getChild("right_leg");
        this.left_leg = this.body.getChild("left_leg");
    }

    public static LayerDefinition createBodyLayer() {
        MeshDefinition meshdefinition = new MeshDefinition();
        PartDefinition partdefinition = meshdefinition.getRoot();

        PartDefinition body = partdefinition.addOrReplaceChild("body", CubeListBuilder.create()
                .texOffs(1, 1).addBox(-5.0F, -12.0F, -3.0F, 10.0F, 12.0F, 6.0F, new CubeDeformation(0.0F))
                .texOffs(86, 35).addBox(-4.0F, -12.0F, -4.0F, 8.0F, 8.0F, 1.0F, new CubeDeformation(0.0F))
                .texOffs(82, 20).addBox(-6.0F, -2.0F, -4.0F, 12.0F, 2.0F, 8.0F, new CubeDeformation(0.0F))
                .texOffs(1, 55).addBox(-3.0F, 0.0F, -4.0F, 6.0F, 4.0F, 1.0F, new CubeDeformation(0.0F))
                .texOffs(56, 55).addBox(0.0F, 4.0F, -4.0F, 2.0F, 4.0F, 1.0F, new CubeDeformation(0.0F))
                .texOffs(47, 35).addBox(5.0F, 0.0F, -3.0F, 1.0F, 4.0F, 6.0F, new CubeDeformation(0.0F))
                .texOffs(62, 35).addBox(-6.0F, 0.0F, -3.0F, 1.0F, 4.0F, 6.0F, new CubeDeformation(0.0F)),
                PartPose.offset(0.0F, 12.0F, 0.0F));

        PartDefinition head = body.addOrReplaceChild("head", CubeListBuilder.create()
                .texOffs(43, 1).addBox(-4.0F, -8.0F, -4.0F, 8.0F, 8.0F, 8.0F, new CubeDeformation(0.0F))
                .texOffs(18, 20).addBox(-5.0F, -9.0F, -5.0F, 10.0F, 2.0F, 10.0F, new CubeDeformation(0.0F))
                .texOffs(19, 61).addBox(-5.0F, -7.0F, -5.0F, 10.0F, 2.0F, 1.0F, new CubeDeformation(0.0F))
                .texOffs(105, 35).addBox(4.0F, -6.0F, -4.0F, 1.0F, 5.0F, 4.0F, new CubeDeformation(0.0F))
                .texOffs(116, 35).addBox(-5.0F, -6.0F, -4.0F, 1.0F, 5.0F, 4.0F, new CubeDeformation(0.0F))
                .texOffs(33, 46).addBox(-1.0F, -7.0F, -5.0F, 2.0F, 6.0F, 1.0F, new CubeDeformation(0.0F))
                .texOffs(63, 55).addBox(-3.0F, -1.0F, -5.0F, 6.0F, 2.0F, 2.0F, new CubeDeformation(0.0F))
                .texOffs(38, 55).addBox(-1.0F, -12.0F, -4.0F, 2.0F, 3.0F, 2.0F, new CubeDeformation(0.0F))
                .texOffs(113, 55).addBox(2.0F, -11.0F, -4.0F, 2.0F, 2.0F, 2.0F, new CubeDeformation(0.0F))
                .texOffs(1, 61).addBox(-4.0F, -11.0F, -4.0F, 2.0F, 2.0F, 2.0F, new CubeDeformation(0.0F))
                .texOffs(87, 46).addBox(5.0F, -11.0F, -3.0F, 2.0F, 4.0F, 2.0F, new CubeDeformation(0.0F))
                .texOffs(96, 46).addBox(-7.0F, -11.0F, -3.0F, 2.0F, 4.0F, 2.0F, new CubeDeformation(0.0F)),
                PartPose.offset(0.0F, -12.0F, 0.0F));

        PartDefinition right_arm = body.addOrReplaceChild("right_arm", CubeListBuilder.create()
                .texOffs(110, 1).addBox(-2.0F, 0.0F, -2.0F, 4.0F, 10.0F, 4.0F, new CubeDeformation(0.0F))
                .texOffs(1, 35).addBox(-2.0F, -2.0F, -3.0F, 5.0F, 4.0F, 6.0F, new CubeDeformation(0.0F)),
                PartPose.offset(6.0F, -10.0F, 0.0F));

        PartDefinition sword = right_arm.addOrReplaceChild("sword", CubeListBuilder.create()
                .texOffs(40, 46).addBox(0.0F, -2.0F, -1.0F, 1.0F, 5.0F, 2.0F, new CubeDeformation(0.0F))
                .texOffs(47, 46).addBox(-2.0F, -4.0F, -2.0F, 6.0F, 2.0F, 4.0F, new CubeDeformation(0.0F))
                .texOffs(34, 1).addBox(0.0F, -19.0F, -1.0F, 2.0F, 15.0F, 2.0F, new CubeDeformation(0.0F))
                .texOffs(10, 61).addBox(0.0F, 3.0F, -1.0F, 2.0F, 2.0F, 2.0F, new CubeDeformation(0.0F)),
                PartPose.offset(2.0F, 8.0F, 0.0F));

        PartDefinition left_arm = body.addOrReplaceChild("left_arm", CubeListBuilder.create()
                .texOffs(1, 20).addBox(-2.0F, 0.0F, -2.0F, 4.0F, 10.0F, 4.0F, new CubeDeformation(0.0F))
                .texOffs(24, 35).addBox(-3.0F, -2.0F, -3.0F, 5.0F, 4.0F, 6.0F, new CubeDeformation(0.0F)),
                PartPose.offset(-6.0F, -10.0F, 0.0F));

        PartDefinition shield = left_arm.addOrReplaceChild("shield", CubeListBuilder.create()
                .texOffs(68, 46).addBox(-4.0F, -8.0F, -5.0F, 7.0F, 4.0F, 2.0F, new CubeDeformation(0.0F))
                .texOffs(1, 46).addBox(-5.0F, -4.0F, -5.0F, 9.0F, 6.0F, 2.0F, new CubeDeformation(0.0F))
                .texOffs(105, 46).addBox(-4.0F, 2.0F, -5.0F, 7.0F, 3.0F, 2.0F, new CubeDeformation(0.0F))
                .texOffs(80, 55).addBox(-2.0F, 5.0F, -5.0F, 3.0F, 2.0F, 2.0F, new CubeDeformation(0.0F)),
                PartPose.offset(0.0F, 8.0F, 0.0F));

        PartDefinition cape = body.addOrReplaceChild("cape", CubeListBuilder.create()
                .texOffs(59, 20).addBox(-5.0F, 0.0F, 0.0F, 10.0F, 10.0F, 1.0F, new CubeDeformation(0.0F))
                .texOffs(24, 46).addBox(2.0F, 10.0F, 0.0F, 3.0F, 6.0F, 1.0F, new CubeDeformation(0.0F))
                .texOffs(47, 55).addBox(-1.0F, 10.0F, 0.0F, 3.0F, 4.0F, 1.0F, new CubeDeformation(0.0F))
                .texOffs(77, 35).addBox(-4.0F, 10.0F, 0.0F, 3.0F, 9.0F, 1.0F, new CubeDeformation(0.0F)),
                PartPose.offset(0.0F, -12.0F, 3.0F));

        PartDefinition right_leg = body.addOrReplaceChild("right_leg", CubeListBuilder.create()
                .texOffs(76, 1).addBox(-2.0F, 0.0F, -2.0F, 4.0F, 12.0F, 4.0F, new CubeDeformation(0.0F))
                .texOffs(91, 55).addBox(-2.0F, 4.0F, -3.0F, 4.0F, 3.0F, 1.0F, new CubeDeformation(0.0F))
                .texOffs(16, 55).addBox(-2.0F, 8.0F, -3.0F, 4.0F, 4.0F, 1.0F, new CubeDeformation(0.0F)),
                PartPose.offset(2.0F, 0.0F, 0.0F));

        PartDefinition left_leg = body.addOrReplaceChild("left_leg", CubeListBuilder.create()
                .texOffs(93, 1).addBox(-2.0F, 0.0F, -2.0F, 4.0F, 12.0F, 4.0F, new CubeDeformation(0.0F))
                .texOffs(102, 55).addBox(-2.0F, 4.0F, -3.0F, 4.0F, 3.0F, 1.0F, new CubeDeformation(0.0F))
                .texOffs(27, 55).addBox(-2.0F, 8.0F, -3.0F, 4.0F, 4.0F, 1.0F, new CubeDeformation(0.0F)),
                PartPose.offset(-2.0F, 0.0F, 0.0F));

        return LayerDefinition.create(meshdefinition, 128, 128);
    }

    @Override
    public void setupAnim(UndeadKnightEntity entity, float limbSwing, float limbSwingAmount,
                          float ageInTicks, float netHeadYaw, float headPitch) {
        float walk = Mth.cos(limbSwing * 0.6662F) * 1.25F * limbSwingAmount;
        this.right_leg.xRot = walk;
        this.left_leg.xRot = -walk;

        float attack = Mth.sin(entity.getAttackAnim(0.0F) * (float) Math.PI);
        this.right_arm.xRot = 0.10F * Mth.cos(ageInTicks * 0.1F) - attack * 1.45F;
        this.left_arm.xRot = -0.28F - walk * 0.22F;
        this.sword.xRot = attack * 0.55F;
        this.shield.xRot = -0.05F + attack * 0.15F;
        this.cape.xRot = 0.10F + Mth.cos(ageInTicks * 0.12F) * 0.035F + limbSwingAmount * 0.12F;

        this.head.yRot = netHeadYaw * (float) (Math.PI / 180.0);
        this.head.xRot = headPitch * (float) (Math.PI / 180.0);
    }

    @Override
    public void renderToBuffer(PoseStack poseStack, VertexConsumer vertexConsumer, int packedLight,
                               int packedOverlay, float red, float green, float blue, float alpha) {
        this.body.render(poseStack, vertexConsumer, packedLight, packedOverlay, red, green, blue, alpha);
    }
}
