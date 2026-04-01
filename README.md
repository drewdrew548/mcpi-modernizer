# MCPI Modernizer

A complete modernization kit for **Minecraft: Pi Edition Reborn (v3.0.2)** on Fedora Linux (x86_64).

Adds modern Bedrock Edition textures, 350+ sounds, working pistons/redstone via the Hodgepodge mod, and smooth lighting — all using the AppImage install, no Flatpak required.

---

## What's Included

| Component | Description |
|-----------|-------------|
| `scripts/convert_sounds.py` | Converts Bedrock FSB5 sounds → OGG for MCPI |
| `scripts/build_terrain_png.py` | Stitches Bedrock block textures into MCPI terrain atlas |
| `scripts/setup.sh` | One-shot setup script |
| `config/blocks.json` | Piston + Sticky Piston config for Hodgepodge mod |
| `config/options.txt` | Recommended game options (AO, fancy graphics, etc.) |
| `docs/hodgepodge_build.md` | Full guide to cross-compiling libredstone.so on Fedora |
| `assets/terrain.png` | Pre-built modern terrain atlas (256x256) |
| `assets/items.png` | Pre-built modern items atlas |
| `assets/mods/libredstone.so` | Pre-built Hodgepodge mod (ARMhf 32-bit, March 2026) |
| `assets/overrides/images/blocks/` | Piston block textures |

---

## Requirements

- Fedora Linux (x86_64) — other distros should work with minor adjustments
- [MCPI-Reborn v3.0.2 AppImage](https://gitea.thebrokenrail.com/TheBrokenRail/minecraft-pi-reborn/releases)
- Minecraft PE v0.6.1 APK (for audio engine `libminecraftpe.so`) — search archive.org
- Minecraft Bedrock Edition v1.26.x APK (for sounds + textures)
- Python 3.9+ with Pillow: `pip install Pillow`
- `vgmstream-cli` binary (for sound conversion) — see setup guide below

---

## Quick Setup

### 1. Install MCPI-Reborn AppImage

```bash
mkdir -p ~/Applications
mv ~/Downloads/minecraft-pi-reborn-3.0.2-amd64.AppImage ~/Applications/
chmod +x ~/Applications/minecraft-pi-reborn-3.0.2-amd64.AppImage
# Run once to generate data directories
~/Applications/minecraft-pi-reborn-3.0.2-amd64.AppImage
```

### 2. Clone This Repo

```bash
git clone https://github.com/YOUR_USERNAME/mcpi-modernizer.git
cd mcpi-modernizer
```

### 3. Run Setup Script

```bash
bash scripts/setup.sh
```

Or follow the manual steps below.

---

## Manual Setup

### Textures

```bash
# Option A: Use pre-built atlases from this repo
cp assets/terrain.png ~/.minecraft-pi/overrides/images/terrain.png
cp assets/items.png ~/.minecraft-pi/overrides/images/gui/items.png

# Option B: Build fresh from your Bedrock APK
mkdir -p /tmp/bedrock
unzip ~/Downloads/minecrafts_1.26.10.4_original.apk \
  "assets/assets/resource_packs/vanilla/textures/*" \
  -d /tmp/bedrock/

python3 scripts/build_terrain_png.py \
  --textures /tmp/bedrock/assets/assets/resource_packs/vanilla/textures/blocks \
  --output ~/.minecraft-pi/overrides/images/terrain.png \
  --items /tmp/bedrock/assets/assets/resource_packs/vanilla/textures/items \
  --items-output ~/.minecraft-pi/overrides/images/gui/items.png \
  --bedrock-root /tmp/bedrock
```

### Piston Textures

```bash
cp assets/overrides/images/blocks/*.png ~/.minecraft-pi/overrides/images/blocks/
```

### Piston Config (Hodgepodge mod)

```bash
mkdir -p ~/.minecraft-pi/mods/hodgepodge
cp config/blocks.json ~/.minecraft-pi/mods/hodgepodge/blocks.json
```

### Hodgepodge Mod (libredstone.so)

```bash
cp assets/mods/libredstone.so ~/.minecraft-pi/mods/libredstone.so
```

Or build it yourself — see [`docs/hodgepodge_build.md`](docs/hodgepodge_build.md).

### Sounds

**Step 1:** Install vgmstream-cli — download the Linux binary from:
https://github.com/vgmstream/vgmstream-releases/releases

Place `vgmstream-cli` in `scripts/` and make it executable:
```bash
chmod +x scripts/vgmstream-cli
```

**Step 2:** Extract sounds from your Bedrock APK:
```bash
mkdir -p ~/Downloads/bedrock_extracted
unzip ~/Downloads/minecrafts_1.26.10.4_original.apk \
  "assets/assets/resource_packs/vanilla/sounds/*" \
  -d ~/Downloads/bedrock_extracted/
```

**Step 3:** Convert and install:
```bash
python3 scripts/convert_sounds.py \
  --vgmstream scripts/vgmstream-cli \
  --bedrock ~/Downloads/bedrock_extracted \
  --output ~/.minecraft-pi/assets/sounds
```

### Audio Engine (libminecraftpe.so)

Required for any sound to work. Extract from Minecraft PE v0.6.1 APK:

```bash
unzip ~/Downloads/minecraft-pe-0.6.1.apk \
  "lib/armeabi-v7a/libminecraftpe.so" \
  -d /tmp/mcpe_extract/
cp /tmp/mcpe_extract/lib/armeabi-v7a/libminecraftpe.so \
  ~/.minecraft-pi/overrides/libminecraftpe.so
```

### Game Options

```bash
cp config/options.txt ~/.minecraft-pi/options.txt
```

---

## Game Options Reference

| Option | Value | Effect |
|--------|-------|--------|
| `gfx_ao` | `1` | Smooth lighting / ambient occlusion |
| `gfx_fancygraphics` | `1` | Fancy graphics mode |
| `gfx_anaglyph` | `0` | 3D anaglyph off |
| `gfx_viewbobbing` | `1` | View bobbing on |

---

## Building libredstone.so

See the full cross-compilation guide: [`docs/hodgepodge_build.md`](docs/hodgepodge_build.md)

**TL;DR:** Uses Podman + Ubuntu 22.04 container on Fedora to cross-compile for ARMhf.

---

## Directory Structure After Setup

```
~/.minecraft-pi/
├── mods/
│   ├── libredstone.so          ← Hodgepodge mod
│   └── hodgepodge/
│       └── blocks.json         ← Piston config
├── assets/
│   └── sounds/                 ← 350 converted OGG files
├── overrides/
│   ├── libminecraftpe.so       ← Audio engine
│   ├── images/
│   │   ├── terrain.png         ← Modern block textures
│   │   ├── blocks/             ← Piston textures
│   │   └── gui/
│   │       └── items.png       ← Modern item textures
└── options.txt
```

---

## Credits

- [MCPI-Reborn](https://gitea.thebrokenrail.com/TheBrokenRail/minecraft-pi-reborn) by TheBrokenRail
- [Hodgepodge mod](https://gitea.thebrokenrail.com/MCPI-Revival/hodgepodge) by the MCPI-Revival community
- Bedrock textures and sounds © Mojang/Microsoft (not redistributed — must supply your own APK)
- Build guide and scripts by drew + Claude (March 2026)

---

## License

Scripts and config files in this repo are MIT licensed.
Pre-built binaries (`libredstone.so`) are subject to the Hodgepodge mod's original license.
Textures and sounds are © Mojang — this repo does not redistribute them.
