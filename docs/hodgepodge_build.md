# Hodgepodge Mod Build Guide

Cross-compiling `libredstone.so` on Fedora (x86_64) for ARM

---

## Overview

This guide documents the build process, problems encountered, and solutions for
cross-compiling the Hodgepodge/Redstone mod for Minecraft Pi Edition Reborn (v3.0.2)
on a modern Fedora Linux host using a Podman container.

The mod provides pistons, repeaters, redstone dust, redstone blocks, and other items
not present in vanilla Pi Edition. The compiled output is `libredstone.so` — a 32-bit
ARMhf shared library.

| Property | Value |
|----------|-------|
| Target | `libredstone.so` (ARMhf 32-bit ELF shared library) |
| Build Host | Fedora Linux x86_64 |
| Container | Ubuntu 22.04 via Podman |
| Toolchain | `arm-linux-gnueabihf-gcc/g++` 11.4.0 |
| SDK | Reborn SDK v3.0.2 (in `~/.minecraft-pi/sdk/`) |
| Source | Hodgepodge-master (from Hodgepodge-master.zip) |
| Final Status | BUILD_SUCCESS — pistons, repeaters, redstone confirmed working |

---

## Prerequisites

### On the Fedora Host

- Podman installed: `sudo dnf install podman`
- `~/.minecraft-pi/sdk/` — Reborn SDK, extracted from the AppImage or SDK package
- `~/Downloads/Hodgepodge-master.zip` — Hodgepodge source code

### Directory Layout (Before Build)

```
~/.minecraft-pi/
  sdk/lib/minecraft-pi-reborn/sdk/    ← Reborn SDK headers
  mods/                               ← Drop libredstone.so here

~/Downloads/Hodgepodge-master/        ← Source code
  CMakeLists.txt
  src/
    pistons.cpp
    redstone.cpp
    api.cpp
    ... (18 source files total)
```

---

## Problems Encountered and Fixes

### Problem 1: Volume Mount Permission Denied

Mounting `~/Downloads/Hodgepodge-master` directly into Podman failed with
`Permission denied` because SELinux on Fedora blocks container access to host
directories without the `:z` relabeling flag.

**Fix:** Always use `:z` suffix on all volume mounts. Copy source to `/tmp` first.

```bash
cp -r ~/Downloads/Hodgepodge-master /tmp/hodgepodge-src
podman run --rm \
  -v ~/.minecraft-pi:/root/.minecraft-pi:z \
  -v /tmp/hodgepodge-src:/build:z \
  ...
```

---

### Problem 2: Hardcoded Compiler Name in CMakeLists.txt

`CMakeLists.txt` used `arm-linux-gnu-gcc`, but Ubuntu 22.04 installs the
cross-compiler as `arm-linux-gnueabihf-gcc` (note the `eabihf` suffix for hard-float ABI).

**Fix:** Use `sed` to patch the `CMakeLists.txt` inside the container before running cmake:

```bash
sed -i 's/arm-linux-gnu-gcc/arm-linux-gnueabihf-gcc/g' CMakeLists.txt
sed -i 's/arm-linux-gnu-g++/arm-linux-gnueabihf-g++/g' CMakeLists.txt
```

---

### Problem 3: `_Float32` / `_Float64` Header Conflicts

When including `<cmath>`, the ARM cross-compiler headers at
`/usr/arm-linux-gnueabihf/include/bits/floatn-common.h` tried to typedef
`_Float32`, `_Float64`, `_Float32x`, and `_Float64x`, but the compiler's
command-line defines had already declared these.

```
error: multiple types in one declaration
  typedef float _Float32;
                ^~~~~
```

**Root Cause:** Ubuntu 22.04 ARM cross-compiler headers are newer than what the
Reborn SDK was built against.

**Fix:** Comment out the conflicting typedef lines in the container's ARM sysroot headers:

```bash
sed -i 's/.*typedef.*_Float32;/ \/\/ &/' \
    /usr/arm-linux-gnueabihf/include/bits/floatn-common.h
sed -i 's/.*typedef.*_Float64;/ \/\/ &/' \
    /usr/arm-linux-gnueabihf/include/bits/floatn-common.h
sed -i 's/.*typedef.*_Float32x;/ \/\/ &/' \
    /usr/arm-linux-gnueabihf/include/bits/floatn-common.h
sed -i 's/.*typedef.*_Float64x;/ \/\/ &/' \
    /usr/arm-linux-gnueabihf/include/bits/floatn-common.h
```

> Note: These edits only affect the `--rm` container. The host system is never modified.

---

### Problem 4: `__dso_handle` Linker Catch-22

At the 100% linking stage, the linker failed with `undefined reference to '__dso_handle'`.
Providing a dummy definition in a separate `dso_fix.c` file then caused
`multiple definition of '__dso_handle'` because `crtbeginS.o` already defines it.

**Root Cause:** The C++ compiler emits `__register_frame_info()` calls (for C++
exception handling / global object destruction) that reference `__dso_handle`.
When cross-compiling a shared library, the CRT startup files are linked differently.

**Fix — Two Complementary Flags:**

```bash
# Compiler flag: stop emitting __dso_handle references
-fno-use-cxa-atexit

# Linker flag: if two definitions still exist, pick the first one
-Wl,-z,muldefs
```

`-fno-use-cxa-atexit` tells G++ not to register global destructors using the
`__cxa_atexit` mechanism (which creates the `__dso_handle` dependency). Safe for a
plugin/mod that doesn't have complex global object lifetimes.

`-Wl,-z,muldefs` is a linker fallback: if the CRT still provides `__dso_handle`,
allow duplicate definitions and use the first occurrence found.

---

## The Complete Working Build Command

Copy and paste this entire block into a Fedora terminal:

```bash
# Step 0: copy source to a location Podman can access
cp -r ~/Downloads/Hodgepodge-master /tmp/hodgepodge-src

podman run --rm \
  -v ~/.minecraft-pi:/root/.minecraft-pi:z \
  -v /tmp/hodgepodge-src:/build:z \
  -w /tmp \
  ubuntu:22.04 bash -c "
    apt-get update -qq &&
    apt-get install -y -qq cmake gcc-arm-linux-gnueabihf \
        g++-arm-linux-gnueabihf make 2>/dev/null &&

    # FIX 3: Comment out conflicting _Float typedefs in ARM headers
    sed -i 's/.*typedef.*_Float32;/ \/\/ &/' \
        /usr/arm-linux-gnueabihf/include/bits/floatn-common.h &&
    sed -i 's/.*typedef.*_Float64;/ \/\/ &/' \
        /usr/arm-linux-gnueabihf/include/bits/floatn-common.h &&
    sed -i 's/.*typedef.*_Float32x;/ \/\/ &/' \
        /usr/arm-linux-gnueabihf/include/bits/floatn-common.h &&
    sed -i 's/.*typedef.*_Float64x;/ \/\/ &/' \
        /usr/arm-linux-gnueabihf/include/bits/floatn-common.h &&

    cp -r /build /tmp/hodgepodge &&
    cd /tmp/hodgepodge &&

    # FIX 2: Patch hardcoded compiler name
    sed -i 's/arm-linux-gnu-gcc/arm-linux-gnueabihf-gcc/g' CMakeLists.txt &&
    sed -i 's/arm-linux-gnu-g++/arm-linux-gnueabihf-g++/g' CMakeLists.txt &&

    rm -rf build && mkdir build && cd build &&
    cmake .. \
      -DCMAKE_SYSTEM_NAME=Linux \
      -DCMAKE_SYSTEM_PROCESSOR=arm \
      -DCMAKE_C_COMPILER=arm-linux-gnueabihf-gcc \
      -DCMAKE_CXX_COMPILER=arm-linux-gnueabihf-g++ \
      -DCMAKE_CXX_FLAGS='-fpermissive -Wno-attributes -fno-use-cxa-atexit' \
      -DCMAKE_SHARED_LINKER_FLAGS='-Wl,--allow-shlib-undefined -Wl,-z,muldefs' \
      -DCMAKE_TRY_COMPILE_TARGET_TYPE=STATIC_LIBRARY &&
    make -j\$(nproc) LDFLAGS='-Wl,-z,muldefs' &&
    cp libredstone.so /root/.minecraft-pi/mods/libredstone.so &&
    echo 'BUILD_SUCCESS' &&
    ls -la /root/.minecraft-pi/mods/libredstone.so
  "
```

---

## CMake Flag Reference

| Flag | Purpose |
|------|---------|
| `-DCMAKE_SYSTEM_NAME=Linux` | Tell CMake we are cross-compiling for Linux |
| `-DCMAKE_SYSTEM_PROCESSOR=arm` | Target architecture; prevents CMake from running test binaries |
| `-DCMAKE_C/CXX_COMPILER=...` | Explicit path to gnueabihf cross-compilers |
| `-DCMAKE_TRY_COMPILE_TARGET_TYPE=STATIC_LIBRARY` | Prevents CMake from trying to link+run a test executable |
| `-fpermissive` | Allow older/looser C++ constructs common in modded Pi code |
| `-Wno-attributes` | Suppress ARM-specific attribute warnings |
| `-fno-use-cxa-atexit` | FIX 4: Removes `__dso_handle` dependency |
| `-Wl,--allow-shlib-undefined` | Allow undefined symbols (resolved at game load time) |
| `-Wl,-z,muldefs` | FIX 4: Allow duplicate symbol definitions |

---

## Verification After Build

### Check Architecture

```bash
file ~/.minecraft-pi/mods/libredstone.so
```

Expected output:
```
libredstone.so: ELF 32-bit LSB shared object, ARM, EABI5 version 1 (SYSV), ...
```

### Launch and Verify In-Game

```bash
~/Applications/minecraft-pi-reborn-3.0.2-amd64.AppImage
```

Confirmed working items after successful build:
- Pistons (sticky and normal)
- Redstone Repeaters
- Redstone Dust
- Redstone Blocks
- Additional Hodgepodge features (conveyor, pedestal, ender pearls, etc.)

---

## Rebuilding After Source Changes

```bash
# Update the /tmp copy if you edited source on the host
rm -rf /tmp/hodgepodge-src
cp -r ~/Downloads/Hodgepodge-master /tmp/hodgepodge-src

# Re-run the full podman build command above
```

---

## Backup

```bash
cp ~/.minecraft-pi/mods/libredstone.so ~/libredstone_backup.so
```

*Build documented after successful compile: `libredstone.so` (187,376 bytes, March 2026)*
