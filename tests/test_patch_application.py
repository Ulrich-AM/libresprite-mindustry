"""Verify deterministic and strict patch anchor replacements."""
from __future__ import annotations

import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from apply_patch import EDITS, patch_contents


def test_patch():
    fixtures = {}
    for path, old, new in EDITS:
        fixtures.setdefault(path, []).append(old)
    input_files = {path: "\n\n".join(anchors) for path, anchors in fixtures.items()}
    patched = patch_contents(input_files)
    for path, _, new in EDITS:
        assert patched[path].count(new) == 1, path
    assert "RADIAL_4" in patched["data/pref.xml"]
    assert 'addItem("R4")' in patched["src/app/ui/context_bar.cpp"]
    assert "Radial4Symmetry" in patched["src/app/ui/editor/tool_loop_impl.cpp"]
    try:
        patch_contents({**input_files, "src/app/tools/symmetry.h": ""})
    except ValueError:
        pass
    else:
        raise AssertionError("patch did not reject a missing source anchor")


if __name__ == "__main__":
    test_patch()
    print("patch transformation tests passed")
