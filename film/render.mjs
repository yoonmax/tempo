import {execFileSync} from "node:child_process";
import {existsSync, readFileSync, writeFileSync} from "node:fs";
import {cache, filename, fps, mattes, ranges, scale} from "./overlays.mjs";

const dir = process.env.PLATES ?? "public";
const hardware = process.platform === "darwin" && !process.argv.includes("--software");
const start = Number(process.env.START ?? 0);
const end = Number(process.env.END ?? 1079);
const prefix = start || end !== 1079 || dir !== "public" ? "test-" : "";
const audio = "public/tempo.wav";
const master = `out/${prefix}tempo-${scale * 1080}p-master.mov`;
const web = `out/${prefix}tempo.mp4`;

const probe = (file) => JSON.parse(execFileSync("ffprobe", [
  "-v", "error", "-show_streams", "-of", "json", file
])).streams;

if (!(Number.isInteger(start) && Number.isInteger(end) && start >= 0 && start <= end && end < 1080)) {
  throw new Error("Specify a frame range within 0–1079");
}
for (let frame = start; frame <= end; frame++) {
  const file = dir + "/frames/" + String(frame).padStart(4, "0") + ".jpg";
  if (!existsSync(file)) throw new Error(`Missing plate ${file}`);
  if (frame === start) {
    const source = probe(file)[0];
    if (source.width !== 1920 * scale || source.height !== 1080 * scale) {
      throw new Error(`Expected native ${1920 * scale} × ${1080 * scale} plates`);
    }
  }
}

await mattes();
// Chromium omits the alpha channel on fully opaque PNGs. Normalize the
// black leader to RGBA so FFmpeg never resets the filter clock on a format
// change at the first tick. Byte 25 is the PNG IHDR color type.
for (let i = 0; i <= 8; i++) {
  if (readFileSync(filename(i))[25] === 6) continue;
  const rgba = execFileSync("ffmpeg", [
    "-v", "error", "-i", filename(i), "-pix_fmt", "rgba",
    "-c:v", "png", "-f", "image2pipe", "pipe:1",
  ]);
  writeFileSync(filename(i), rgba);
}
const [mix] = probe(audio);
if (mix.sample_rate !== "48000" || mix.duration_ts !== 2160000 || mix.channels !== 2) {
  throw new Error("The mix must be exactly 45 s, 48 kHz stereo");
}

// Remotion renders only the changing mattes. Restore the exact timeline
// timestamps so framesync holds the transparent handles between cues.
const keys = ranges.flatMap(([a, b]) => Array.from({length: b - a + 1}, (_, i) => a + i));
const offset = keys.findLastIndex((n) => n <= start);
const count = keys.findLastIndex((n) => n <= end) - offset + 1;
let pts = "N";
for (let i = offset + 1; i < keys.length; i++) {
  const gap = keys[i] - Math.max(start, keys[i - 1]) - 1;
  if (gap > 0) pts += `+${gap}*gte(N,${i - offset})`;
}
const active = ranges.map(([a, b], i) => `between(n,${a - start},${i + 1 < ranges.length ? b - start : end - start})`).join("+");

// Grade in Rec. 709. Composite in 10-bit YUV, lift midtones gently and
// diffuse only the brightest specular highlights back into the luma plane.
const grade = [
  "[0:v]scale=in_color_matrix=bt601:out_color_matrix=bt709:out_range=tv,format=yuv420p," +
  "noise=c0s=3:c0f=t+u:c0_seed=23,format=yuv420p10le[plate]",
  `[2:v]setpts='${pts}',scale=out_color_matrix=bt709:out_range=tv,format=yuva420p10le[mask]`,
  `[plate][mask]overlay=format=yuv420p10:alpha=straight:enable='${active}'` +
    ",lutyuv=y='clip(val+15*sin((val-64)*PI/876),64,940)',split[base][bright]",
  "[bright]scale=iw/4:ih/4:flags=area,lutyuv=y='max(0,val-570)':u=512:v=512" +
    `,gblur=sigma=${scale * 3.5}:planes=1,scale=iw*4:ih*4[halo]`,
  "[base][halo]blend=c0_mode=addition:c0_opacity=0.07,split[large][small]",
  `[large]format=${hardware ? "p010le" : "yuv420p10le"}[master]`,
  "[small]scale=1920:1080:flags=lanczos,format=yuv420p[web]",
].join(";");
const color = ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv"];
const metadata = ["-movflags", "+faststart", "-metadata", "title=TEMPO — Time, in its purest form."];
const codec = hardware ?
  ["-c:v", "hevc_videotoolbox", "-profile:v", "main10", "-b:v", scale === 2 ? "85M" : "34M", "-spatial_aq", "1"] :
  ["-c:v", "libx265", "-preset", "medium", "-crf", "13", "-x265-params", "log-level=error"];
const duration = String((end - start + 1) / fps);

// Both tracks start at frame zero. Use the same sample clock as the Studio
// mix and take the PCM bounce directly to avoid 16-bit intermediate audio.
execFileSync("ffmpeg", [
  "-y", "-hide_banner", "-loglevel", "error", "-stats", "-stats_period", "4",
  "-threads", "2", "-framerate", String(fps), "-start_number", String(start),
  "-t", duration, "-i", dir + "/frames/%04d.jpg",
  "-ss", String(start / fps), "-t", duration, "-i", audio,
  "-threads", "2", "-framerate", String(fps), "-start_number", String(offset), "-t", String(count / fps), "-i", cache + "/%04d.png",
  "-filter_complex_threads", "3", "-filter_complex", grade,
  "-map", "[master]", "-map", "1:a", ...codec, "-tag:v", "hvc1", "-g", "48",
  "-c:a", "pcm_s24le", ...color, ...metadata, "-t", duration, master,
  "-map", "[web]", "-map", "1:a", "-c:v", "libx264", "-preset", "fast",
  "-crf", "16", "-maxrate", "13M", "-bufsize", "20M", "-g", "48",
  "-threads", "4", "-c:a", "aac", "-b:a", "256k", ...color, ...metadata, "-t", duration, web,
], {stdio: "inherit"});

for (const file of [master, web]) {
  const [picture, sound] = probe(file);
  if (+picture.nb_frames !== end - start + 1 || Math.abs(+picture.duration - +sound.duration) > 0.002) {
    throw new Error("Check audio sync in " + file);
  }
  console.log(`${file} — ${picture.width}×${picture.height}, ${picture.pix_fmt}, ${sound.codec_name}, ${picture.duration}s`);
}
