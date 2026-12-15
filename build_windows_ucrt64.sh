#!/usr/bin/env bash
# Run in the MSYS2 UCRT64 terminal on Windows.
set -euo pipefail
if [[ "$MSYSTEM" != "UCRT64" ]]; then
  echo "Open MSYS2 UCRT64 to build Radial4." >&2
  exit 1
fi

ROOT="$(cd "$(dirname "$0")" && pwd)"
SRC="$ROOT/LibreSprite-radial4-source"
REVISION="5f8c7ed908245d0663bb2715f1730d76273c032e"

pacman -S --needed --noconfirm \
  base-devel git python \
  mingw-w64-ucrt-x86_64-nodejs \
  mingw-w64-ucrt-x86_64-gcc \
  mingw-w64-ucrt-x86_64-cmake \
  mingw-w64-ucrt-x86_64-make \
  mingw-w64-ucrt-x86_64-openssl \
  mingw-w64-ucrt-x86_64-freetype \
  mingw-w64-ucrt-x86_64-giflib \
  mingw-w64-ucrt-x86_64-libjpeg-turbo \
  mingw-w64-ucrt-x86_64-libpng \
  mingw-w64-ucrt-x86_64-libwebp \
  mingw-w64-ucrt-x86_64-pixman \
  mingw-w64-ucrt-x86_64-SDL2 \
  mingw-w64-ucrt-x86_64-sdl3 \
  mingw-w64-ucrt-x86_64-SDL2_image \
  mingw-w64-ucrt-x86_64-tinyxml2 \
  mingw-w64-ucrt-x86_64-zlib \
  mingw-w64-ucrt-x86_64-libarchive

python3 "$ROOT/tests/test_patch_application.py"
python3 "$ROOT/tests/test_native_algorithm.py"
python3 "$ROOT/tests/test_paint3d_palette.py"
python3 "$ROOT/tests/test_gradient.py"
python3 "$ROOT/tests/test_bundle_windows.py"
mkdir -p "$ROOT/packaging-preflight"
g++ -std=c++17 $(pkg-config --cflags sdl2 pixman-1) "$ROOT/tests/windows_packaging_probe.cpp" -o "$ROOT/packaging-preflight/probe.exe" $(pkg-config --libs sdl2 pixman-1)
python3 "$ROOT/bundle_windows.py" "$ROOT/packaging-preflight" --runtime "$(cygpath -am /ucrt64/bin)"

if [[ ! -d "$SRC/.git" ]]; then
  git clone --recursive https://github.com/LibreSprite/LibreSprite.git "$SRC"
fi
if [[ "$(git -C "$SRC" rev-parse HEAD)" != "$REVISION" ]]; then
  if [[ -n "$(git -C "$SRC" status --porcelain)" ]]; then
    echo "Source already has edits; rename $SRC before retrying." >&2
    exit 1
  fi
  git -C "$SRC" checkout --detach "$REVISION"
fi
git -C "$SRC" submodule update --init --recursive

if ! grep -q 'value id="RADIAL_4"' "$SRC/data/pref.xml"; then
  python3 "$ROOT/apply_patch.py" "$SRC" --check
  python3 "$ROOT/apply_patch.py" "$SRC"
fi
if [[ ! -f "$SRC/src/app/tools/paint3d_palette.h" ]]; then
  python3 "$ROOT/apply_paint3d.py" "$SRC" --check
  python3 "$ROOT/apply_paint3d.py" "$SRC"
fi

if [[ ! -f "$SRC/src/app/tools/gradient_math.h" ]]; then
  python3 "$ROOT/apply_gradient.py" "$SRC" --check
  python3 "$ROOT/apply_gradient.py" "$SRC"
fi

cmake -S "$SRC" -B "$SRC/build" -G "Unix Makefiles" -DCMAKE_BUILD_TYPE=Release
cmake --build "$SRC/build" --target libresprite --parallel 4

EXE="$SRC/build/bin/libresprite.exe"
test -f "$EXE"
rm -f "$SRC/build/bin/gen.exe"
python3 "$ROOT/bundle_windows.py" "$SRC/build/bin" --runtime "$(cygpath -am /ucrt64/bin)"
test -s "$SRC/build/bin/libpixman-1-0.dll"

python3 - "$SRC/build/bin" "$ROOT/Radial4-Windows.zip" <<'PY'
from pathlib import Path
import sys, zipfile
source, output = map(Path, sys.argv[1:])
assert (source / "SDL3.dll").is_file(), "SDL3 runtime must ship with the portable app"
with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for file in source.rglob("*"):
        if file.is_file():
            z.write(file, "Radial4-Windows/" + file.relative_to(source).as_posix())
    license_file = source.parent.parent / "LICENSE.txt"
    if license_file.exists():
        z.write(license_file, "Radial4-Windows/LICENSE.txt")
print("Wrote", output)
PY
echo "Built Radial4-Windows.zip"
