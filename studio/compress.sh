#!/bin/sh
set -eu
mkdir -p build
blender -b --factory-startup --python-exit-code 1 -P studio/watch.py -- web
npx -y @gltf-transform/cli@4.3.0 meshopt build/watch.glb web/public/tempo.glb --level medium
