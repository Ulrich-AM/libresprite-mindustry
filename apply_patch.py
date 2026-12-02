#!/usr/bin/env python3
"""Apply Radial4 source changes to a pinned LibreSprite checkout.

The patch fails closed if upstream source anchors change.
"""
from __future__ import annotations

import argparse
import pathlib
import sys

BASE_SHA = "5f8c7ed908245d0663bb2715f1730d76273c032e"

def swap(path, old, new):
    return path, old, new

EDITS = [
    swap("data/pref.xml",
         '    <!-- Bit flags so axes can be combined (bit-ored) freely. ROTATIONAL_180\n         and ROTATIONAL_90 are exclusive: enabling either clears/ignores\n         every other bit. -->',
         '    <!-- Symmetry flags. The rotational modes and RADIAL_4 are exclusive. -->'),
    swap("data/pref.xml",
         '      <value id="ROTATIONAL_90" value="32" />',
         '      <value id="ROTATIONAL_90" value="32" />\n      <value id="RADIAL_4" value="64" />'),
    swap("src/app/tools/symmetry.h",
         '    // Combines any subset of the HORIZONTAL/VERTICAL/DIAGONAL_45/DIAGONAL_135',
         '''    // Four quadrants: horizontal and vertical mirrors, plus
    // their 90-degree rotated counterparts, up to eight copies.
    class Radial4Symmetry : public Symmetry {
    public:
      Radial4Symmetry(int x, int y) : m_x(x), m_y(y) { }
      void generateStrokes(const Stroke& mainStroke, Strokes& strokes,
                           ToolLoop* loop) override;
    private:
      int m_x, m_y;
    };

    // Combines any subset of the HORIZONTAL/VERTICAL/DIAGONAL_45/DIAGONAL_135'''),
    swap("src/app/tools/symmetry.cpp",
         '#include "doc/brush.h"',
         '#include "doc/brush.h"\n#include "doc/sprite.h"'),
    swap("src/app/tools/symmetry.cpp",
         '} // namespace tools\n} // namespace app',
         '''void Radial4Symmetry::generateStrokes(const Stroke& mainStroke, Strokes& strokes,
                                      ToolLoop* loop)
{
  // Preserve brush-anchor parity around even and odd canvas centers.
  const int adjustX = loop->getBrush()->bounds().w % 2 - loop->sprite()->width() % 2;
  const int adjustY = loop->getBrush()->bounds().h % 2 - loop->sprite()->height() % 2;
  Strokes generated(1, mainStroke);

  // H + V makes four mirrored quadrants. Reflecting across one
  // diagonal adds their quarter-turned counterparts.
  auto reflect = [&](const auto& transform) {
    Strokes companions;
    for (const Stroke& src : generated) {
      Stroke transformed;
      for (const auto& pt : src) {
        int x, y;
        transform(pt, x, y);
        transformed.addPoint({x, y, pt.pressure});
      }
      companions.push_back(transformed);
    }
    generated.insert(generated.end(), companions.begin(), companions.end());
  };

  reflect([&](const Stroke::Point& pt, int& x, int& y) {
    x = 2*m_x - pt.x - adjustX;
    y = pt.y;
  });
  reflect([&](const Stroke::Point& pt, int& x, int& y) {
    x = pt.x;
    y = 2*m_y - pt.y - adjustY;
  });
  reflect([&](const Stroke::Point& pt, int& x, int& y) {
    x = m_x - (pt.y - m_y) - adjustX;
    y = m_y - (pt.x - m_x) - adjustY;
  });

  // Prevent duplicate painting along the symmetry axes.
  for (const Stroke& candidate : generated) {
    bool duplicate = false;
    for (const Stroke& existing : strokes) {
      if (candidate.size() != existing.size())
        continue;
      bool equal = true;
      for (int i = 0; i < candidate.size(); ++i) {
        const auto& a = candidate[i];
        const auto& b = existing[i];
        if (a.x != b.x || a.y != b.y || a.pressure != b.pressure) {
          equal = false;
          break;
        }
      }
      if (equal) {
        duplicate = true;
        break;
      }
    }
    if (!duplicate)
      strokes.push_back(candidate);
  }
}

} // namespace tools
} // namespace app'''),
    swap("src/app/ui/editor/tool_loop_impl.cpp",
         '''      if (mode & (int)app::gen::SymmetryMode::ROTATIONAL_180) {
        // Rotational symmetry is exclusive: ignore any other bit that might''',
         '''      if (mode == (int)app::gen::SymmetryMode::RADIAL_4) {
        m_symmetry.reset(new app::tools::Radial4Symmetry(
          m_docPref.symmetry.xAxis(), m_docPref.symmetry.yAxis()));
      }
      else if (mode & (int)app::gen::SymmetryMode::ROTATIONAL_180) {
        // Rotational symmetry is exclusive: ignore any other bit that might'''),
    swap("src/app/ui/context_bar.cpp",
         '#include "doc/remap.h"',
         '#include "doc/remap.h"\n#include "doc/sprite.h"'),
    swap("src/app/ui/context_bar.cpp",
         'SymmetryField() : ButtonSet(7)',
         'SymmetryField() : ButtonSet(8)'),
    swap("src/app/ui/context_bar.cpp",
         '    addItem(theme->parts.rotationalSymmetry90());',
         '    addItem(theme->parts.rotationalSymmetry90());\n    addItem("R4");'),
    swap("src/app/ui/context_bar.cpp",
         '    tooltipManager->addTooltipFor(at(6), "Rotational Symmetry (90\\xc2\\xb0)", BOTTOM);',
         '    tooltipManager->addTooltipFor(at(6), "Rotational Symmetry (90\\xc2\\xb0)", BOTTOM);\n    tooltipManager->addTooltipFor(at(7), "Radial 4: H + V mirrors and 90\\xc2\\xb0 rotations", BOTTOM);'),
    swap("src/app/ui/context_bar.cpp",
         '    at(6)->setSelected(mode == (int)app::gen::SymmetryMode::ROTATIONAL_90);',
         '    at(6)->setSelected(mode == (int)app::gen::SymmetryMode::ROTATIONAL_90);\n    at(7)->setSelected(mode == (int)app::gen::SymmetryMode::RADIAL_4);'),
    swap("src/app/ui/context_bar.cpp",
         '''    else if (item == at(6)) {
      // Also exclusive: it replaces every other flag.
      mode = at(6)->isSelected() ? (int)app::gen::SymmetryMode::ROTATIONAL_90
                                   : (int)app::gen::SymmetryMode::NONE;
    }
    else {''',
         '''    else if (item == at(6)) {
      // Also exclusive: it replaces every other flag.
      mode = at(6)->isSelected() ? (int)app::gen::SymmetryMode::ROTATIONAL_90
                                   : (int)app::gen::SymmetryMode::NONE;
    }
    else if (item == at(7)) {
      mode = at(7)->isSelected() ? (int)app::gen::SymmetryMode::RADIAL_4
                                 : (int)app::gen::SymmetryMode::NONE;
      if (mode == (int)app::gen::SymmetryMode::RADIAL_4) {
        // Center the guides when Radial4 is activated.
        docPref.symmetry.xAxis(doc->sprite()->width()/2);
        docPref.symmetry.yAxis(doc->sprite()->height()/2);
      }
    }
    else {'''),
    swap("src/app/ui/editor/editor.cpp",
         '''    auto symmetryMode = (int)m_docPref.symmetry.mode();
    int x = m_docPref.symmetry.xAxis();''',
         '''    auto symmetryMode = (int)m_docPref.symmetry.mode();
    // Show cross and diagonals for the Radial4 guide overlay.
    const bool radial4 = (symmetryMode == (int)app::gen::SymmetryMode::RADIAL_4);
    if (radial4)
      symmetryMode = (int)app::gen::SymmetryMode::HORIZONTAL |
                     (int)app::gen::SymmetryMode::VERTICAL |
                     (int)app::gen::SymmetryMode::DIAGONAL_45 |
                     (int)app::gen::SymmetryMode::DIAGONAL_135;
    int x = m_docPref.symmetry.xAxis();'''),
    swap("src/app/ui/editor/standby_state.cpp",
         '''    if (mode & (int)app::gen::SymmetryMode::ROTATIONAL_90) {
      handles.push_back(''',
         '''    if ((mode & (int)app::gen::SymmetryMode::ROTATIONAL_90) ||
        mode == (int)app::gen::SymmetryMode::RADIAL_4) {
      handles.push_back('''),
    swap("src/app/ui/editor/editor.cpp",
         '    gfx::Point origin(spriteRect.x + m_zoom.apply(x), spriteRect.y + m_zoom.apply(y));',
         '''    const int halfPixel = m_zoom.apply(1)/2;
    const int offsetX = (radial4 && (m_sprite->width() % 2)) ? halfPixel : 0;
    const int offsetY = (radial4 && (m_sprite->height() % 2)) ? halfPixel : 0;
    gfx::Point origin(spriteRect.x + m_zoom.apply(x) + offsetX,
                      spriteRect.y + m_zoom.apply(y) + offsetY);'''),
    swap("src/app/ui/editor/standby_state.cpp",
         '''    gfx::Point origin = editor->editorToScreen(
      gfx::Point(spriteBounds.x + symmetry.xAxis(), spriteBounds.y + symmetry.yAxis()));''',
         '''    gfx::Point origin = editor->editorToScreen(
      gfx::Point(spriteBounds.x + symmetry.xAxis(), spriteBounds.y + symmetry.yAxis()));
    if (mode == (int)app::gen::SymmetryMode::RADIAL_4) {
      const int halfPixel = editor->zoom().apply(1)/2;
      if (editor->sprite()->width() % 2) origin.x += halfPixel;
      if (editor->sprite()->height() % 2) origin.y += halfPixel;
    }'''),
]

def patch_contents(source: dict[str, str]) -> dict[str, str]:
    modified = dict(source)
    for rel, before, after in EDITS:
        body = modified[rel]
        occurrences = body.count(before)
        if occurrences != 1:
            raise ValueError(
                f"{rel}: expected exactly one occurrence of patch anchor, found {occurrences}"
            )
        modified[rel] = body.replace(before, after, 1)
    return modified

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=pathlib.Path, help="LibreSprite source directory")
    parser.add_argument("--check", action="store_true", help="Validate anchors without modifying files")
    args = parser.parse_args()
    root = args.source.resolve()
    try:
        files = {rel for rel, _, _ in EDITS}
        original = {rel: (root / rel).read_text(encoding="utf-8") for rel in files}
        modified = patch_contents(original)
        if args.check:
            print("All native Radial4 patch anchors verified.")
        else:
            for rel in sorted(files):
                if original[rel] != modified[rel]:
                    (root / rel).write_text(modified[rel], encoding="utf-8")
                    print("patched", rel)
            print("Radial4 installed in LibreSprite source.")
    except (OSError, ValueError) as exc:
        print("ERROR:", exc, file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
