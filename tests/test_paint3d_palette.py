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
