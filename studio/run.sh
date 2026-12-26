#!/bin/sh
set -eu
mkdir -p build film/public/frames
blender -b --factory-startup --python-exit-code 1 -P studio/watch.py -- "$@"
