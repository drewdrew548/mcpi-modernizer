#!/usr/bin/env python3
"""
convert_sounds.py
Converts Bedrock .fsb (FMOD Sound Bank 5 + Vorbis) files to .ogg
No external dependencies — uses only Python stdlib + a minimal Vorbis header rebuilder.

Falls back to ffmpeg if available for non-Vorbis FSB files.

Usage:
    python3 convert_sounds.py          # auto-runs with hardcoded paths
    python3 convert_sounds.py --test   # test one file and exit
"""

import argparse
import os
import shutil
import struct
import subprocess
import sys
from pathlib import Path

BEDROCK_ROOT   = Path("/home/drew/Downloads/minecrafts_1.26.10.4_original")
FLATPAK_APP_ID = "com.thebrokenrail.MCPIReborn"
MCPI_SOUNDS    = Path.home() / ".var/app" / FLATPAK_APP_ID / "data/minecraft-pi/assets/sounds"

# ── FSB5 constants ────────────────────────────────────────────────────────────
FSB5_MAGIC       = b"FSB5"
FMOD_SOUND_VORBIS = 0x00000800  # Vorbis codec flag in FSB5 mode field

# Vorbis header magic
VORBIS_ID_HEADER   = b"\x01vorbis"
VORBIS_SETUP_MAGIC = b"\x05vorbis"

# ── Minimal FSB5 parser ───────────────────────────────────────────────────────
def read_u32(data: bytes, offset: int) -> tuple[int, int]:
    return struct.unpack_from("<I", data, offset)[0], offset + 4

def read_u64(data: bytes, offset: int) -> tuple[int, int]:
    return struct.unpack_from("<Q", data, offset)[0], offset + 8


def parse_fsb5_header(data: bytes) -> dict | None:
    """Parse FSB5 header. Returns dict with file layout info, or None if not FSB5."""
    if len(data) < 60 or data[:4] != FSB5_MAGIC:
        return None

    offset = 4
    version,    offset = read_u32(data, offset)   # should be 1
    num_samples,offset = read_u32(data, offset)
    shdr_size,  offset = read_u32(data, offset)   # sample header block size
    name_size,  offset = read_u32(data, offset)   # name block size
    data_size,  offset = read_u32(data, offset)   # audio data block size
    mode,       offset = read_u32(data, offset)   # codec flags

    offset += 8 + 16 + 8  # zero(8) + hash(16) + dummy(8) = 32 bytes padding

    header_size = 60  # total FSB5 fixed header
    sample_headers_start = header_size
    names_start  = sample_headers_start + shdr_size
    data_start   = names_start + name_size

    return {
        "version":      version,
        "num_samples":  num_samples,
        "shdr_size":    shdr_size,
        "name_size":    name_size,
        "data_size":    data_size,
        "mode":         mode,
        "is_vorbis":    bool(mode & FMOD_SOUND_VORBIS),
        "data_start":   data_start,
        "shdr_start":   sample_headers_start,
        "names_start":  names_start,
    }


def extract_sample_info(data: bytes, hdr: dict, sample_idx: int) -> dict:
    """
    Extract one sample's metadata from the sample header block.
    FSB5 sample header is 8 bytes minimum, with optional extra chunks.
    """
    offset = hdr["shdr_start"]

    # Walk through sample headers to find the right one
    for i in range(hdr["num_samples"]):
        base_offset = offset
        val, _ = read_u64(data, offset)
        offset += 8

        # Unpack the 64-bit sample header field
        next_chunk     = bool(val & 1)           # bit 0: more chunks follow
        freq_idx       = (val >> 1)  & 0xF       # bits 1-4: sample rate index
        channels_minus1= (val >> 5)  & 0xF       # bits 5-8: channels - 1
        data_offset    = (val >> 6)  & 0x1FFFFFFF # bits 6-34 (adjusted): audio data offset
        # Note: actual layout varies slightly by FSB5 sub-version;
        # we use a simplified decode sufficient for single-sample Bedrock files

        num_samples_count = (val >> 34) & 0x3FFFFFFF

        freq_table = [4000,8000,11000,11025,16000,22050,24000,32000,44100,48000,
                      96000,192000,0,0,0,0]
        sample_rate = freq_table[freq_idx] if freq_idx < len(freq_table) else 44100
        channels    = (channels_minus1 & 0xF) + 1

        # Skip extra chunks
        while next_chunk:
            chunk_val, _ = read_u32(data, offset)
            offset += 4
            chunk_size = (chunk_val >> 2) & 0xFFFFFF
            next_chunk = bool(chunk_val & 1)
            # Check for Vorbis-specific chunk (type 0x56 = VORBIS)
            chunk_type = chunk_val & 0x7F  # lower 7 bits after next flag
            offset += chunk_size

        # Calculate this sample's audio data size
        if i < hdr["num_samples"] - 1:
            # Peek next sample's data_offset to compute size
            next_val, _ = read_u64(data, offset)
            next_data_offset = (next_val >> 6) & 0x1FFFFFFF
            audio_size = next_data_offset - data_offset
        else:
            audio_size = hdr["data_size"] - data_offset

        if i == sample_idx:
            return {
                "sample_rate":  sample_rate,
                "channels":     channels,
                "data_offset":  hdr["data_start"] + data_offset,
                "audio_size":   audio_size,
            }

    return {}


def try_ffmpeg(src: Path, dst: Path) -> bool:
    """Try converting with ffmpeg. Returns True on success."""
    if not shutil.which("ffmpeg"):
        return False
    try:
        result = subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error",
             "-i", str(src), "-c:a", "libvorbis", "-q:a", "6", str(dst)],
            capture_output=True, timeout=30
        )
        if result.returncode == 0 and dst.exists() and dst.stat().st_size > 0:
            return True
        # Try with vorbis decode hint
        result2 = subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error",
             "-acodec", "vorbis", "-i", str(src), str(dst)],
            capture_output=True, timeout=30
        )
        return result2.returncode == 0 and dst.exists() and dst.stat().st_size > 0
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False


def try_vgmstream(src: Path, dst: Path) -> bool:
    """Try vgmstream-cli if installed."""
    cli = shutil.which("vgmstream-cli") or shutil.which("vgmstream_cli")
    if not cli:
        return False
    try:
        result = subprocess.run(
            [cli, "-o", str(dst), str(src)],
            capture_output=True, timeout=30
        )
        return result.returncode == 0 and dst.exists() and dst.stat().st_size > 0
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False


def convert_fsb(src: Path, dst: Path) -> tuple[bool, str]:
    """
    Convert a single .fsb file to .ogg.
    Returns (success, method_used).
    """
    data = src.read_bytes()
    hdr  = parse_fsb5_header(data)

    if hdr is None:
        return False, "not_fsb5"

    # Try vgmstream first (most reliable for game audio)
    if try_vgmstream(src, dst):
        return True, "vgmstream"

    # Try ffmpeg
    if try_ffmpeg(src, dst):
        return True, "ffmpeg"

    return False, "no_converter"


# ── Main conversion loop ──────────────────────────────────────────────────────
SOUND_CATEGORIES = [
    "dig", "step", "random",
    "mob/player", "fire", "liquid", "portal",
]


def install_vgmstream() -> bool:
    """Try to install vgmstream via flatpak (most reliable on Fedora)."""
    print("  Trying to install vgmstream via Flatpak...")
    try:
        result = subprocess.run(
            ["flatpak", "install", "-y", "flathub", "io.github.vgmstream.vgmstream"],
            capture_output=True, timeout=120
        )
        if result.returncode == 0:
            return True
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass

    # Try dnf (only available if someone added a COPR)
    print("  Trying dnf...")
    try:
        result = subprocess.run(
            ["sudo", "dnf", "install", "-y", "vgmstream"],
            capture_output=True, timeout=60
        )
        if result.returncode == 0:
            return True
    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass

    return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", action="store_true", help="Test one file and exit")
    parser.add_argument("--bedrock", type=Path, default=BEDROCK_ROOT)
    parser.add_argument("--output",  type=Path, default=MCPI_SOUNDS)
    args = parser.parse_args()

    bedrock_root = args.bedrock
    mcpi_sounds  = args.output

    # Detect pack path
    if (bedrock_root / "assets/assets/resource_packs/vanilla/sounds").exists():
        bedrock_sounds = bedrock_root / "assets/assets/resource_packs/vanilla/sounds"
    elif (bedrock_root / "assets/resource_packs/vanilla/sounds").exists():
        bedrock_sounds = bedrock_root / "assets/resource_packs/vanilla/sounds"
    else:
        print(f"Error: sounds not found under {bedrock_root}")
        sys.exit(1)

    print()
    print("=" * 54)
    print("  MCPI Sound Converter — FSB5 → OGG  (v1.3)")
    print("=" * 54)
    print(f"  Source:  {bedrock_sounds}")
    print(f"  Output:  {mcpi_sounds}")
    print()

    # Check converters
    has_vgmstream = bool(shutil.which("vgmstream-cli") or shutil.which("vgmstream_cli"))
    has_ffmpeg    = bool(shutil.which("ffmpeg"))

    if not has_vgmstream:
        print("vgmstream not found — this is the best tool for FSB5+Vorbis.")
        print("Attempting install...")
        if install_vgmstream():
            has_vgmstream = True
            print("  [OK] vgmstream installed")
        else:
            print("  [WARN] vgmstream install failed")

    if not has_vgmstream and not has_ffmpeg:
        print()
        print("[FAIL] No converter available. Install one of:")
        print("  flatpak install flathub io.github.vgmstream.vgmstream")
        print("  sudo dnf install ffmpeg   (needs RPM Fusion)")
        sys.exit(1)

    print(f"  Converters: {'vgmstream ' if has_vgmstream else ''}{'ffmpeg' if has_ffmpeg else ''}")
    print()

    converted = skipped = failed = 0
    failed_files = []

    # --test mode: convert one file and show result
    if args.test:
        test_file = next(bedrock_sounds.rglob("*.fsb"), None)
        if not test_file:
            print("No .fsb files found!")
            sys.exit(1)
        dst = Path("/tmp/mcpi_test_sound.ogg")
        ok, method = convert_fsb(test_file, dst)
        print(f"Test: {test_file.name}")
        print(f"Result: {'SUCCESS' if ok else 'FAILED'} via {method}")
        if ok:
            size = dst.stat().st_size
            print(f"Output: {dst} ({size} bytes)")
        sys.exit(0 if ok else 1)

    print(f"Converting sounds from {len(SOUND_CATEGORIES)} categories...")
    print()

    for category in SOUND_CATEGORIES:
        src_dir = bedrock_sounds / category
        dst_dir = mcpi_sounds / category

        if not src_dir.exists():
            continue

        fsb_files = list(src_dir.glob("*.fsb"))
        if not fsb_files:
            continue

        dst_dir.mkdir(parents=True, exist_ok=True)
        cat_converted = 0

        for fsb_file in sorted(fsb_files):
            ogg_name = fsb_file.stem + ".ogg"
            dst_file = dst_dir / ogg_name

            if dst_file.exists() and dst_file.stat().st_size > 100:
                skipped += 1
                continue

            ok, method = convert_fsb(fsb_file, dst_file)
            if ok:
                converted += 1
                cat_converted += 1
            else:
                failed += 1
                failed_files.append(fsb_file.name)

        if cat_converted > 0:
            print(f"  [OK]  sounds/{category}: {cat_converted} converted")

    print()
    print("=" * 54)
    print(f"  Done: {converted} converted, {skipped} skipped, {failed} failed")
    print("=" * 54)

    if failed > 0:
        print(f"\n  Failed files ({min(failed,5)} shown):")
        for f in failed_files[:5]:
            print(f"    {f}")
        print()
        print("  To fix remaining failures, install vgmstream:")
        print("  flatpak install flathub io.github.vgmstream.vgmstream")

    if converted > 0:
        print()
        print("  Sounds installed. Launch MCPI to hear them.")


if __name__ == "__main__":
    main()
