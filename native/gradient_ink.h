// gradient ink uses the ordinary tool-loop destination and undo transaction
#pragma once
#include "app/tools/gradient_math.h"
#include "app/tools/ink.h"
#include "app/tools/tool_loop.h"
#include "app/tools/stroke.h"
#include "doc/image.h"
#include "doc/mask.h"
#include "doc/sprite.h"
#include "doc/color.h"
#include "gfx/region.h"

namespace app { namespace tools {
class GradientInk : public Ink {
public:
  explicit GradientInk(const GradientOptions& options) : m_options(options) {}
  Ink* clone() override { return new GradientInk(*this); }
  bool isPaint() const override { return true; }
  void inkHline(int,int,int,ToolLoop*) override {}
  void render(ToolLoop* loop, const Stroke& stroke, gfx::Region& dirty) {
    if (stroke.size() < 2) return;
    const auto& a=stroke[0];
    const auto& b=stroke[1];
    const double dx=double(b.x)-a.x,dy=double(b.y)-a.y;
    const double r=gradientRadius(dx,dy);
    const gfx::Rect canvas(0,0,loop->sprite()->width(),loop->sprite()->height());
    // Validate and restore the old preview, even if the new circle shrinks.
    dirty=gfx::Region(canvas);
    loop->validateSrcImage(dirty);
    loop->invalidateDstImage();
    loop->validateDstImage(dirty);
    const doc::Image* src=loop->getSrcImage();
    doc::Image* dst=loop->getDstImage();
    if (!src || !dst || dst->pixelFormat()!=doc::IMAGE_RGB) return;
    const auto origin=loop->getCelOrigin();
    const doc::Mask* mask=loop->useMask()?loop->getMask():nullptr;
    const doc::Image* bitmap=mask?mask->bitmap():nullptr;
    const bool circle=m_options.scope==1 || (m_options.scope==0 && !mask);
    for (int y=0;y<canvas.h;++y) {
      const int iy=y-origin.y;
      if (iy<0 || iy>=dst->height()) continue;
      for (int x=0;x<canvas.w;++x) {
        const int ix=x-origin.x;
        if (ix<0 || ix>=dst->width()) continue;
        if (mask) {
          const auto& mb=mask->bounds();
          if (!mb.contains(gfx::Point(x,y))) continue;
          if (bitmap) {
            const int mx=x-mb.x,my=y-mb.y;
            if (mx<0 || my<0 || mx>=bitmap->width() || my>=bitmap->height() ||
                !bitmap->getPixel(mx,my)) continue;
          }
        }
        const double px=double(x)-a.x,py=double(y)-a.y;
        if (circle && std::hypot(px,py)>r) continue;
        int alpha=255;
        if (m_options.opaqueOnly) {
          if (ix>=src->width() || iy>=src->height()) continue;
          alpha=doc::rgba_geta(src->getPixel(ix,iy));
          if (!alpha) continue;
        }
        const uint32_t c=gradientColor(m_options.colors,
          gradientTone(m_options,px,py,dx,dy),m_options.smooth);
        dst->putPixel(ix,iy,doc::rgba((c>>16)&255,(c>>8)&255,c&255,alpha));
      }
    }
    loop->updateDirtyArea();
  }
private:
  GradientOptions m_options;
};
}} // namespace app::tools
