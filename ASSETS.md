# Asset and license manifest

## Project material

| Files | Provenance and use |
| --- | --- |
| `studio/` scripts and shader, release Blender scene, GLB, images, thumbnail | Original TEMPO design. All meshes, surface detail, environment lights, timing, compositing and camera paths were created for this production. The watch and studio are synthetic. The wordmark uses the font below. |
| `audio/score.flac`, `audio/fx.flac` | Original instrumental music and sound effects generated for this project with Sound. The lossless files are the inputs to the mix. |
| `audio/tempo.wav`, `web/public/atelier.m4a` | Original edits, synthesis and mix. See [sound sources, cues and rebuild](audio/README.md). |
| Film masters and web UI | Original edit, software and captions incorporating the assets described here. |

The project is published for viewing and build inspection. No separate license for reuse of original project code, design, film or sound assets is granted by this manifest. Third-party material retains its existing terms.

## Third-party material

- [Cormorant Garamond](web/public/licenses/cormorant-garamond.txt) by the Cormorant Project Authors, SIL Open Font License 1.1. Fontsource variable Latin files supply the website and Remotion. The Blender lettering uses a static weight 500 instance of the same file, unpacked with FontTools as `studio/wordmark.ttf`. The Blender archive includes the OFL notice.
- [Manrope](web/public/licenses/manrope.txt), SIL Open Font License 1.1, supplies website controls and labels.
- [Meshoptimizer](web/public/licenses/meshoptimizer.txt), MIT. The Three.js decoder reads the compressed GLB. The site build writes the notices for bundled packages, including React, React Three Fiber and Three.js, to `dist/licenses/dependencies.md`.
- [Remotion](https://www.remotion.dev/docs/license) is an editing and rendering dependency with its own license. Review `film/node_modules/remotion/LICENSE.md` after installation. Blender, glTF Transform, FFmpeg and the platform build tools run separately. Runtime libraries and build tools retain their own licenses. Package versions are locked in the two npm lockfiles.

No third-party model, HDR panorama, photograph, music recording, sound-effect library or watch logo was imported.

## Mechanical references

[Horopedia on the finishing train](https://horopedia.org/counting-and-transmission-mechanism/) and [Fondation Haute Horlogerie on a mechanical watch](https://www.hautehorlogerie.org/en/watches-and-culture/library/how-does-a-mechanical-watch-work) informed the relationship between the barrel, the train and the regulating assembly. Reference material was consulted for principles only. No diagrams, dimensions or prose were copied.
