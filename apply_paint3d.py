#!/usr/bin/env python3
"""Apply the native palette-aware 3D Paint extension to patched LibreSprite."""
from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import sys

EDITS = [
    (
        "data/pref.xml",
        '    <section id="symmetry_mode">\n      <option id="enabled" type="bool" default="true" />\n    </section>\n  </global>',
        '''    <section id="symmetry_mode">
      <option id="enabled" type="bool" default="true" />
    </section>
    <section id="paint3d">
      <option id="enabled" type="bool" default="false" />
      <option id="selected_set" type="int" default="1" />
      <option id="palette_data" type="std::string" default="&quot;Gray Metal|#494D67|#75758A|#A6A6A8;Red Armor|#780F21|#B42222|#D56650&quot;" />
    </section>
  </global>'''
    ),
    (
        "src/app/ui/editor/tool_loop_impl.cpp",
        '#include "app/tools/ink.h"',
        '#include "app/tools/ink.h"\n#include "app/tools/paint3d_ink.h"'
    ),
    (
        "src/app/ui/editor/tool_loop_impl.cpp",
        '    // Ignore opacity for these inks',
        '''    // Enable palette-aware drawing only for ordinary paint inks on RGB sprites.
    // The eraser, effects, selection, and indexed/grayscale tools are untouched.
    if (Preferences::instance().paint3d.enabled() &&
        m_sprite->pixelFormat() == IMAGE_RGB &&
        m_ink->isPaint() &&
        !m_ink->isEraser() &&
        !m_ink->isEffect()) {
      m_ink.reset(new tools::Paint3DInk(
        Preferences::instance().paint3d.paletteData(),
        Preferences::instance().paint3d.selectedSet()));
    }

    // Ignore opacity for these inks'''
    ),
    (
        "src/app/ui/context_bar.h",
        '    class SymmetryOptionsField;',
        '''    class SymmetryOptionsField;
    class Paint3DToggleField;
    class Paint3DSetField;
    class Paint3DEditField;'''
    ),
    (
        "src/app/ui/context_bar.h",
        '    SymmetryOptionsField* m_symmetryOptions;',
        '''    SymmetryOptionsField* m_symmetryOptions;
    Paint3DToggleField* m_paint3dToggle;
    Paint3DSetField* m_paint3dSet;
    Paint3DEditField* m_paint3dEdit;'''
    ),
    (
        "src/app/ui/context_bar.cpp",
        '#include "app/ui/context_bar.h"',
        '#include "app/ui/context_bar.h"\n#include "app/tools/paint3d_palette.h"'
    ),
    (
        "src/app/ui/context_bar.cpp",
        '#include "ui/button.h"',
        '#include "ui/alert.h"\n#include "ui/button.h"\n#include "ui/entry.h"\n#include "ui/window.h"'
    ),
    (
        "src/app/ui/context_bar.cpp",
        '\n\nContextBar::ContextBar()\n',
        '\n\n#include "app/ui/paint3d_ui.inc"\n\nContextBar::ContextBar()\n'
    ),
    (
        "src/app/ui/context_bar.cpp",
        '  addChild(m_inkShades = new InkShadesField());',
        '''  addChild(m_inkShades = new InkShadesField());
  addChild(m_paint3dToggle = new Paint3DToggleField());
  addChild(m_paint3dSet = new Paint3DSetField());
  addChild(m_paint3dEdit = new Paint3DEditField(m_paint3dSet));'''
    ),
    (
        "src/app/ui/context_bar.cpp",
        '  tooltipManager->addTooltipFor(m_inkShades, "Shades", BOTTOM);',
        '''  tooltipManager->addTooltipFor(m_inkShades, "Shades", BOTTOM);
  tooltipManager->addTooltipFor(m_paint3dToggle, "3D Paint: preserve source shadow, midtone and highlight", BOTTOM);
  tooltipManager->addTooltipFor(m_paint3dSet, "Target palette for 3D Paint", BOTTOM);
  tooltipManager->addTooltipFor(m_paint3dEdit, "Create and edit 3D Paint palette sets", BOTTOM);'''
    ),
    (
        "src/app/ui/context_bar.cpp",
        '  m_inkShades->setVisible(hasInkShades);',
        '''  m_inkShades->setVisible(hasInkShades);
  // The first version uses exact RGB colors, not palette indices.
  bool paint3dRgb = UIContext::instance()->activeDocument() &&
    UIContext::instance()->activeDocument()->sprite()->pixelFormat() == IMAGE_RGB;
  m_paint3dToggle->setVisible(hasInk && paint3dRgb);
  m_paint3dToggle->setSelected(preferences.paint3d.enabled());
  m_paint3dSet->setVisible(hasInk && paint3dRgb);
  m_paint3dSet->refresh();
  m_paint3dEdit->setVisible(hasInk && paint3dRgb);'''
    )
]

NATIVE_FILES = [
    ("native/paint3d_palette.h", "src/app/tools/paint3d_palette.h"),
    ("native/paint3d_ink.h", "src/app/tools/paint3d_ink.h"),
    ("native/paint3d_ui.inc", "src/app/ui/paint3d_ui.inc"),
]

def patch_contents(files: dict[str, str]) -> dict[str, str]:
    result = files.copy()
    for path, old, new in EDITS:
        body = result[path]
        if body.count(old) != 1:
            raise ValueError(f"{path}: expected exactly one source anchor, found {body.count(old)}: {old[:80]!r}")
        result[path] = body.replace(old, new, 1)
    return result

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    src = args.source.resolve()
    here = Path(__file__).resolve().parent
    try:
        originals = {rel: (src / rel).read_text(encoding="utf-8")
                     for rel, _, _ in EDITS}
        patched = patch_contents(originals)
        for from_path, to_path in NATIVE_FILES:
            if not (here / from_path).is_file():
                raise FileNotFoundError(here / from_path)
            if not args.check and (src / to_path).exists():
                raise ValueError(f"already installed: {to_path}")
        if not args.check:
            for rel in sorted(patched):
                (src / rel).write_text(patched[rel], encoding="utf-8")
                if patched[rel] != originals[rel]:
                    print("patched", rel)
            for from_path, to_path in NATIVE_FILES:
                dest = src / to_path
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(here / from_path, dest)
                print("installed", to_path)
        else:
            print("All 3D Paint patch anchors verified.")
    except (OSError, ValueError) as exc:
        print("ERROR:", exc, file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
