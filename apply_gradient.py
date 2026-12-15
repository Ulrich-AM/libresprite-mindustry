#!/usr/bin/env python3
"""Install the gradient mode after the 3D Paint patch."""
from pathlib import Path
import argparse
import shutil

EDITS = [
 ("src/app/ui/context_bar.h", "    class Paint3DEditField;", "    class Paint3DEditField;\n    class GradientField;"),
 ("src/app/ui/context_bar.h", "    Paint3DEditField* m_paint3dEdit;", "    Paint3DEditField* m_paint3dEdit;\n    GradientField* m_gradient;"),
 ("src/app/ui/context_bar.cpp", '#include "app/tools/paint3d_palette.h"', '#include "app/tools/paint3d_palette.h"\n#include "app/tools/gradient_math.h"'),
 ("src/app/ui/context_bar.cpp", '#include "app/ui/paint3d_ui.inc"', '#include "app/ui/paint3d_ui.inc"\n#include "app/ui/gradient_ui.inc"'),
 ("src/app/ui/context_bar.cpp", "  addChild(m_paint3dEdit = new Paint3DEditField(m_paint3dSet));", "  addChild(m_paint3dEdit = new Paint3DEditField(m_paint3dSet));\n  addChild(m_gradient = new GradientField());"),
 ("src/app/ui/context_bar.cpp", "  m_paint3dEdit->setVisible(hasInk && paint3dRgb);", '  m_paint3dEdit->setVisible(hasInk && paint3dRgb);\n  m_gradient->setVisible(tool && tool->getId() == "line" && paint3dRgb);'),
 ("src/app/ui/editor/tool_loop_impl.cpp", '#include "app/tools/paint3d_ink.h"', '#include "app/tools/paint3d_ink.h"\n#include "app/tools/gradient_ink.h"'),
 ("src/app/ui/editor/tool_loop_impl.cpp", "    ASSERT(m_context->activeDocument() == m_editor->document());", """    ASSERT(m_context->activeDocument() == m_editor->document());
    // Only real left-button Line strokes use the custom gradient.
    // Brush cursor preview loops keep their normal ink.
    if (tools::gradientOptions().enabled && m_tool->getId() == "line" &&
        m_button == tools::ToolLoop::Left && m_sprite->pixelFormat() == IMAGE_RGB &&
        m_ink->isPaint() && !m_ink->isEraser() && !m_ink->isEffect()) {
      auto options = tools::gradientOptions();
      if (options.useMaterial) {
        auto& pref = Preferences::instance().paint3d;
        auto db = tools::Paint3DPaletteDatabase::fromString(pref.paletteData());
        int index = pref.selectedSet();
        if (index < 0 || index >= (int)db.sets.size()) index = 0;
        options.colors = db.sets[index].shades;
      }
      m_ink.reset(new tools::GradientInk(options));
      m_symmetry.reset();
    }"""),
 ("src/app/tools/tool_loop_manager.cpp", '#include "app/tools/ink.h"', '#include "app/tools/ink.h"\n#include "app/tools/gradient_ink.h"'),
 ("src/app/tools/tool_loop_manager.cpp", "  // Calculate the area to be updated in all document observers.", """  if (auto* gradient = dynamic_cast<GradientInk*>(m_toolLoop->getInk())) {
    gradient->render(m_toolLoop, main_stroke, m_dirtyArea);
    return;
  }

  // Calculate the area to be updated in all document observers."""),
]
FILES = [
 ("native/gradient_math.h", "src/app/tools/gradient_math.h"),
 ("native/gradient_ink.h", "src/app/tools/gradient_ink.h"),
 ("native/gradient_ui.inc", "src/app/ui/gradient_ui.inc"),
]
def main():
    p=argparse.ArgumentParser()
    p.add_argument("source",type=Path)
    p.add_argument("--check",action="store_true")
    args=p.parse_args()
    root=args.source
    here=Path(__file__).resolve().parent
    bodies={}
    for path,before,after in EDITS:
        body=bodies.get(path,(root/path).read_text(encoding="utf-8"))
        if body.count(before)!=1:
            raise RuntimeError(f"{path}: expected one anchor: {before[:80]}")
        bodies[path]=body.replace(before,after,1)
    for src,dest in FILES:
        assert (here/src).is_file()
        assert not (root/dest).exists()
    if not args.check:
        for path,body in bodies.items():
            (root/path).write_text(body,encoding="utf-8")
        for src,dest in FILES:
            shutil.copyfile(here/src,root/dest)
    print("Gradient patch checked" if args.check else "Gradient patch installed")
if __name__=="__main__":
    main()
