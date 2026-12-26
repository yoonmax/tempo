# TEMPO showcase

The page pairs the 45-second, 60 fps film with a separate, interactive model of the N° 01. The mechanical layout is a visual study. The components and motion are simplified for rendering.

## Run locally

Use Node 22.12+ and npm in this directory. The web film lives in GitHub Releases. Restore it to the static asset directory after cloning, or copy your new render from `../film/out/tempo.mp4`.

```sh
curl -fL https://github.com/yoonmax/tempo/releases/download/v1.1.0/tempo.mp4 -o public/tempo.mp4
npm ci
npm run dev
```

For a production preview, run `npm run build` then `npm run preview`. Deploy the contents of `dist/` at the site root. The Vercel project should use `web/` as its root directory. Include the restored film when deploying from a local checkout.

## Browser verification

With Playwright for Python and Google Chrome available, leave the production preview running and use a second terminal in this directory.

```sh
python3 check.py http://localhost:4173/
```

The same command accepts a deployed site URL. The test visits desktop and touch layouts. It checks video playback and dimensions, music interruption and resumption, WebGL initialization, assembly scrubbing, close-ups, slow motion, gallery keyboard controls and asset errors. Inspect the screenshots under `output/playwright/` for orientation, gear alignment, legibility, glass transparency and edge cropping.

## Interaction

- Choose **Play film** for video and optional English sound captions. Ambient music starts only on request and pauses during film playback.
- Scroll through the model or move the slider between assembled, exploded and movement views. Drag to turn it. Vertical touch swipes continue scrolling.
- With the model focused, use arrow keys to rotate, plus and minus to zoom, and Home to reset. The speed control cycles between full speed, quarter speed and pause. Reduced motion starts paused.
- Select **Wheels**, **Spring** or **Balance** to center an assembly. Select it again to return.
- Open any studio still. The left and right arrow keys step through photographs. Escape closes either viewer.

## Assets and rendering

The GLB contains the same design as the film, with fewer radial segments, simplified edge bevels, joined subassemblies and Meshopt-compressed geometry. Each moving group retains its Blender pivot and per-part displacement, order and angular velocity. The client uses those values for relative rotation and separation. The oscillator uses its own sinusoidal motion. Studio lights are procedural, and the brushed finish is evaluated in object space. No external environment or texture service is needed.

See the repository production instructions for rebuilding the model and images, and [the sound notes](../audio/README.md) for the ambient loop. Cormorant Garamond and Manrope are self-hosted from Fontsource under SIL OFL 1.1. Font and Meshoptimizer notices are in [public/licenses](public/licenses). Vite emits the licenses of bundled JavaScript dependencies to `dist/licenses/dependencies.md`.
