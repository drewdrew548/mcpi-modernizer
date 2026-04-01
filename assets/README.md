# Asset Placeholders

The following files cannot be included in this repo due to Mojang copyright:

- `terrain.png` — built from Bedrock Edition textures
- `items.png` — built from Bedrock Edition textures  
- `overrides/images/blocks/*.png` — Bedrock piston textures

## How to generate them

See the main README for instructions on building these from your own Bedrock APK
using `scripts/build_terrain_png.py`.

The piston textures can be extracted directly from the Bedrock APK:

```bash
unzip bedrock.apk \
  "assets/assets/resource_packs/vanilla/textures/blocks/piston_*.png" \
  -d /tmp/bedrock/

cp /tmp/bedrock/assets/assets/resource_packs/vanilla/textures/blocks/piston_*.png \
  ~/.minecraft-pi/overrides/images/blocks/
```
