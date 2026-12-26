"""Render the 45-second TEMPO mix from two lossless 48 kHz takes.

Requires Python 3, numpy, scipy and ffmpeg. Time in seconds, levels in dBFS.
"""
from pathlib import Path
import subprocess

import numpy as np
from scipy import signal, ndimage

ROOT = Path(__file__).resolve().parent
RATE = 48000
LENGTH = 45 * RATE
rng = np.random.default_rng(1168)


def take(name):
    data = subprocess.check_output([
        'ffmpeg', '-v', 'error', '-i', ROOT / name, '-ac', '2', '-ar', str(RATE),
        '-f', 'f32le', '-'
    ])
    return np.frombuffer(data, '<f4').reshape(-1, 2).astype(float)


def db(d):
    return 10 ** (d / 20)


def normal(x):
    return x / abs(x).max()


def band(x, lo, hi):
    return signal.sosfilt(signal.butter(2, (lo, hi), btype='bandpass',
                                        fs=RATE, output='sos'), x, axis=0)


def frames(t):
    return round(RATE * t)


def automate(x, points):
    t, level = np.array(points).T
    return x * db(np.interp(np.arange(len(x)), t * RATE, level))[:, None]


# Stereo-dependent gain would move the soloists around the room.
# A common slow RMS envelope gently reins in the piano's 13 and 31s peaks.
score = band(take('score.flac'), 30, 19000)
assert score.shape == (LENGTH, 2)
rms = np.sqrt(np.maximum(1e-10, ndimage.uniform_filter1d(
    np.mean(score**2, axis=1), frames(.55))))
trim = np.clip((-37 - 20 * np.log10(rms)) * .48, -9, 3.5)
score *= db(13 + trim[:, None])
score = automate(score, [(0, -90), (.95, -90), (1.7, -3), (3, 0), (12, -1),
                         (13, 0), (21, -1), (23, -4), (24, -2), (25, -5),
                         (28, -3), (30, 0), (36.5, 0), (37.25, -3),
                         (38.72, -2), (39, 1), (42, 0), (44, -80)])


# Sample map indexed by the loudest contact in each isolated source event.
foley = band(take('fx.flac').mean(axis=1), 110, 15000)
contacts = [.500, .999, 1.500, 2, 2.5, 3, 3.503,      # ticks
            4.255, 4.743, 5.602, 6.095,                # winding
            8.538, 9.666, 10.803, 11.802]              # clasp
dry = np.zeros_like(score)
air = np.zeros_like(score)


def spot(bus, when, x, peak, pan=0):
    """Mono point source. Equal power panning, center at unity."""
    start = frames(when)
    assert 0 <= start < LENGTH
    excerpt = normal(x)[:LENGTH-start] * db(peak)
    bus[start:start+len(excerpt)] += excerpt[:, None] * np.sqrt([1 - pan, 1 + pan])


def click(when, index, peak, speed=1, pan=0):
    pos = frames(contacts[index])
    # Include the force buildup and finger noise on winding samples.
    lead = frames(.09 if 7 <= index < 11 else .023)
    x = foley[pos-lead:pos+frames(.105)]
    x = x * signal.windows.tukey(len(x), .17)
    x = signal.resample(x, round(len(x) / speed))
    spot(dry, when - np.argmax(abs(x)) / RATE, x, peak, pan)


def weight(when, peak, floor, decay=.19):
    """Low, downward-pitched contact. A short ramp keeps bass clicks inaudible."""
    t = np.arange(frames(decay * 8)) / RATE
    phase = 2*np.pi*(floor*t + 1.3*(1-np.exp(-t/.033)))
    x = (np.sin(phase)+.21*np.sin(2.07*phase))*np.exp(-t/decay)*(1-np.exp(-t/.012))
    spot(air, when, x, peak)


def sweep(when, lead, tail, peak, pan=0):
    """Filtered air follows the approach of the part, then disperses."""
    t = np.arange(frames(lead+tail))/RATE
    envelope = np.where(t < lead, (t/lead)**3, np.exp(-(t-lead)*6/tail))
    for lo, hi, gain, direction in [(55, 390, 0, pan), (230, 2700, -11, -pan)]:
        x = band(rng.normal(size=len(t)), lo, hi)
        spot(air, when-lead, x * envelope, peak+gain, direction)


def resonator(when, peak, mode, pan=0, decay=.08):
    """Inharmonic partials stand in for the flex of a tiny struck shell."""
    t = np.arange(frames(decay*8)) / RATE
    x = np.zeros(len(t))
    for ratio, level in [(1, 1), (2.43, .47), (3.81, .3), (5.67, .1)]:
        x += level*np.sin(2*np.pi*mode*ratio*t)*np.exp(-t*ratio**.45/decay)
    spot(dry, when, x*(1-np.exp(-t/.0007)), peak, pan)


def ratchet(start, end, teeth, peak, pan):
    # A gentle deceleration as the winding torque runs out.
    for i, u in enumerate(np.linspace(0, 1, teeth, endpoint=False)):
        time = start+(end-start)*(.72*u+.28*u*u)
        click(time, i % 7, peak-6*abs(2*u-1)+rng.uniform(-1, 1),
              .62 + .18*(1-u) + rng.uniform(-.03, .03), pan*(1-u))


# One opening impulse, close enough to hear the return spring.
click(.35, 3, -6.5, .76)
click(.359, 0, -13.5, .49)
resonator(.35, -29, 1361, decay=.091)
weight(.35, -17, 49, .24)

# Into the movement. Gradually change perspective across the train.
sweep(5, 2.9, 1.5, -17, -.22)
click(5, 9, -9.5, .68, -.2)
weight(5, -19, 65)
for i in range(31):
    u = i/30
    click(5.25+.25*i, i % 7, -22 + 4*np.sin(np.pi*u) - 2*(i % 2),
          .82+.14*(i % 2), -.28+.6*u)
ratchet(6.6, 7.18, 12, -20, -.48)
ratchet(9.37, 10.22, 18, -18, .41)
sweep(9.3, 1.55, 1.4, -26, .4)
ratchet(11.62, 12.2, 11, -21, -.18)

# Open out. Less contact at full extension. Leave the 23s cut almost bare.
sweep(13, 1.75, 2.75, -15.5, .17)
weight(13, -15.5, 43.65, .34)
click(13, 11, -8, .63)
for i, when in enumerate([14.28, 15.62, 17.12, 18.94, 20.25, 22]):
    pan = (-1)**i * (.13 + .055*i)
    sweep(when, .88, 1.3, -26, pan)
    click(when, (8, 2, 12, 3, 9, 13)[i], -16 if i < 5 else -12, .58+.076*i, pan)
    resonator(when, -37, 1098+i*107, pan, .15)

# Engagement. Stagger tooth sounds before the positive click of the seat.
ratchet(24.37, 25.21, 14, -18, -.4)
click(25.25, 8, -8, .72, -.14)
weight(25.25, -21, 65, .105)
resonator(25.25, -30, 967, -.13)
ratchet(26.63, 26.92, 8, -21, .3)
ratchet(27.19, 27.63, 12, -19, .23)
click(27.65, 10, -8, .6, .18)
resonator(27.65, -33, 1463, .17)
sweep(29.45, .55, .4, -31, -.15)
click(29.45, 14, -10, .93, -.08)
click(29.485, 1, -19, .77, -.05)
resonator(29.45, -32, 2155, -.11)

# Reassembly. Keep the low layers central and the smaller parts off-axis.
for i, (when, sample, speed, pan) in enumerate([
        (31.8, 9, .51, -.18), (33.2, 8, .67, .2), (34.45, 10, .77, -.12),
        (35.65, 11, .75, .1), (36.75, 12, 1, 0)]):
    sweep(when, 1.42-.16*i, .9, -19-i*.7, pan)
    click(when, sample, -8, speed, pan)
    weight(when, -15.5-i, [43.65, 43.65, 49, 52, 52][i], .15)
    resonator(when, -30, 713+235*i, pan, .092)
resonator(36.75, -33, 2510, -.1, .32)

# The second hand takes over. The final chord must have room to decay.
for i in range(42):
    when = 37.25+i/6
    level = np.interp(when, [37.25, 37.5, 39, 42, 43, 44],
                     [-9, -17, -23, -26, -30, -48])
    click(when, i % 7, level - (i % 2)*2.8, .74 + .14*(i % 2), .045*(-1)**i)
sweep(39, 1.23, 1.7, -20)
weight(39, -15, 65.4, .49)


# Short stereo early reflections, then a soft diffuse tail. Keep the direct
# click dry enough to locate it in time and the low end free of reverb.
wet = np.zeros_like(dry)
for ch in range(2):
    t = np.arange(frames(.88))/RATE
    impulse = band(rng.normal(size=len(t)), 410, 6200)
    impulse *= np.exp(-t/.115) * np.clip((t-.011)/.045, 0, 1)
    impulse /= np.linalg.norm(impulse)
    for lag, amp in [(.0077,.26),(.018,.19),(.033,.12)]:
        impulse[frames(lag+ch*.0019)] += amp
    wet[:, ch] = signal.fftconvolve(dry[:, ch], impulse)[:LENGTH]

mix = score + air + dry + .36*wet
mix[-frames(.25):] *= np.linspace(1, 0, frames(.25))[:, None]
# Stereo-linked lookahead limiter. A softly averaged hold window reaches
# maximum attenuation before transient peaks and relaxes over 34 ms.
mix *= db(2.8)
peak = ndimage.maximum_filter1d(abs(mix).max(axis=1), frames(.045))
gain = ndimage.uniform_filter1d(np.minimum(1, db(-2.2)/peak.clip(min=1e-8)),
                               frames(.034))
mix *= gain[:, None]
print('Sample peak', round(20*np.log10(abs(mix).max()), 2), 'dBFS')
assert abs(mix).max() < 1

subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(RATE),
                '-ac', '2', '-i', '-', '-c:a', 'pcm_s24le', ROOT / 'tempo.wav'],
               input=mix.astype('<f4').tobytes(), check=True)
