// gradient math independent of the editor
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

namespace app { namespace tools {
enum class GradientMode { Linear, Radial, Angular, Cone };
struct GradientOptions {
  bool enabled = false;
  GradientMode mode = GradientMode::Cone;
  bool smooth = false;
  bool reverse = false;
  bool opaqueOnly = false;
  bool useMaterial = true;
  int scope = 0; // selection or circle, circle, canvas
  int repeat = 1;
  double rotation = 0;
  double falloff = 1;
  std::vector<uint32_t> colors{0x303044u,0x494D67u,0x60647Bu,0x75758Au,0xA6A6A8u,0xD5D5DAu};
};

inline GradientOptions& gradientOptions() {
  static GradientOptions options;
  return options;
}
inline double gradientRadius(double dx, double dy) {
  return std::max(0.5, std::hypot(dx,dy));
}
inline double gradientTone(const GradientOptions& o, double x, double y,
                           double dx, double dy) {
  constexpr double pi = 3.14159265358979323846;
  const double r = gradientRadius(dx,dy);
  const double angle = std::atan2(dy,dx) + o.rotation*pi/180.0;
  double t = 0;
  switch(o.mode) {
    case GradientMode::Linear:
      t = (x*std::cos(angle)+y*std::sin(angle))/r;
      break;
    case GradientMode::Radial:
      t = 1.0-std::hypot(x,y)/r;
      break;
    case GradientMode::Angular: {
      double f = (std::atan2(y,x)-angle)/(2*pi)*o.repeat;
      f -= std::floor(f);
      t = 1.0-std::abs(2.0*f-1.0);
      break;
    }
    case GradientMode::Cone:
      t = (1.0+std::cos((std::atan2(y,x)-angle)*o.repeat))/2.0;
      break;
  }
  t = std::pow(std::clamp(t,0.0,1.0),std::max(0.01,o.falloff));
  return o.reverse ? 1.0-t : t;
}
inline uint32_t gradientColor(const std::vector<uint32_t>& colors,double t,bool smooth) {
  if (colors.empty()) return 0;
  t = std::clamp(t,0.0,1.0);
  const int n = int(colors.size());
  if (!smooth) return colors[std::min(n-1,int(t*n))];
  const double p = t*(n-1);
  const int a = int(p), b = std::min(n-1,a+1);
  const double f = p-a;
  uint32_t out=0;
  for (int shift : {16,8,0}) {
    const double ca=(colors[a]>>shift)&255u, cb=(colors[b]>>shift)&255u;
    out |= uint32_t(std::lround(ca+(cb-ca)*f))<<shift;
  }
  return out;
}
}} // namespace app::tools
