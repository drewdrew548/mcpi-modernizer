#!/bin/bash
# =============================================================================
# setup.sh — MCPI Modernizer one-shot setup
# Run from the root of the cloned mcpi-modernizer repo.
# =============================================================================

set -e
GREEN='\033[0;32m'; YELLOW='\033[1;33m'; RED='\033[0;31m'; NC='\033[0m'
ok()   { echo -e "${GREEN}[OK]${NC}  $1"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
fail() { echo -e "${RED}[FAIL]${NC} $1"; exit 1; }

MCPI_DIR="$HOME/.minecraft-pi"
OVERRIDES="$MCPI_DIR/overrides"
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo ""
echo "======================================================"
echo "  MCPI Modernizer Setup"
echo "======================================================"
echo "  Repo:   $REPO_DIR"
echo "  Target: $MCPI_DIR"
echo ""

# ── Check MCPI data directory exists ──────────────────────────────────────────
if [ ! -d "$MCPI_DIR" ]; then
    warn "~/.minecraft-pi not found."
    echo "  Launch MCPI-Reborn once first to generate data directories, then re-run this script."
    exit 1
fi

# ── Create required directories ───────────────────────────────────────────────
mkdir -p "$OVERRIDES/images/gui"
mkdir -p "$OVERRIDES/images/blocks"
mkdir -p "$MCPI_DIR/mods/hodgepodge"
mkdir -p "$MCPI_DIR/assets/sounds"

# ── Copy pre-built assets ──────────────────────────────────────────────────────
echo "--- Installing assets ---"

if [ -f "$REPO_DIR/assets/terrain.png" ]; then
    cp "$REPO_DIR/assets/terrain.png" "$OVERRIDES/images/terrain.png"
    ok "terrain.png installed"
else
    warn "assets/terrain.png not found — skipping (run build_terrain_png.py manually)"
fi

if [ -f "$REPO_DIR/assets/items.png" ]; then
    cp "$REPO_DIR/assets/items.png" "$OVERRIDES/images/gui/items.png"
    ok "items.png installed"
else
    warn "assets/items.png not found — skipping"
fi

if [ -f "$REPO_DIR/assets/mods/libredstone.so" ]; then
    cp "$REPO_DIR/assets/mods/libredstone.so" "$MCPI_DIR/mods/libredstone.so"
    ok "libredstone.so installed"
else
    warn "assets/mods/libredstone.so not found — see docs/hodgepodge_build.md to compile it"
fi

# Copy piston textures
PISTON_COUNT=$(find "$REPO_DIR/assets/overrides/images/blocks/" -name "*.png" 2>/dev/null | wc -l)
if [ "$PISTON_COUNT" -gt 0 ]; then
    cp "$REPO_DIR/assets/overrides/images/blocks/"*.png "$OVERRIDES/images/blocks/"
    ok "Piston textures installed ($PISTON_COUNT files)"
else
    warn "No piston textures found in assets/overrides/images/blocks/"
fi

# ── Copy config files ──────────────────────────────────────────────────────────
echo ""
echo "--- Installing config ---"

cp "$REPO_DIR/config/blocks.json" "$MCPI_DIR/mods/hodgepodge/blocks.json"
ok "blocks.json installed"

if [ ! -f "$MCPI_DIR/options.txt" ]; then
    cp "$REPO_DIR/config/options.txt" "$MCPI_DIR/options.txt"
    ok "options.txt installed"
else
    warn "options.txt already exists — not overwriting. Compare with config/options.txt manually."
fi

# ── Check for audio engine ────────────────────────────────────────────────────
echo ""
echo "--- Checking audio engine ---"

if [ -f "$OVERRIDES/libminecraftpe.so" ]; then
    ok "libminecraftpe.so already installed"
else
    warn "libminecraftpe.so not found — no sound until installed"
    echo ""
    echo "  Extract from Minecraft PE v0.6.1 APK:"
    echo "    unzip minecraft-pe-0.6.1.apk lib/armeabi-v7a/libminecraftpe.so -d /tmp/mcpe/"
    echo "    cp /tmp/mcpe/lib/armeabi-v7a/libminecraftpe.so $OVERRIDES/libminecraftpe.so"
fi

# ── Check for sounds ──────────────────────────────────────────────────────────
echo ""
echo "--- Checking sounds ---"

OGG_COUNT=$(find "$MCPI_DIR/assets/sounds" -name "*.ogg" 2>/dev/null | wc -l)
if [ "$OGG_COUNT" -gt 0 ]; then
    ok "Sounds already installed: $OGG_COUNT .ogg files"
else
    warn "No sounds found — run convert_sounds.py to install them"
    echo ""
    echo "  1. Download vgmstream-cli from:"
    echo "     https://github.com/vgmstream/vgmstream-releases/releases"
    echo "  2. Place it in scripts/ and chmod +x"
    echo "  3. Extract Bedrock APK sounds:"
    echo "     unzip bedrock.apk 'assets/assets/resource_packs/vanilla/sounds/*' -d /tmp/bedrock/"
    echo "  4. Run:"
    echo "     python3 scripts/convert_sounds.py \\"
    echo "       --vgmstream scripts/vgmstream-cli \\"
    echo "       --bedrock /tmp/bedrock \\"
    echo "       --output ~/.minecraft-pi/assets/sounds"
fi

# ── Done ───────────────────────────────────────────────────────────────────────
echo ""
echo "======================================================"
echo "  Setup complete!"
echo "======================================================"
echo ""
echo "  Launch: ~/Applications/minecraft-pi-reborn-3.0.2-amd64.AppImage"
echo ""
