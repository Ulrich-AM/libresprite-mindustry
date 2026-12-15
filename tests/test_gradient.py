#!/usr/bin/env python3
from pathlib import Path
import subprocess
import tempfile
ROOT=Path(__file__).resolve().parent.parent
SOURCE=r'''
#include "native/gradient_math.h"
#include <cassert>
#include <cmath>
using namespace app::tools;
int main(){
  GradientOptions o;
  auto near=[](double a,double b){return std::abs(a-b)<1e-9;};
  o.mode=GradientMode::Radial;
  assert(near(gradientTone(o,0,0,10,0),1));
  assert(near(gradientTone(o,5,0,10,0),0.5));
  assert(near(gradientTone(o,0,10,10,0),0));
  o.mode=GradientMode::Linear;
  assert(near(gradientTone(o,5,0,10,0),0.5));
  o.mode=GradientMode::Angular;
  assert(near(gradientTone(o,10,0,10,0),0));
  assert(near(gradientTone(o,-10,0,10,0),1));
  assert(near(gradientTone(o,0,10,10,0),0.5));
  o.mode=GradientMode::Cone;
  assert(near(gradientTone(o,10,0,10,0),1));
  assert(near(gradientTone(o,-10,0,10,0),0));
  o.rotation=90;
  assert(near(gradientTone(o,0,10,10,0),1));
  o.reverse=true;
  assert(near(gradientTone(o,0,10,10,0),0));
  o.reverse=false; o.repeat=2;
  assert(near(gradientTone(o,0,-10,10,0),1));
  std::vector<uint32_t> six={0,0x222222,0x444444,0x666666,0x888888,0xffffff};
  for(int i=0;i<6;++i)
    assert(gradientColor(six,(i+0.5)/6,false)==six[i]);
  assert(gradientColor(six,1,false)==six.back());
  assert(gradientColor({0,0xffffff},0.5,true)==0x808080);
  assert(gradientColor({0,0xffffff},1,true)==0xffffff);
}
'''
with tempfile.TemporaryDirectory() as d:
    cpp=Path(d)/"test.cpp"; exe=Path(d)/"test.exe"
    cpp.write_text(SOURCE)
    subprocess.run(["g++","-std=c++17","-O2","-Wall","-Wextra","-Werror","-I",str(ROOT),str(cpp),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
print("Gradient geometry and palette tests passed")
