package com.ancientdark.registry;

import com.ancientdark.world.ModFeatures;

import java.util.List;

public final class ModWoods {
    public static final WoodSet YEW = new WoodSet("yew", ModFeatures.YEW_TREE, ModFeatures.YEW_TREE_OLD);
    public static final WoodSet POPLAR = new WoodSet("poplar", ModFeatures.POPLAR_TREE, ModFeatures.POPLAR_TREE_TALL);
    public static final WoodSet ALDER = new WoodSet("alder", ModFeatures.ALDER_TREE, ModFeatures.ALDER_TREE_WIDE);
    public static final WoodSet ROWAN = new WoodSet("rowan", ModFeatures.ROWAN_TREE, ModFeatures.ROWAN_TREE_OLD);
    public static final List<WoodSet> ALL = List.of(YEW, POPLAR, ALDER, ROWAN);

    private ModWoods() {
    }

    public static void init() {
    }
}
