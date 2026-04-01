#!/usr/bin/env python3
"""
build_terrain_png.py
Assembles Bedrock block/item textures into MCPI terrain.png and items-opaque.png.
Handles both .png and .tga source files (Bedrock uses both).
"""

import argparse
import json
import sys
from pathlib import Path
from PIL import Image

# ── MCPI terrain.png tile map ─────────────────────────────────────────────────
# (row, col): "bedrock_texture_name"  (without extension — handles .png and .tga)
TERRAIN_MAP = {
    (0,  0): "grass_top",
    (0,  1): "stone",
    (0,  2): "dirt",
    (0,  3): "grass_side",          # .tga in Bedrock 1.20+
    (0,  4): "planks_oak",
    (0,  5): "stone_slab_side",
    (0,  6): "stone_slab_top",
    (0,  7): "brick",
    (0,  8): "tnt_side",
    (0,  9): "tnt_top",
    (0, 10): "tnt_bottom",
    (0, 11): "web",
    (0, 12): "flower_rose",
    (0, 13): "flower_dandelion",
    (0, 14): "sapling_oak",
    (0, 15): "cobblestone",
    (1,  0): "bedrock",
    (1,  1): "sand",
    (1,  2): "gravel",
    (1,  3): "log_oak_top",
    (1,  4): "log_oak",
    (1,  5): "iron_block",
    (1,  6): "gold_block",
    (1,  7): "diamond_block",
    (1,  8): "chest_top",
    (1,  9): "chest_front",
    (1, 10): "chest_side",
    (1, 11): "mushroom_red",
    (1, 12): "mushroom_brown",
    (1, 13): "sapling_jungle",
    (1, 14): "fire_0",
    (1, 15): "fire_1",
    (2,  0): "gold_ore",
    (2,  1): "iron_ore",
    (2,  2): "coal_ore",
    (2,  3): "bookshelf",
    (2,  4): "cobblestone_mossy",
    (2,  5): "obsidian",
    (2,  6): "grass_side_snowed",
    (2,  7): "tallgrass",
    (2,  8): "grass_top",
    (2,  9): "wool_colored_white",
    (2, 10): "mob_spawner",
    (2, 11): "snow",
    (2, 12): "ice",
    (2, 13): "grass_side_snowed",
    (2, 14): "cactus_top",          # .tga
    (2, 15): "cactus_side",         # .tga
    (3,  0): "clay",
    (3,  1): "reeds",               # .tga
    (3,  2): "jukebox_top",
    (3,  3): "leaves_oak_opaque",
    (3,  4): "stone_slab_side",
    (3,  5): "glass",
    (3,  6): "diamond_ore",
    (3,  7): "redstone_ore",
    (3,  8): "leaves_oak_opaque",
    (3,  9): "stonebrick",
    (3, 10): "deadbush",
    (3, 11): "fern",                # .tga
    (3, 12): "wool_colored_brown",
    (3, 13): "wool_colored_orange",
    (3, 14): "wool_colored_yellow",
    (3, 15): "stonebrick",
    (4,  0): "torch_on",
    (4,  1): "planks_oak",
    (4,  2): "chest_top",
    (4,  3): "crafting_table_top",
    (4,  4): "furnace_front_off",
    (4,  5): "furnace_side",
    (4,  6): "dispenser_front_horizontal",
    (4,  7): "sponge",
    (4,  8): "glass_pane_top",
    (4,  9): "melon_top",
    (4, 10): "melon_side",
    (4, 11): "cauldron_top",
    (4, 12): "cauldron_inner",
    (4, 13): "cauldron_side",
    (4, 14): "pumpkin_top",
    (4, 15): "netherrack",
    (5,  0): "lapis_ore",
    (5,  1): "lapis_block",
    (5,  2): "dispenser_front_horizontal",
    (5,  3): "sandstone_top",
    (5,  4): "sandstone_normal",
    (5,  5): "sandstone_bottom",
    (5,  6): "sandstone_carved",
    (5,  7): "sandstone_smooth",
    (5,  8): "crafting_table_side",
    (5,  9): "crafting_table_front",
    (5, 10): "furnace_front_on",
    (5, 11): "furnace_top",
    (5, 12): "sapling_spruce",
    (5, 13): "sapling_birch",
    (5, 14): "pumpkin_face_off",
    (5, 15): "pumpkin_side",
    (6,  0): "planks_oak",
    (6,  1): "glowstone",
    (6,  2): "soul_sand",
    (6,  3): "nether_brick",
    (6,  4): "nether_wart_stage_0",
    (6,  5): "nether_wart_stage_1",
    (6,  6): "nether_wart_stage_2",
    (6,  7): "wool_colored_red",
    (6,  8): "wool_colored_green",
    (6,  9): "wool_colored_blue",
    (6, 10): "wool_colored_black",
    (6, 11): "wool_colored_gray",
    (6, 12): "wool_colored_lime",
    (6, 13): "wool_colored_cyan",
    (6, 14): "wool_colored_light_blue",
    (6, 15): "wool_colored_magenta",
    (7,  0): "redstone_block",
    (7,  1): "quartz_ore",
    (7,  2): "quartz_block_side",
    (7,  3): "quartz_block_top",
    (7,  4): "quartz_block_chiseled",
    (7,  5): "quartz_block_chiseled_top",
    (7,  6): "quartz_block_lines",
    (7,  7): "quartz_block_lines_top",
    (7,  8): "rail_activator",
    (7,  9): "rail_activator_powered",
    (7, 10): "daylight_detector_top",
    (7, 11): "daylight_detector_side",
    (7, 12): "emerald_ore",
    (7, 13): "emerald_block",
    (7, 14): "command_block",
    (7, 15): "nether_brick",
    (8,  0): "water_still",
    (8,  1): "water_flow",
    (8,  2): "lava_still",
    (8,  3): "lava_flow",
    (8,  4): "portal",
    (8,  5): "cake_top",
    (8,  6): "cake_side",
    (8,  7): "cake_inner",
    (8,  8): "cake_bottom",
    (8,  9): "mushroom_block_skin_red",
    (8, 10): "mushroom_block_skin_brown",
    (8, 11): "vine",
    (8, 12): "leaves_jungle_opaque",
    (8, 13): "leaves_jungle_opaque",
    (8, 14): "log_jungle",
    (8, 15): "log_jungle_top",
    (9,  0): "log_birch",
    (9,  1): "log_birch_top",
    (9,  2): "log_spruce",
    (9,  3): "log_spruce_top",
    (9,  4): "leaves_spruce_opaque",
    (9,  5): "leaves_spruce_opaque",
    (9,  6): "leaves_birch_opaque",
    (9,  7): "leaves_birch_opaque",
    (9,  8): "planks_spruce",
    (9,  9): "planks_birch",
    (9, 10): "planks_jungle",
    (9, 11): "planks_acacia",
    (9, 12): "planks_big_oak",
    (9, 13): "log_acacia",
    (9, 14): "log_acacia_top",
    (9, 15): "log_big_oak",
    (10,  0): "wool_colored_pink",
    (10,  1): "wool_colored_purple",
    (10,  2): "wool_colored_silver",
    (10,  3): "hardened_clay",
    (10,  4): "hardened_clay_stained_white",
    (10,  5): "hardened_clay_stained_orange",
    (10,  6): "hardened_clay_stained_yellow",
    (10,  7): "hardened_clay_stained_brown",
    (10,  8): "hardened_clay_stained_red",
    (10,  9): "hardened_clay_stained_gray",
    (10, 10): "hardened_clay_stained_silver",
    (10, 11): "hardened_clay_stained_green",
    (10, 12): "hardened_clay_stained_cyan",
    (10, 13): "hardened_clay_stained_light_blue",
    (10, 14): "hardened_clay_stained_blue",
    (10, 15): "hardened_clay_stained_purple",
}

# ── MCPI items-opaque.png tile map ────────────────────────────────────────────
# Updated to match actual Bedrock 1.26 item texture filenames
ITEMS_MAP = {
    (0,  0): "iron_shovel",
    (0,  1): "iron_pickaxe",
    (0,  2): "iron_axe",
    (0,  3): "flint_and_steel",
    (0,  4): "apple",
    (0,  5): "bow_standby",         # Bedrock: bow_standby not bow
    (0,  6): "arrow",
    (0,  7): "coal",
    (0,  8): "diamond",
    (0,  9): "iron_ingot",
    (0, 10): "gold_ingot",
    (0, 11): "iron_sword",
    (0, 12): "wood_sword",          # Bedrock: wood_* not wooden_*
    (0, 13): "wood_shovel",
    (0, 14): "wood_pickaxe",
    (0, 15): "wood_axe",
    (1,  0): "stick",
    (1,  1): "bowl",
    (1,  2): "mushroom_stew",
    (1,  3): "gold_sword",
    (1,  4): "gold_shovel",
    (1,  5): "gold_pickaxe",
    (1,  6): "gold_axe",
    (1,  7): "string",
    (1,  8): "feather",
    (1,  9): "gunpowder",
    (1, 10): "wood_hoe",
    (1, 11): "iron_hoe",
    (1, 12): "gold_hoe",
    (1, 13): "diamond_hoe",
    (1, 14): "seeds_wheat",         # Bedrock: seeds_wheat not wheat_seeds
    (1, 15): "wheat",
    (2,  0): "bread",
    (2,  1): "leather_helmet",      # .tga — handled by load_tile
    (2,  2): "leather_chestplate",
    (2,  3): "leather_leggings",    # .tga
    (2,  4): "leather_boots",       # .tga
    (2,  5): "chainmail_helmet",
    (2,  6): "chainmail_chestplate",
    (2,  7): "chainmail_leggings",
    (2,  8): "chainmail_boots",
    (2,  9): "iron_helmet",
    (2, 10): "iron_chestplate",
    (2, 11): "iron_leggings",
    (2, 12): "iron_boots",
    (2, 13): "diamond_helmet",
    (2, 14): "diamond_chestplate",
    (2, 15): "diamond_leggings",
    (3,  0): "diamond_boots",
    (3,  1): "gold_helmet",
    (3,  2): "gold_chestplate",
    (3,  3): "gold_leggings",
    (3,  4): "gold_boots",
    (3,  5): "flint",
    (3,  6): "beef_raw",            # Bedrock: beef_raw not porkchop
    (3,  7): "beef_cooked",
    (3,  8): "painting",
    (3,  9): "apple_golden",
    (3, 10): "sign",
    (3, 11): "door_wood",           # Bedrock: door_wood not wooden_door
    (3, 12): "bucket_empty",        # Bedrock: bucket_empty not bucket
    (3, 13): "bucket_water",
    (3, 14): "bucket_lava",
    (3, 15): "minecart_normal",
    (4,  0): "saddle",
    (4,  1): "door_iron",
    (4,  2): "redstone_dust",
    (4,  3): "snowball",
    (4,  4): "boat_oak",            # Bedrock: boat_oak not boat
    (4,  5): "leather",
    (4,  6): "bucket_milk",
    (4,  7): "clay_ball",
    (4,  8): "reeds",
    (4,  9): "paper",
    (4, 10): "book_normal",
    (4, 11): "slimeball",
    (4, 12): "minecart_chest",
    (4, 13): "minecart_normal",
    (4, 14): "egg",
    (4, 15): "compass_item",        # Bedrock: compass_item not compass
    (5,  0): "fishing_rod_uncast",  # Bedrock: fishing_rod_uncast not fishing_rod
    (5,  1): "clock_item",          # Bedrock: clock_item not clock
    (5,  2): "glowstone_dust",
    (5,  3): "fish_raw",
    (5,  4): "fish_cooked",
    (5,  5): "dye_powder_red",
    (5,  6): "bone",
    (5,  7): "sugar",
    (5,  8): "cake",
    (5,  9): "bed_red",             # Bedrock has colour-specific beds
    (5, 10): "comparator",
    (5, 11): "cookie",
    (5, 12): "map_empty",
    (5, 13): "shears",
    (5, 14): "melon",
    (5, 15): "seeds_pumpkin",
}

TILE_SIZE  = 16
GRID_COLS  = 16
SHEET_SIZE = TILE_SIZE * GRID_COLS  # 256x256

_COMPAT_MAP: dict = {}


def load_compat_map(bedrock_root: Path) -> dict:
    candidates = [
        bedrock_root / "assets" / "assets" / "texture_backwards_compatibility_mapping.json",
        bedrock_root / "assets" / "texture_backwards_compatibility_mapping.json",
        bedrock_root / "texture_backwards_compatibility_mapping.json",
    ]
    for path in candidates:
        if path.exists():
            try:
                with open(path) as f:
                    data = json.load(f)
                flat = {}
                for k, v in data.items():
                    if isinstance(v, str):
                        flat[k] = v
                    elif isinstance(v, dict):
                        flat.update(v)
                print(f"  Loaded compat map: {len(flat)} entries")
                return flat
            except Exception as e:
                print(f"  Warning: compat map load failed: {e}")
    return {}


def load_tile(texture_dir: Path, name: str) -> "Image.Image | None":
    """Load a tile by name, trying .png then .tga, with compat map fallback."""
    resolved = _COMPAT_MAP.get(name, _COMPAT_MAP.get(f"textures/blocks/{name}", name))
    if "/" in resolved:
        resolved = resolved.split("/")[-1]

    for candidate_name in ([resolved] if resolved != name else []) + [name]:
        for ext in (".png", ".tga"):
            path = texture_dir / f"{candidate_name}{ext}"
            if path.exists():
                try:
                    img = Image.open(path).convert("RGBA")
                    if img.size != (TILE_SIZE, TILE_SIZE):
                        img = img.resize((TILE_SIZE, TILE_SIZE), Image.NEAREST)
                    return img
                except Exception as e:
                    print(f"  Warning: could not load {path}: {e}")
    return None


def build_sheet(texture_dir: Path, tile_map: dict,
                output_path: Path, label: str) -> int:
    sheet = Image.new("RGBA", (SHEET_SIZE, SHEET_SIZE), (0, 0, 0, 0))
    placed, missing = 0, []

    for (row, col), name in tile_map.items():
        tile = load_tile(texture_dir, name)
        if tile:
            sheet.paste(tile, (col * TILE_SIZE, row * TILE_SIZE))
            placed += 1
        else:
            missing.append(name)

    # Flatten to RGB (MCPI expects no alpha channel)
    rgb = Image.new("RGB", (SHEET_SIZE, SHEET_SIZE), (0, 0, 0))
    rgb.paste(sheet, mask=sheet.split()[3])
    output_path.parent.mkdir(parents=True, exist_ok=True)
    rgb.save(output_path, "PNG")

    total = len(tile_map)
    print(f"  [{label}] Placed {placed}/{total} tiles -> {output_path}")
    if missing:
        shown = missing[:8]
        extra = f" +{len(missing)-8} more" if len(missing) > 8 else ""
        print(f"  [{label}] Missing ({len(missing)}): {', '.join(shown)}{extra}")
    return placed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--textures",      required=True)
    parser.add_argument("--output",        required=True)
    parser.add_argument("--items",         default=None)
    parser.add_argument("--items-output",  default=None)
    parser.add_argument("--bedrock-root",  default=None)
    args = parser.parse_args()

    texture_dir = Path(args.textures)
    output_path = Path(args.output)

    if not texture_dir.exists():
        print(f"Error: {texture_dir} not found"); sys.exit(1)

    global _COMPAT_MAP
    if args.bedrock_root:
        _COMPAT_MAP = load_compat_map(Path(args.bedrock_root))
    else:
        _COMPAT_MAP = load_compat_map(texture_dir.parent.parent.parent.parent.parent)

    total = sum(1 for _ in texture_dir.glob("*") if _.suffix in (".png", ".tga"))
    print(f"Found {total} block textures in {texture_dir}")

    build_sheet(texture_dir, TERRAIN_MAP, output_path, "terrain")

    if args.items and args.items_output:
        items_dir = Path(args.items)
        if items_dir.exists():
            build_sheet(items_dir, ITEMS_MAP, Path(args.items_output), "items")
        else:
            print(f"Warning: items dir not found: {items_dir}")

    print("Done.")


if __name__ == "__main__":
    main()
