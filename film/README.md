# TEMPO film

The Remotion composition runs at 24 fps for exactly 1,080 frames. It previews the Blender plates with the light slit, the transitions, the typography and the synchronized stereo bounce. Cormorant Garamond comes from the pinned Fontsource package, with the [Cormorant license](../web/public/licenses/cormorant-garamond.txt) retained in the site.

## Reproduce the edit

Use Node.js 24.2 or newer and FFmpeg with FFprobe, libx264 and either Apple VideoToolbox or 10-bit libx265. Run the following in this directory.

```sh
npm ci
npm run typecheck
npm run studio
```

Generate the animation using the repository's Blender instructions before previewing. The input files are contiguous `public/frames/0000.jpg` through `public/frames/1079.jpg`. The scripts stage the local font and `../audio/tempo.wav` in the ignored public directory. The Studio preview is HD. The offline render keeps the source resolution.

```sh
# Native 3840 × 2160 plates
npm run render -- --4k

# Native 1920 × 1080 plates
npm run render

# Optional software HEVC encoding
npm run render -- --4k --software
```

The outputs are `out/tempo-2160p-master.mov` or `out/tempo-1080p-master.mov`, plus `out/tempo.mp4`. The master uses Main 10 HEVC with 24-bit 48 kHz stereo PCM. The 1080p H.264 web copy uses AAC at 256 kb/s. Both have Rec. 709 tags and front-loaded metadata for playback. The script checks the number of frames and compares picture and sound durations.

## Edit and timing

| In frame | Shot | Contact or cue |
| ---: | --- | --- |
| 0 | The first tick | The light starts to open just after frame 8 |
| 120 | Inside time | The camera traverses the train |
| 312 | The mechanism unfolds | Layers leave the case on staggered paths |
| 552 | Precision | The wheel settles at frame 606 |
| 624 | Precision | The screw seats around frame 664 |
| 672 | Precision | The hand settles around frame 707 |
| 720 | Time assembled | The crystal seats at frame 882 and the seconds hand starts at frame 894 |
| 936 | Final reveal | Wordmark, then signature, then a hold |

The shot boundaries in `src/Tempo.tsx` match the baked plate numbering. The edit uses a single uninterrupted plate sequence. If recutting, conform the plates and score to the new timeline and update `ranges` in `overlays.mjs` for any changed title or light timings. The black leader in `render.mjs` covers frames 0 through 8.

The offline render caches only the changing Remotion alpha frames. Run `npm run mattes -- --4k` separately to prepare those while the plates render. FFmpeg restores their timeline positions, composites onto the original images, adds fine luma grain, applies a gentle midtone lift and diffuses highlights. It reads the 24-bit bounce directly with the same frame-zero sync as the Studio track. Each frame corresponds to 2,000 PCM samples per channel. A short test can be made with `START=936 END=1079 npm run render -- --4k`. Bounds are inclusive and test filenames have a `test-` prefix.

After archiving the deliverables, regenerated plates, staged media, the overlay cache and `node_modules/` can be removed. The master and web encodes in `out/` are deliverables.

## Verify

```sh
node check.mjs out/tempo.mp4
node check.mjs out/tempo-2160p-master.mov
```

The check decodes every frame to inspect black levels and ranks the largest luminance changes outside the seven planned cuts. Review those frame numbers visually for flashes and discontinuities. When the input has PCM24 audio, the script also compares the decoded samples against the original mix.
