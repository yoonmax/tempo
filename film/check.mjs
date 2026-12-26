import {execFileSync} from "node:child_process";
import assert from "node:assert/strict";

const video = process.argv[2] ?? "out/tempo.mp4";
const [v, a] = JSON.parse(execFileSync("ffprobe", [
  "-v", "error", "-show_streams", "-of", "json", video,
])).streams;
assert.equal(v.avg_frame_rate, "24/1");
assert.equal(+v.nb_frames, 1080);
assert.equal(+v.duration, 45);
assert.equal(v.color_space, "bt709");
assert.equal(a.channels, 2);
assert.equal(+a.sample_rate, 48000);
assert.ok(Math.abs(+a.duration - 45) < 0.002);

const decode = (file, args) => execFileSync("ffmpeg", [
  "-v", "error", "-threads", "2", "-i", file, ...args, "pipe:1",
], {maxBuffer: 32 * 1024 * 1024});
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
assert.equal(pixels.length, 1080 * frameSize);
const samples = [];
for (let frame = 0; frame < 1080; frame++) {
  let total = 0, change = 0;
  for (let i = frame * frameSize; i < (frame + 1) * frameSize; i++) {
    total += pixels[i];
    if (frame) change += Math.abs(pixels[i] - pixels[i - frameSize]);
  }
  samples.push({frame, luma: total / frameSize, difference: change / frameSize});
}

const cuts = [120, 312, 552, 624, 672, 720, 936];
const ranked = samples.filter(({frame}) => frame > 9).sort((a, b) => b.difference - a.difference);
const report = ({frame, luma, difference}) => ({frame, luma: luma.toFixed(2), difference: difference.toFixed(2)});
console.log("Authored cut boundaries");
console.table(cuts.map((n) => report(samples[n])));
console.log("Largest frame changes outside the cut boundaries");
console.table(ranked.filter(({frame}) => !cuts.includes(frame)).slice(0, 6).map(report));
assert.ok(samples.slice(0, 9).every(({luma}) => luma < 1), "Expected nine black frames");
assert.ok(samples.slice(24).every(({luma}) => luma > 1), "Unexpected black image");
console.log("Checked all 1,080 frames and both stream durations.");
