"""Audit source poses without decoding either film. Optionally compare a v1.0 cache."""

from argparse import ArgumentParser
from pathlib import Path
from struct import unpack_from

parser = ArgumentParser(description=__doc__)
parser.add_argument("--previous", type=Path, help="Optional watch.bin from the original 24 fps release")
args = parser.parse_args()
data = Path("build/watch.bin").read_bytes()
tag, fps, frames, total = unpack_from("<4s3I", data)
assert (tag, fps, frames) == (b"TMP3", 60, 2700)
starts = unpack_from(f"<{frames + 1}I", data, 16)
assert starts[0] == 0 and starts[-1] == total
base = 16 + 4 * (frames + 1)
solid, glass, groups, materials = unpack_from("<4I", data, base)
geometry = 16 + 32 * (solid + glass + materials)
stride = 96 + groups * 64
assert len(data) == base + geometry + stride * total
previous = args.previous.read_bytes() if args.previous else None
if previous:
    assert previous[:geometry] == data[base : base + geometry], "Changed geometry or materials"
    assert len(previous) == geometry + 45 * 24 * stride

seen = set()
matches = 0
for i in range(frames):
    count = starts[i + 1] - starts[i]
    assert count in (3, 5, 9)
    center = starts[i] + count // 2
    pos = base + geometry + center * stride
    sample = data[pos : pos + stride]
    assert abs(unpack_from("<f", sample, 84)[0] - i / fps) < 2e-6
    # Exclude shader time and lighting so a new timestamp alone cannot pass.
    seen.add(sample[:80] + sample[96:])
    if previous and i * 24 % fps == 0:
        old_pos = geometry + (i * 24 // fps) * stride
        assert sample == previous[old_pos : old_pos + stride], f"Changed pose at frame {i}"
        matches += 1
assert len(seen) == frames
print(f"{frames} distinct frame poses at {fps} fps, {total} shutter samples")
if previous:
    assert matches == 540
    print(f"All {matches} shared timestamps match the previous camera, lights and assemblies.")
