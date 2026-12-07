"""Static regression guards for code paths implicated in intermittent crashes."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

ui = (ROOT / "native/paint3d_ui.inc").read_text(encoding="utf-8")
ink = (ROOT / "native/paint3d_ink.h").read_text(encoding="utf-8")

def main():
    # The combobox popup shares its items with the parent combobox.
    assert "stored == m_cachedPaletteData" in ui
    assert ui.index("closeListBox();") < ui.index("removeAllItems();")
    assert "m_refreshing = true;" in ui
    assert "m_cachedPaletteData = stored;" in ui

    # Source/destination dimensions are not guaranteed to be identical.
    assert "x < src->width()" in ink
    assert "y < src->height()" in ink
    assert "insideSource ? src->getPixel(x, y)" in ink
    assert "m_database.midtone(m_activeSet)" in ink

    print("3D Paint crash regression guards passed")

if __name__ == "__main__":
    main()
