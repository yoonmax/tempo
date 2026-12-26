# TEMPO sound

The first contact rings in an empty room. A low cello and felt piano enter as the light opens. Small changes in playback speed and stereo position separate the winding sounds from the ticks. The score pulls back during the three close-ups. The last chord arrives at 39 seconds and leaves the escapement audible as the instruments die away.

## Audio asset manifest

| Asset | Origin | Use |
| --- | --- | --- |
| `score.flac` | Original instrumental take generated for TEMPO with Sound. Felt piano, bowed strings and a soft atmospheric bed. | Lossless stereo score, 45 seconds. |
| `fx.flac` | Original sound effects take generated for TEMPO with Sound. Individual ticks, ratchets and metal closures. | Lossless stereo source, 12 seconds. |
| `mix.py` | Project code for sample editing, low impacts, filtered air, resonances, spatial reflections, gain automation and peak limiting. | Rebuilds the commercial soundtrack. |
| `tempo.wav` | Mix of the two sources and the procedural effects. | 48 kHz, stereo PCM24, exactly 2,160,000 sample frames. Start at film time zero with unity gain. |
| `../web/public/atelier.m4a` | Trimmed and levelled version of `score.flac`. | Optional music-only loop for the website. |

The two FLAC files preserve the original PCM samples. No third-party recordings, sound libraries or licensed music were imported. The audio is supplied for this project. No separate sample-library redistribution license is granted here.

## Timing

| Film seconds | Sound cue |
| --- | --- |
| 0.35 | First tick, with spring return 9 ms later |
| 5 | Entry into the gear train |
| 13 to 22 | Case opens, six quieter releases spread across the stereo field |
| 25.25, 27.65, 29.45 | Gear contact, screw seated, hand aligned |
| 31.80, 33.20, 34.45, 35.65, 36.75 | Five assembly contacts, ending with a higher crystal resonance |
| 37.25 | Six escapement beats per second, tapering into silence |
| 39 | Chamber cadence and final bass accent |

## Rebuild

Run from the repository root with FFmpeg on the path and Python 3 with NumPy and SciPy installed. The reference render used NumPy 2.5.5 and SciPy 1.18.1. The mix script replaces `audio/tempo.wav`. It reads only the two FLAC files and seeds its noise generator.

```sh
python3 audio/mix.py
ffprobe -v error -show_entries stream=codec_name,channels,sample_rate,duration_ts,duration audio/tempo.wav
ffmpeg -i audio/tempo.wav -af ebur128=peak=true -f null -
```

The measured mix is −18.2 LUFS integrated, 11.4 LU loudness range and −2.1 dBTP. The headroom accommodates lossy video encoding. In the exported WAV the strongest high-frequency contacts around each main cue landed within 0.2 ms of their target.

To rebuild the website loop, run this command from the repository root. The fades leave a natural pause at the loop point.

```sh
ffmpeg -y -i audio/score.flac \
  -af 'atrim=start=1.5:end=44.5,asetpts=PTS-STARTPTS,highpass=f=35,acompressor=threshold=0.035:ratio=2:attack=15:release=350:makeup=2.6,afade=in:d=0.8,afade=out:st=42:d=1' \
  -c:a aac -b:a 128k web/public/atelier.m4a
```
