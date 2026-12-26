#!/bin/sh
set -eu
mkdir -p build
clang++ -O3 -std=c++17 -fobjc-arc -framework Metal -framework Foundation -framework ImageIO -framework CoreGraphics studio/render.mm -o build/render
