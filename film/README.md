# TEMPO film

The Remotion composition runs at 60 fps for exactly 2,700 frames. It previews the Blender plates with the light slit, the transitions, the typography and the synchronized stereo bounce. Cormorant Garamond comes from the pinned Fontsource package, with the [Cormorant license](../web/public/licenses/cormorant-garamond.txt) retained in the site.

## Reproduce the edit

Use Node.js 24.2 or newer and FFmpeg with FFprobe, libx264 and either Apple VideoToolbox or 10-bit libx265. Run the following in this directory.

```sh
npm ci
npm run typecheck
npm run studio
```

Generate the animation using the repository's Blender instructions before previewing. The input files are contiguous `public/frames/0000.jpg` through `public/frames/2699.jpg`. The scripts stage the local font and `../audio/tempo.wav` in the ignored public directory. The Studio preview is HD. The offline render keeps the source resolution.

```sh
# Native 3840 × 2160 plates
npm run render -- --4k

# Native 1920 × 1080 plates
npm run render

# Optional software HEVC encoding
npm run render -- --4k --software
```

The outputs are `out/tempo-2160p-master.mov` or `out/tempo-1080p-master.mov`, plus `out/tempo.mp4`. The master uses Main 10 HEVC with 24-bit 48 kHz stereo PCM. The 1080p60 H.264 web copy uses AAC at 256 kb/s. Both have Rec. 709 tags and front-loaded metadata for playback. The script checks the number of frames and compares picture and sound durations.

## Edit and timing

| In frame | Shot | Contact or cue |
| ---: | --- | --- |
| 0 | The first tick | The light starts to open just after frame 20 |
| 300 | Inside time | The camera traverses the train |
| 780 | The mechanism unfolds | Layers leave the case on staggered paths |
| 1380 | Precision | The wheel settles at frame 1515 |
| 1560 | Precision | The screw seats at frame 1659 |
| 1680 | Precision | The hand settles at frame 1767 |
| 1800 | Time assembled | The crystal seats at frame 2205 and the seconds hand starts at frame 2235 |
| 2340 | Final reveal | Wordmark, then signature, then a hold |

The timebase lives in `src/timing.ts`. On a fresh, empty plate directory you can start `npm run render -- --4k --follow` after the renderer writes the first JPEG. This streams each finished plate once in ascending frame order and waits up to three minutes for the next plate. Keep previous frame sequences outside that directory. The regular command expects all plates to be present.

The shot boundaries in `src/Tempo.tsx` match the baked plate numbering. The edit uses a single uninterrupted plate sequence. If recutting, conform the plates and score to the new timeline and update `ranges` in `overlays.mjs` for any changed title or light timings. The black leader in `render.mjs` covers frames 0 through 20.

The offline render caches only the changing Remotion alpha frames. Run `npm run mattes -- --4k` separately to prepare those while the plates render. FFmpeg restores their timeline positions, composites onto the original images, adds fine luma grain, applies a gentle midtone lift and diffuses highlights. It reads the 24-bit bounce directly with the same frame-zero sync as the Studio track. Each frame corresponds to 800 PCM samples per channel. A short test can be made with `START=2340 END=2699 npm run render -- --4k`. Bounds are inclusive and test filenames have a `test-` prefix.

After archiving the deliverables, regenerated plates, staged media, the overlay cache and `node_modules/` can be removed. The master and web encodes in `out/` are deliverables.

## Verify

```sh
node check.mjs out/tempo.mp4
node check.mjs out/tempo-2160p-master.mov
```

The check uses FFprobe to verify dimensions, frame count, nominal and average rates, every packet duration and presentation timestamp. It decodes every frame to inspect black levels and ranks the largest luminance changes outside the seven planned cuts. Review those frame numbers visually for flashes and discontinuities. When the input has PCM24 audio, the script also compares the decoded samples against the original mix.
