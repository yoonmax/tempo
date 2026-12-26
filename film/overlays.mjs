import {fps} from "./src/timing.ts";
import {bundle} from "@remotion/bundler";
import {renderFrames, selectComposition} from "@remotion/renderer";
import {createHash} from "node:crypto";
import {existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync} from "node:fs";
import {prepare} from "./prepare.mjs";

export const scale = process.argv.includes("--4k") ? 2 : 1;
export const cache = "out/overlays-" + fps + "-" + scale;

export const filename = (n) => cache + "/" + String(n).padStart(4, "0") + ".png";
// Include a transparent handle on each fade. Outside these ranges the
// overlay is held on the preceding image, including the final lockup.
export const ranges = [[0, 325], [750, 813], [2340, 2515]];
const frames = ranges.flatMap(([a, b]) => Array.from({length: b - a + 1}, (_, i) => a + i));

export async function mattes() {
  prepare();
  mkdirSync(cache, {recursive: true});
  const hash = createHash("sha256");
  for (const file of ["overlays.mjs", "src/timing.ts", "src/index.tsx", "src/Tempo.tsx", "public/cormorant.woff2", "package-lock.json"]) {
    hash.update(readFileSync(file));
  }
  const key = hash.digest("hex");
  const stamp = cache + "/hash";
  if (existsSync(stamp) && readFileSync(stamp, "utf8") === key &&
      frames.every((_, i) => existsSync(filename(i)))) return;
  const temp = mkdtempSync(process.cwd() + "/out/bundle-");
  try {
    const serveUrl = await bundle({entryPoint: "src/index.tsx", outDir: temp, symlinkPublicDir: true});
    const options = {serveUrl, inputProps: {overlayOnly: true}, chromiumOptions: {gl: "swiftshader"}};
    const composition = await selectComposition({...options, id: "Tempo"});
    if (composition.fps !== fps || composition.durationInFrames !== 45 * fps) {
      throw new Error("Conform the render ranges to your new timing first");
    }
    await renderFrames({
      ...options, composition, scale, frames, imageFormat: "png",
      outputDir: null, concurrency: 2, muted: true,
      onStart: () => console.log("Rendering the Remotion light and title passes"),
      onFrameUpdate: (n) => {if (n % 50 === 0) console.log(n + " overlays");},
      onFrameBuffer: (buffer, frame) => writeFileSync(filename(frames.indexOf(frame)), buffer),
    });
    writeFileSync(stamp, key);
  } finally {
    rmSync(temp, {recursive: true, force: true});
  }
}

if (import.meta.main) await mattes();
