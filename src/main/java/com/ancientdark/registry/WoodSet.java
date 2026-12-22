package com.ancientdark.registry;

import com.ancientdark.world.tree.SpeciesTreeGrower;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.ButtonBlock;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.FenceBlock;
import net.minecraft.world.level.block.FenceGateBlock;
import net.minecraft.world.level.block.LeavesBlock;
import net.minecraft.world.level.block.PressurePlateBlock;
import net.minecraft.world.level.block.RotatedPillarBlock;
import net.minecraft.world.level.block.SaplingBlock;
import net.minecraft.world.level.block.SlabBlock;
import net.minecraft.world.level.block.StairBlock;
import net.minecraft.world.level.block.TrapDoorBlock;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.properties.BlockSetType;
import net.minecraft.world.level.block.state.properties.WoodType;
import net.minecraft.world.level.levelgen.feature.ConfiguredFeature;
import net.minecraftforge.registries.RegistryObject;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Supplier;

public final class WoodSet {
    public final String name;
    public final RegistryObject<RotatedPillarBlock> log;
    public final RegistryObject<RotatedPillarBlock> wood;
    public final RegistryObject<RotatedPillarBlock> strippedLog;
    public final RegistryObject<RotatedPillarBlock> strippedWood;
    public final RegistryObject<Block> planks;
    public final RegistryObject<LeavesBlock> leaves;
    public final RegistryObject<SaplingBlock> sapling;
    public final RegistryObject<StairBlock> stairs;
    public final RegistryObject<SlabBlock> slab;
    public final RegistryObject<FenceBlock> fence;
    public final RegistryObject<FenceGateBlock> fenceGate;
    public final RegistryObject<PressurePlateBlock> pressurePlate;
    public final RegistryObject<ButtonBlock> button;
    public final RegistryObject<DoorBlock> door;
    public final RegistryObject<TrapDoorBlock> trapdoor;
    public final List<RegistryObject<? extends Block>> blocks = new ArrayList<>();
    public final List<RegistryObject<Item>> items = new ArrayList<>();

    public WoodSet(String name, ResourceKey<ConfiguredFeature<?, ?>> primaryTree,
                   ResourceKey<ConfiguredFeature<?, ?>> alternateTree) {
        this.name = name;
        String prefix = name + "_";
        this.log = block(prefix + "log",
                () -> new RotatedPillarBlock(BlockBehaviour.Properties.copy(Blocks.OAK_LOG)), 300);
        this.wood = block(prefix + "wood",
                () -> new RotatedPillarBlock(BlockBehaviour.Properties.copy(Blocks.OAK_WOOD)), 300);
        this.strippedLog = block("stripped_" + name + "_log",
                () -> new RotatedPillarBlock(BlockBehaviour.Properties.copy(Blocks.STRIPPED_OAK_LOG)), 300);
        this.strippedWood = block("stripped_" + name + "_wood",
                () -> new RotatedPillarBlock(BlockBehaviour.Properties.copy(Blocks.STRIPPED_OAK_WOOD)), 300);
        this.planks = block(prefix + "planks",
                () -> new Block(BlockBehaviour.Properties.copy(Blocks.OAK_PLANKS)), 300);
        this.leaves = block(prefix + "leaves",
                () -> new LeavesBlock(BlockBehaviour.Properties.copy(Blocks.OAK_LEAVES)), 0);
        this.sapling = block(prefix + "sapling",
                () -> new SaplingBlock(new SpeciesTreeGrower(primaryTree, alternateTree),
                        BlockBehaviour.Properties.copy(Blocks.OAK_SAPLING)), 100);
        this.stairs = block(prefix + "stairs",
                () -> new StairBlock(this.planks.get()::defaultBlockState,
                        BlockBehaviour.Properties.copy(Blocks.OAK_STAIRS)), 300);
        this.slab = block(prefix + "slab",
                () -> new SlabBlock(BlockBehaviour.Properties.copy(Blocks.OAK_SLAB)), 150);
        this.fence = block(prefix + "fence",
                () -> new FenceBlock(BlockBehaviour.Properties.copy(Blocks.OAK_FENCE)), 300);
        this.fenceGate = block(prefix + "fence_gate",
                () -> new FenceGateBlock(BlockBehaviour.Properties.copy(Blocks.OAK_FENCE_GATE), WoodType.OAK), 300);
        this.pressurePlate = block(prefix + "pressure_plate",
                () -> new PressurePlateBlock(PressurePlateBlock.Sensitivity.EVERYTHING,
                        BlockBehaviour.Properties.copy(Blocks.OAK_PRESSURE_PLATE), BlockSetType.OAK), 300);
        this.button = block(prefix + "button",
                () -> new ButtonBlock(BlockBehaviour.Properties.copy(Blocks.OAK_BUTTON),
                        BlockSetType.OAK, 30, true), 100);
        this.door = block(prefix + "door",
                () -> new DoorBlock(BlockBehaviour.Properties.copy(Blocks.OAK_DOOR), BlockSetType.OAK), 200);
        this.trapdoor = block(prefix + "trapdoor",
                () -> new TrapDoorBlock(BlockBehaviour.Properties.copy(Blocks.OAK_TRAPDOOR), BlockSetType.OAK), 300);
    }

    private <T extends Block> RegistryObject<T> block(String id, Supplier<T> blockSupplier, int burnTime) {
        RegistryObject<T> block = ModRegistries.BLOCKS.register(id, blockSupplier);
        RegistryObject<Item> item = ModRegistries.ITEMS.register(id, () -> burnTime > 0
                ? new BurnableBlockItem(block.get(), new Item.Properties(), burnTime)
                : new BlockItem(block.get(), new Item.Properties()));
        this.blocks.add(block);
        this.items.add(item);
        return block;
    }
}
