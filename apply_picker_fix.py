#!/usr/bin/env python3
"""Fix LibreSprite's HSV V value being calculated as 0..255 luminance."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

EDITS = [
    ("src/app/color.cpp",
     """    case Color::RgbType:
      return rgb_luma(m_value.rgb.r, m_value.rgb.g, m_value.rgb.b);

    case Color::HsvType:
      return rgb_luma(getRed(), getGreen(), getBlue());""",
     """    case Color::RgbType:
      // HSV value is the largest channel, expressed from 0 to 100.
      return 100.0 * Hsv(Rgb(m_value.rgb.r,
                             m_value.rgb.g,
                             m_value.rgb.b)).value();

    case Color::HsvType:
      return m_value.hsv.v;"""),
    ("src/app/color.cpp",
     """        return rgba_luma(c);
      }
      else
        return 0.0;
    }

  }

  ASSERT(false);
  return -1.0;
}

int Color::getGray() const""",
     """        return 100.0 * Hsv(Rgb(rgba_getr(c),
                               rgba_getg(c),
                               rgba_getb(c))).value();
      }
      else
        return 0.0;
    }

  }

  ASSERT(false);
  return -1.0;
}

int Color::getGray() const"""),
    ("src/app/color_tests.cpp",
     """TEST(Color, fromString)
{""",
     """TEST(Color, hsvValueUsesCorrectScale)
{
  // An RGB value of 100 should map to about 39% HSV brightness,
  // rather than a luminance value on the 0..255 scale.
  EXPECT_NEAR(100.0 * 100.0 / 255.0,
              Color::fromRgb(100, 94, 94).getValue(), 0.1);
  EXPECT_EQ(39, Color::fromHsv(0, 7, 39).getValue());
  EXPECT_EQ(100, Color::fromHsv(60, 5, 100).getValue());
  EXPECT_NEAR(100.0, Color::fromRgb(255, 0, 0).getValue(), 0.1);
  EXPECT_NEAR(0.0, Color::fromRgb(0, 0, 0).getValue(), 0.1);
}

TEST(Color, fromString)
{""")
]

def patch_contents(originals: dict[str, str]) -> dict[str, str]:
    modified = dict(originals)
    for path, old, new in EDITS:
        matches = modified[path].count(old)
        if matches != 1:
            raise ValueError(f"{path}: expected exactly one anchor, got {matches}")
        modified[path] = modified[path].replace(old, new, 1)
    return modified

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    root = args.source.resolve()
    try:
        originals = {p: (root / p).read_text(encoding="utf-8")
                     for p, _, _ in EDITS}
        result = patch_contents(originals)
        if not args.check:
            for path in sorted(result):
                (root / path).write_text(result[path], encoding="utf-8")
                print("patched", path)
        else:
            print("HSV V/indicator patch anchors verified")
    except (OSError, ValueError) as e:
        print("ERROR:", e, file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
