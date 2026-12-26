import {fps, frameCount, firstLight, cuts} from "./src/timing.ts";
import {execFileSync} from "node:child_process";
import assert from "node:assert/strict";

const video = process.argv[2] ?? "out/tempo.mp4";
const [v, a] = JSON.parse(execFileSync("ffprobe", [
  "-v", "error", "-show_streams", "-of", "json", video,
])).streams;
assert.equal(v.avg_frame_rate, `${fps}/1`);
assert.equal(v.r_frame_rate, `${fps}/1`);
assert.equal(+v.nb_frames, frameCount);
const size = video.endsWith("-2160p-master.mov") ? [3840, 2160] : [1920, 1080];
assert.deepEqual([v.width, v.height], size);
assert.equal(+v.start_time, 0);
assert.equal(+a.start_time, 0);
const {packets} = JSON.parse(execFileSync("ffprobe", [
  "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=pts,duration",
  "-of", "json", video
]));
const [num, den] = v.time_base.split("/").map(Number);
const ticks = den / (num * fps);
assert.equal(packets.length, frameCount);
packets.sort((a, b) => a.pts - b.pts).forEach(({pts, duration}, i) => {
  assert.equal(pts, i * ticks, `Bad presentation timestamp at frame ${i}`);
  assert.equal(duration, ticks, `Bad duration at frame ${i}`);
});
console.log(`FFprobe verified ${v.width}×${v.height}, ${v.avg_frame_rate} fps, ${frameCount} evenly spaced frames.`);
assert.equal(+v.duration, 45);
assert.equal(v.color_space, "bt709");
assert.equal(a.channels, 2);
assert.equal(+a.sample_rate, 48000);
assert.ok(Math.abs(+a.duration - 45) < 0.002);

const decode = (file, args) => execFileSync("ffmpeg", [
  "-v", "error", "-threads", "2", "-i", file, ...args, "pipe:1",
], {maxBuffer: 64 * 1024 * 1024});
if (a.codec_name === "pcm_s24le") {
  const pcm = ["-vn", "-f", "s24le"];
  assert.ok(decode(video, pcm).equals(decode("../audio/tempo.wav", pcm)), "PCM mismatch");
  console.log("The master audio matches the 24-bit mix sample for sample.");
}

const width = 192, height = 108;
const frameSize = width * height;
const pixels = decode(video, [
  "-an", "-vf", `scale=${width}:${height}:flags=area`, "-pix_fmt", "gray", "-f", "rawvideo",
]);
assert.equal(pixels.length, frameCount * frameSize);
const samples = [];
for (let frame = 0; frame < frameCount; frame++) {
  let total = 0, change = 0;
  for (let i = frame * frameSize; i < (frame + 1) * frameSize; i++) {
    total += pixels[i];
    if (frame) change += Math.abs(pixels[i] - pixels[i - frameSize]);
  }
  samples.push({frame, luma: total / frameSize, difference: change / frameSize});
}

const ranked = samples.filter(({frame}) => frame > firstLight + 1).sort((a, b) => b.difference - a.difference);
const report = ({frame, luma, difference}) => ({frame, luma: luma.toFixed(2), difference: difference.toFixed(2)});
console.log("Authored cut boundaries");
console.table(cuts.map((n) => report(samples[n])));
console.log("Largest frame changes outside the cut boundaries");
console.table(ranked.filter(({frame}) => !cuts.includes(frame)).slice(0, 6).map(report));
assert.ok(samples.slice(0, firstLight + 1).every(({luma}) => luma < 1), "Expected a black leader");
assert.ok(samples.slice(fps).every(({luma}) => luma > 1), "Unexpected black image");
assert.ok(samples.slice(fps).every(({difference}) => difference > 0), "Repeated image after the opening");
console.log(`Checked all ${frameCount} frames and both stream durations.`);
