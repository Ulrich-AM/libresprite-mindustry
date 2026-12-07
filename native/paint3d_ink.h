//native 3d paint ink for rgb sprites
#pragma once

#include "app/tools/ink.h"
#include "app/tools/paint3d_palette.h"
#include "app/tools/tool_loop.h"
#include "doc/color.h"
#include "doc/image.h"
#include "doc/mask.h"
#include "doc/sprite.h"

namespace app {
namespace tools {

class Paint3DInk : public Ink {
public:
  Paint3DInk(const std::string& paletteData, int activeSet)
    : m_database(Paint3DPaletteDatabase::fromString(paletteData))
    , m_activeSet(activeSet) {
  }

  Ink* clone() override { return new Paint3DInk(*this); }
  bool isPaint() const override { return true; }

  void inkHline(int x1, int y, int x2, ToolLoop* loop) override {
    const doc::Image* src = loop->getSrcImage();
    doc::Image* dst = loop->getDstImage();
    if (!src || !dst || y < 0 || y >= dst->height())
      return;

    if (x1 < 0) x1 = 0;
    if (x2 >= dst->width()) x2 = dst->width()-1;
    if (x1 > x2)
      return;

    const doc::Mask* mask = loop->useMask() ? loop->getMask() : nullptr;
    gfx::Point maskOrigin(0, 0);
    const doc::Image* maskBitmap = nullptr;
    if (mask) {
      maskOrigin = loop->getMaskOrigin();
      const auto& bounds = mask->bounds();
      if (y < maskOrigin.y || y >= maskOrigin.y + bounds.h)
        return;
      if (x1 < maskOrigin.x) x1 = maskOrigin.x;
      if (x2 >= maskOrigin.x + bounds.w) x2 = maskOrigin.x + bounds.w - 1;
      if (x1 > x2)
        return;
      maskBitmap = mask->bitmap();
    }

    for (int x = x1; x <= x2; ++x) {
      if (maskBitmap &&
          !maskBitmap->getPixel(x-maskOrigin.x, y-maskOrigin.y))
        continue;

      // The destination canvas may be expanded around a partially
      // populated cel. Never read outside its source image.
      const bool insideSource =
        (x >= 0 && x < src->width() &&
         y >= 0 && y < src->height());
      const auto source = insideSource ? src->getPixel(x, y) : 0u;

      // Transparent or unavailable source pixels use the target midtone.
      const uint32_t rgb =
        ((uint32_t)doc::rgba_getr(source) << 16) |
        ((uint32_t)doc::rgba_getg(source) << 8) |
         (uint32_t)doc::rgba_getb(source);
      const uint32_t result = (insideSource && doc::rgba_geta(source)) ?
        m_database.remap(rgb, m_activeSet) :
        m_database.midtone(m_activeSet);
      dst->putPixel(x, y, doc::rgba(
        (result >> 16) & 0xFF,
        (result >> 8) & 0xFF,
         result & 0xFF,
        255));
    }
  }

private:
  Paint3DPaletteDatabase m_database;
  int m_activeSet;
};

} // namespace tools
} // namespace app
