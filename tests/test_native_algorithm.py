"""Compile the exact new C++ transformation against typed stubs."""
from __future__ import annotations

import pathlib
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from apply_patch import EDITS

cpp = next(new for path, _, new in EDITS
           if path.endswith("/symmetry.cpp") and "void Radial4Symmetry" in new)
body = cpp[:cpp.index("\n} // namespace tools")]

HEADER = r'''
#include <vector>
#include <cassert>
#include <algorithm>
#include <set>
#include <utility>
#include <iostream>
namespace app { namespace tools {
struct Stroke {
    struct Point { int x, y; float pressure; };
    std::vector<Point> points;
    void addPoint(Point p) { points.push_back(p); }
    int size() const { return (int)points.size(); }
    const Point& operator[](int i) const { return points.at(i); }
    auto begin() const { return points.begin(); }
    auto end() const { return points.end(); }
};
using Strokes = std::vector<Stroke>;
struct Brush { struct Bounds {int w, h;}; Bounds b; Bounds bounds() const { return b; } };
struct Sprite { int w, h; int width() const {return w;} int height() const {return h;} };
struct ToolLoop { Brush b; Sprite s; Brush* getBrush() {return &b;} Sprite* sprite() {return &s;} };
class Radial4Symmetry {
public:
  Radial4Symmetry(int x, int y):m_x(x),m_y(y){}
  void generateStrokes(const Stroke&, Strokes&, ToolLoop*);
private:
  int m_x, m_y;
};
'''
FOOTER = r'''
}} // app::tools
using namespace app::tools;
static std::set<std::pair<int,int>> orbit(const Strokes& strokes) {
  std::set<std::pair<int,int>> out;
  for (const auto& stroke : strokes) {
    assert(stroke.size()==1);
    assert(stroke[0].pressure==0.75f);
    out.insert({stroke[0].x,stroke[0].y});
  }
  return out;
}
int main() {
  for (int n : {32, 63, 64, 65, 128}) {
    ToolLoop loop{{1,1},{n,n}};
    Radial4Symmetry mode(n/2,n/2);
    Stroke sample;
    sample.addPoint({1, 8, 0.75f});
    Strokes strokes;
    mode.generateStrokes(sample, strokes, &loop);
    auto seen = orbit(strokes);
    assert(strokes.size()==8);
    assert(seen.size()==8);
    const int last=n-1;
    for(const auto& [x,y]:seen) {
      assert(x>=0 && y>=0 && x<n && y<n);
      assert(seen.count({last-x,y})==1);
      assert(seen.count({x,last-y})==1);
      assert(seen.count({last-y,x})==1);
    }
    if(n%2) {
      Stroke center;
      center.addPoint({n/2,n/2,0.75f});
      Strokes centerStrokes;
      mode.generateStrokes(center, centerStrokes, &loop);
      assert(centerStrokes.size()==1);
    }
    std::cout << "passed " << n << "x" << n << "\n";
  }
  {
    ToolLoop loop{{1,1},{64,64}};
    Radial4Symmetry mode(27,19);
    Stroke test;
    test.addPoint({3,4,0.75f});
    Strokes strokes;
    mode.generateStrokes(test,strokes,&loop);
    assert(strokes.size()==8);
  }
  {
    ToolLoop loop{{1,1},{64,64}};
    Radial4Symmetry mode(32,32);
    Stroke path;
    path.addPoint({2,7,0.75f});
    path.addPoint({4,11,0.5f});
    Strokes strokes;
    mode.generateStrokes(path,strokes,&loop);
    assert(strokes.size()==8);
    for (const auto& stroke:strokes) {
      assert(stroke.size()==2);
      assert(stroke[0].pressure==0.75f);
      assert(stroke[1].pressure==0.5f);
    }
  }
  std::cout << "all native geometry tests passed\n";
}
'''

def test_geometry():
    if not shutil.which("g++"):
        raise RuntimeError("g++ is required for geometry tests")
    with tempfile.TemporaryDirectory() as tmp:
        src = pathlib.Path(tmp) / "radial4_geometry.cpp"
        exe = pathlib.Path(tmp) / ("radial4_geometry.exe" if sys.platform == "win32" else "radial4_geometry")
        src.write_text(HEADER + body + FOOTER)
        subprocess.run(["g++", "-std=c++17", "-O2", "-Wall", "-Wextra", "-Werror",
                        "-pedantic", str(src), "-o", str(exe)], check=True)
        subprocess.run([str(exe)], check=True)

if __name__ == "__main__":
    test_geometry()
