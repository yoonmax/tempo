# Studio

The production uses Blender as its modeling and animation source. The scene uses millimetres, with the crystal facing +Z and twelve o'clock along +Y. Run the following from the repository root.

## Packed scene and stills

Open `tempo.blend` from the Blender release archive to inspect its 70 animated assemblies and camera. The text font and floating-point studio environment are packed. The source generator also builds everything from a clean startup file.

The reference workstation used Blender 5.3, Apple silicon, macOS, Xcode Command Line Tools, Node 26, Python 3 and FFmpeg 9.1. Install Blender with the `blender` executable on PATH. The GPU setting defaults to Metal. Use `GPU=CUDA`, `GPU=OPTIX` or `GPU=CPU` to select another Cycles device.

```sh
# Low-resolution Cycles lighting proofs and individual timeline samples (seconds)
sh studio/run.sh
W=960 SPP=8 sh studio/run.sh 2 7 11 21 24.5 26.5 29 32 37.25 44

# Save the full keyframed scene, then inspect the packed file
W=3840 SPP=48 sh studio/run.sh save
blender -b --factory-startup build/tempo.blend --python-exit-code 1 -P studio/check_model.py

# Five independent Cycles photographs, with the portrait last
W=2560 SPP=16 sh studio/run.sh stills hero macro assembly detail portrait
uv run --with pillow python studio/photos.py
```

With Pillow already installed, `python3 studio/photos.py` is sufficient. The gallery preserves an earlier studio sitting. The final film has a wider exploded camera, revised link spacing, a thicker satin bezel insert and a darker finish on the plate. Regenerating photographs uses that final geometry. Results may also vary with the Cycles device and denoiser.

## Release film

```sh
sh studio/run.sh metal
python3 studio/check_cache.py
sh studio/compile.sh
build/render 3840 0 2700 1 film/public/frames 4
cd film
npm ci
npm run render -- --4k
node check.mjs out/tempo.mp4
node check.mjs out/tempo-2160p-master.mov
```

The Metal path requires macOS and a GPU supporting memoryless render targets. `cache.py` writes fully evaluated Blender vertices, split normals, material parameters, animation matrices and camera data. `render.mm` streams the same geometry to the GPU for all 2,700 frames. It uses reversed depth, four coverage samples per pixel and a separate shadow pass. The shader approximates the Cycles studio with analytic reflections, brushed microstructure, Fresnel glass, contact shading and lens blur. It rasterizes every frame natively at the requested size. The JPEG plates are high-quality 8-bit intermediates. The final master uses a 10-bit HEVC encode.

The 60 fps camera, lighting and mechanical transforms come directly from `pose(t)` in seconds. A 90° shutter integrates three subframe evaluations in linear light, with nine during the balance close-up from 7 to 13 seconds and five during the screw insert from 26 to 28 seconds. Exposure samples are clamped at cuts. The renderer evaluates 10,500 samples for the complete film. To verify the original choreography with an archived 24 fps cache, use `python3 studio/check_cache.py --previous path/to/old/watch.bin`. It checks all 540 common timestamps and the original geometry.

The renderer arguments are width, first frame, exclusive end, stride, output folder and sample count. To resume, set the first frame to the next missing index. For a test use `build/render 960 0 2700 120 build 4`. For an alternative path-traced version on other platforms use `W=3840 SPP=48 sh studio/run.sh plates 0 2700` in place of the first three commands. The Cycles lighting and focus will differ from the Metal grade. On a smaller machine, choose width 1920 and omit the 4K flag when encoding.

See the [edit notes](../film/README.md) for Studio and compositing and the [sound notes](../audio/README.md) for the score, effects and exact timing. Extract the portfolio thumbnail from the web print with `ffmpeg -ss 43.5 -i film/out/tempo.mp4 -frames:v 1 -q:v 1 thumbnail.jpg`.

## Movement and web export

`watch.py` constructs wheel profiles around a 0.2 mm module. The central 30-tooth wheel drives the 51- and 37-tooth wheels. The 51 engages a 22, and the 37 engages a 27 and a 36. At each contact, the pitch radii add to the axle distance. The wheel phases differ by half a tooth and the angular velocities obey the inverse, negative tooth-count ratio. The model check samples this relationship in the saved file. It also checks scale, hand pivots, cutaway visibility and offsets before and after assembly.

The barrel, jeweled bridges and balance represent a simplified display movement. The arbor stack, tooth flanks, winding mechanism and oscillator are artistic approximations. The train runs on an accelerated animation clock, while the central seconds hand has six steps per second starting at 37.25 s. There is no escapement simulation or precision claim.

```sh
sh studio/compress.sh
```

This command builds a separate, reduced-detail mesh, converts the lettering, joins pieces by pivot and encodes the glTF with Meshopt. The exported extras carry the displacements, timing and angular speeds used by the interactive scene. The [site guide](../web/README.md) covers browser testing.
