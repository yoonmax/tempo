# TEMPO

**Time, in its purest form.**

[Interactive showcase](https://tempo-openwork.vercel.app/) · [Film and downloads](https://github.com/yoonmax/tempo/releases/tag/v1.1.0) · [Watch at 1080p60](https://tempo-openwork.vercel.app/tempo.mp4) · [4K60 master](https://github.com/yoonmax/tempo/releases/download/v1.1.0/tempo-2160p-master.mov)

[![TEMPO N° 01 with a brushed platinum case, a gold train and an open balance](thumbnail.jpg)](https://tempo-openwork.vercel.app/)

A 45-second film at 60 fps follows the **N° 01 Openwork** from a single pair of teeth to a complete wristwatch. The interactive edition lets you pull the watch apart, follow the train or watch the balance at quarter speed.

The watch is an original fictional design. The movement is a visual study of power transmission and regulation. The simplified animation does not establish manufacturing tolerances or timekeeping performance.

## Explore the project

| Directory | Contents |
| --- | --- |
| [studio](studio/README.md) | Procedural Blender construction, animation, lighting, Cycles stills, native Metal frame renderer, web export and mechanical checks |
| [film](film/README.md) | Remotion composition, synchronized lighting and title passes, offline grade, dual encode and frame checks |
| [audio](audio/README.md) | Original score and foley sources, 48 kHz stereo mix, cue sheet and editing script |
| [web](web/README.md) | React Three Fiber inspection, scroll choreography, compressed model, gallery, film player and browser checks |

## Run the showcase

Use Node 26 and npm. Download the release copy of the film before launching Vite.

```sh
git clone https://github.com/yoonmax/tempo.git
cd tempo/web
curl -fL https://github.com/yoonmax/tempo/releases/download/v1.1.0/tempo.mp4 -o public/tempo.mp4
npm ci
npm run dev
```

Run `npm run build` for static output in `web/dist/`. Run `vercel deploy --prod` from `web/` with the film in place to publish from a local checkout. The MP4 lives in Releases and is included in the site upload.

## Studio files

Download the [animated Blender scene](https://github.com/yoonmax/tempo/releases/download/v1.1.0/tempo-blender.zip) or [five Cycles stills](https://github.com/yoonmax/tempo/releases/download/v1.1.0/tempo-stills.zip). The original scene is editable in Blender 5.3. See [production instructions](studio/README.md) to generate the scene and reproduce the film from source.

![The train disengaged from the mainplate in the exploded view](web/public/assembly.webp)

[Assets, licenses and watchmaking references](ASSETS.md)
