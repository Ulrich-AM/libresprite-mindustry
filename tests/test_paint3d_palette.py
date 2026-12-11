#!/usr/bin/env python3
"""Compile and exercise the native 3D Paint tone matcher."""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent.parent
SOURCE = r'''
#include "native/paint3d_palette.h"
#include <cassert>
#include <iostream>

using app::tools::Paint3DPaletteDatabase;

int main() {
  auto db = Paint3DPaletteDatabase::defaults();
  assert(db.sets.size() == 2);
  assert(db.remap(0x494D67u, 1) == 0x780F21u);
  assert(db.remap(0x75758Au, 1) == 0xB42222u);
  assert(db.remap(0xA6A6A8u, 1) == 0xD56650u);
  assert(db.remap(0x123456u, 1) == 0xB42222u);
  assert(db.remap(0xFFFFFFu, 0) == 0x75758Au);
  assert(db.remap(0x780F21u, 0) == 0x494D67u);
  assert(db.remap(0xB42222u, 0) == 0x75758Au);
  assert(db.remap(0xD56650u, 0) == 0xA6A6A8u);

  uint32_t parsed=0;
  assert(Paint3DPaletteDatabase::parseHex("#b42222", parsed));
  assert(parsed == 0xB42222u);
  assert(!Paint3DPaletteDatabase::parseHex("#B4222G", parsed));
  assert(!Paint3DPaletteDatabase::parseHex("B4222", parsed));
  assert(!Paint3DPaletteDatabase::parseHex("#FFFF0000", parsed));

  db.sets[0].aliases[0].push_back(0x112233u);
  db.sets[0].aliases[1].push_back(0x444455u);
  db.sets[0].aliases[2].push_back(0x556677u);
  assert(db.remap(0x112233u, 1) == 0x780F21u);
  assert(db.remap(0x444455u, 1) == 0xB42222u);
  assert(db.remap(0x556677u, 1) == 0xD56650u);

  auto encoded = db.serialize();
  auto restored = Paint3DPaletteDatabase::fromString(encoded);
  assert(restored.sets.size() == 2);
  assert(restored.serialize() == encoded);
  assert(restored.remap(0x556677u, 1) == 0xD56650u);
  assert(restored.sets[1].name == "Red Armor");
  assert(Paint3DPaletteDatabase::fromString("malformed").sets.size() == 2);

  auto several = Paint3DPaletteDatabase::fromString(
    "Metal|494D67|75758A|A6A6A8;Armor|780F21|B42222|D56650;Gold|111111|222222|333333");
  assert(several.sets.size() == 3);
  assert(several.remap(0x780F21u, 2) == 0x111111u);
  assert(several.remap(0xB42222u, 2) == 0x222222u);
  assert(several.remap(0xD56650u, 2) == 0x333333u);

  // Upgrade an existing three-tone set to six shades without losing
  // original palette colors. Every shade is a distinct matching slot.
  auto sixGray = Paint3DPaletteDatabase::resizeSet(db.sets[0], 6);
  auto sixRed = Paint3DPaletteDatabase::resizeSet(db.sets[1], 6);
  assert(sixGray.shades.size() == 6);
  assert(sixGray.aliases.size() == 6);
  assert(sixGray.shades.front() == 0x494D67u);
  assert(sixGray.shades.back() == 0xA6A6A8u);
  assert(sixRed.shades.front() == 0x780F21u);
  assert(sixRed.shades.back() == 0xD56650u);

  // Register six custom slots for two materials.
  auto db6 = Paint3DPaletteDatabase::defaults();
  db6.sets[0].shades = {0x101010u, 0x202020u, 0x303030u,
                        0x404040u, 0x505050u, 0x606060u};
  db6.sets[0].aliases.resize(6);
  db6.sets[1].shades = {0xAA0000u, 0xBB0000u, 0xCC0000u,
                        0xDD0000u, 0xEE0000u, 0xFF0000u};
  db6.sets[1].aliases.resize(6);
  for (int i = 0; i < 6; ++i)
    assert(db6.remap(db6.sets[0].shades[i], 1) == db6.sets[1].shades[i]);

  db6.sets[0].aliases[4].push_back(0x777777u);
  assert(db6.remap(0x777777u, 1) == 0xEE0000u);
  // For six slots the first central slot (third shade) is the fallback.
  assert(db6.remap(0x123456u, 1) == 0xCC0000u);
  assert(db6.midtone(0) == 0x303030u);
  assert(db6.serialize().find("|v2|6|") != std::string::npos);
  auto roundtrip6 = Paint3DPaletteDatabase::fromString(db6.serialize());
  assert(roundtrip6.serialize() == db6.serialize());
  assert(roundtrip6.remap(0x777777u, 1) == 0xEE0000u);

  // Three-shade sets coexist with six-shade sets. Indices are mapped
  // by normalized position along the palette, not raw array index.
  db6.sets[0].shades = {0x101010u, 0x303030u, 0x606060u};
  db6.sets[0].aliases.resize(3);
  assert(db6.remap(0x101010u, 1) == 0xAA0000u);
  assert(db6.remap(0x303030u, 1) == 0xDD0000u);
  assert(db6.remap(0x606060u, 1) == 0xFF0000u);
  assert(db6.remap(0xBB0000u, 0) == 0x101010u);
  assert(db6.remap(0xCC0000u, 0) == 0x303030u);
  assert(db6.remap(0xFF0000u, 0) == 0x606060u);

  // Newly expanded palettes retain old midtone recognition as an alias.
  Paint3DPaletteDatabase expanded;
  expanded.sets.push_back(sixGray);
  expanded.sets.push_back(sixRed);
  assert(expanded.remap(0x75758Au, 1) == sixRed.shades[3]);
  assert(expanded.remap(0x494D67u, 1) == 0x780F21u);
  assert(expanded.remap(0xA6A6A8u, 1) == 0xD56650u);

  // Invalid v2 counts or truncated new-format entries fail safely.
  assert(Paint3DPaletteDatabase::fromString("Broken|v2|9|#000000").sets.size() == 2);
  assert(Paint3DPaletteDatabase::fromString("Broken|v2|6|#000000").sets.size() == 2);
  // Legacy databases without aliases remain readable.
  assert(Paint3DPaletteDatabase::fromString(
    "Old|#000000|#808080|#FFFFFF").sets[0].shades.size() == 3);

  std::cout << "3D Paint tone mapping, alias and persistence tests passed\n";
}
'''

def main():
    with tempfile.TemporaryDirectory() as d:
        code = Path(d)/"test.cpp"
        exe = Path(d)/"test.exe"
        code.write_text(SOURCE, encoding="utf-8")
        subprocess.run(["g++", "-std=c++17", "-O2", "-Wall", "-Wextra",
                        "-Werror", "-pedantic", "-I", str(ROOT),
                        str(code), "-o", str(exe)], check=True)
        subprocess.run([str(exe)], check=True)

if __name__ == "__main__":
    main()
