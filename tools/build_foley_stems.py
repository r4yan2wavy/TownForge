#!/usr/bin/env python3
"""Build Ep1 v7 foley stems (40.000s, 48kHz mono) from CC0
constructive-io/media-engine-library-foley subset. Timed to red_v7
words.json cues; ducked under narration (same sidechain recipe as
ep1-v7-audio/mix_v7.py: 30ms RMS, 12ms attack / 280ms release, max -3.1dB;
knock/heartbeat at half duck depth so the cue still lands).
Does NOT touch output/in-this-town-ep1-v7.mp4 or any v6/v7 stem.
Outputs in stems/: ambience, oneshots, full; plus preview mixes.
"""
import json, os, subprocess, wave
import numpy as np
from scipy.signal import butter, sosfilt

SR, DUR = 48000, 40.0
N = int(SR * DUR)
ROOT = os.path.expanduser("~/workspace/in-this-town-prototype")
SRC = os.path.join(ROOT, "ep1-v7-audio/work/foley/sounds")
OUT = os.path.join(ROOT, "ep1-v7-foley")
STEMS = os.path.join(OUT, "stems")
os.makedirs(STEMS, exist_ok=True)
t = np.arange(N) / SR

# v7 word cues (words.json, 176 words, identical timing v5/v6/v7)
words = json.load(open(os.path.join(
    ROOT, "kit-work/RobloxStories/videos/red_v7/audio/words.json")))
def w(i): return words[i]["start"]
RED, RAN, HOME_IN = w(71), w(91), w(103)          # 16.08 / 20.76 / 23.35
KNOCK, OUTSIDE, HANDLE = w(118), w(127), w(154)   # 26.33 / 29.09 / 35.11
# KNOCK/HANDLE use the same word indices as shots.py s10 tk=w(118) /
# s13 th=w(154), so hits sync to the door-shake / handle animation,
# not to the narration words "knocked" (26.11) / "handle" (34.78).
print(f"cues red={RED} ran={RAN} inside={HOME_IN} knock={KNOCK} "
      f"outside={OUTSIDE} handle={HANDLE}")

def decode(name):
    ch = 1 if name in ("knock", "heartbeat", "footsteps") else 2
    p = subprocess.run(["ffmpeg", "-v", "error", "-i",
                        os.path.join(SRC, name + ".flac"),
                        "-f", "f32le", "-acodec", "pcm_f32le", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(p.stdout, dtype="<f4").reshape(-1, ch) \
             .astype(np.float64).mean(axis=1)  # mono fold-down

def load_wav(path):
    with wave.open(path, "rb") as f:
        sr, ch, n = f.getframerate(), f.getnchannels(), f.getnframes()
        x = np.frombuffer(f.readframes(n), dtype="<i2").astype(np.float64) / 32768
    if ch > 1:
        x = x.reshape(-1, ch).mean(1)
    assert sr == SR, (path, sr)
    return np.pad(x[:N], (0, max(0, N - len(x))))

def save(path, x):
    x = x.copy()
    x[:240] *= np.linspace(0, 1, 240); x[-576:] *= np.linspace(1, 0, 576)
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR)
        f.writeframes(pcm.tobytes())
    rms = np.sqrt(np.mean(x ** 2))
    print(f"{os.path.basename(path)}: {len(x)/SR:.3f}s "
          f"peak {20*np.log10(abs(x).max()):.1f} dBFS "
          f"rms {20*np.log10(rms):.1f} dBFS clipped={int(np.sum(np.abs(x) >= 1))}")
    return x

def env(points):
    return np.interp(t, [p[0] for p in points], [p[1] for p in points])

def looped(x, offset=0.0):
    start = int(offset * SR) % len(x)
    reps = int(np.ceil((N + start) / len(x))) + 1
    return np.tile(x, reps)[start:start + N]

def place(track, clip, at, gain, fade_in=0.005, fade_out=0.03, lowpass=None):
    if lowpass:
        clip = sosfilt(butter(4, lowpass, btype="low", fs=SR, output="sos"), clip)
    clip = clip.copy() * gain
    fi, fo = int(fade_in * SR), int(fade_out * SR)
    if fi: clip[:fi] *= np.linspace(0, 1, fi)
    if fo and len(clip) > fo: clip[-fo:] *= np.linspace(1, 0, fo)
    a = int(at * SR); b = min(N, a + len(clip))
    if a < N:
        track[a:b] += clip[:b - a]

def lowpass(x, f):
    return sosfilt(butter(4, f, btype="low", fs=SR, output="sos"), x)

# --- ducking sidechain from narration (mix_v7 recipe) -----------------------
voice = load_wav(os.path.join(
    ROOT, "kit-work/RobloxStories/videos/red_v6/audio/voice.wav"))
win = int(0.03 * SR)
rms_env = np.sqrt(np.convolve(voice ** 2, np.ones(win) / win, mode="same") + 1e-12)
act = np.clip(rms_env / 0.09, 0, 1).reshape(-1, 64).mean(1)
sm, cur = np.zeros_like(act), 0.0
aa, ar = np.exp(-64 / (0.012 * SR)), np.exp(-64 / (0.28 * SR))
for i, v in enumerate(act):
    k = aa if v > cur else ar
    cur = k * cur + (1 - k) * v
    sm[i] = cur
duck = 1.0 - 0.30 * np.repeat(sm, 64)[:N]        # max -3.1 dB
duck_half = 1.0 - 0.15 * np.repeat(sm, 64)[:N]   # max -1.4 dB (cue hits)

# --- ambience bus -----------------------------------------------------------
amb = np.zeros(N)
night = looped(decode("night"))
# crickets: hook + park dusk, STOP when streetlights turn red (town goes quiet)
amb += night * env([(0, .55), (3.4, .55), (4.2, .10), (9.0, .10),
                    (12.4, .35), (15.6, .45), (RED - 0.05, .45),
                    (RED + 0.20, 0), (DUR, 0)])
wind = lowpass(looped(decode("wind"), offset=5.0), 1400)
amb += wind * env([(0, .20), (3.6, .10), (12.4, .16), (15.03, .30),
                   (RED, .55), (17.96, .45), (RAN, .65), (HOME_IN, .22),
                   (HOME_IN + 0.6, .10), (DUR, .08)])
room = looped(decode("room-tone"), offset=2.0)
amb += room * env([(0, 0), (HOME_IN, 0), (HOME_IN + 0.8, .22), (DUR, .20)])
amb *= duck

# --- one-shots bus ----------------------------------------------------------
one = np.zeros(N)       # full-duck hits
cue = np.zeros(N)       # half-duck cue hits (knock / heartbeat)
steps_src = decode("footsteps")
step_slices = [steps_src[int(a * SR):int(b * SR)]
               for a, b in [(0.03, 0.58), (0.60, 1.14), (1.14, 1.72), (1.72, 2.40)]]
# hook: Leo walks toward camera
for i, at in enumerate(np.arange(0.25, 3.35, 0.57)):
    place(one, step_slices[i % 4], at, 0.10)
# faceless man: slow distant steps under last light
for i, at in enumerate((18.10, 18.90, 19.70)):
    place(one, step_slices[i % 4], at, 0.05, lowpass=700)
# sprint home: sliced steps at running cadence
for i, at in enumerate(np.arange(RAN + 0.09, HOME_IN - 0.1, 0.30)):
    place(one, step_slices[i % 4], at, 0.16)
# riser tail ending exactly on the red snap
riser = decode("riser")
place(one, riser[int(2.3 * SR):], RED - 1.2, 0.12, fade_in=0.15, fade_out=0.02)
# distant thunder under "Outside," (lowpassed = far away, no crack up front)
place(one, decode("thunder"), OUTSIDE - 0.14, 0.14, lowpass=800)
# door: lock-in thud + faint handle-turn thud
door = decode("door")
place(one, door, 24.90, 0.20)  # shot9 lock turn ~t0+1.6
place(one, door, HANDLE, 0.07, lowpass=600)
# heartbeat: red freeze -> knock -> cliffhanger, rising
for at, g in [(RED + 0.07, .14), (18.00, .12), (25.90, .16), (27.80, .18),
              (29.70, .16), (32.30, .18), (34.70, .22), (36.60, .20),
              (38.20, .24)]:
    place(cue, decode("heartbeat"), at, g)
# knock: file spacing is 0.18s but door-shake animation is every 0.42s
# (shots.py s10: tk + i*0.42), so slice the 3 knocks and re-space to sync
knock_src = decode("knock")
for i, (a, b) in enumerate([(0.0, 0.18), (0.18, 0.36), (0.36, 0.70)]):
    place(cue, knock_src[int(a * SR):int(b * SR)], KNOCK + i * 0.42, 0.30,
          fade_out=0.05)
one *= duck
cue *= duck_half
oneshots = one + cue

voice_rms = np.sqrt(np.mean(voice ** 2))
target = voice_rms * 10 ** (-14.5 / 20)
k = target / np.sqrt(np.mean((amb + oneshots) ** 2))
amb, oneshots = amb * k, oneshots * k
full = amb + oneshots
assert abs(full).max() < 10 ** (-9 / 20), abs(full).max()
save(os.path.join(STEMS, "foley_ambience_40s.wav"), amb)
save(os.path.join(STEMS, "foley_oneshots_40s.wav"), oneshots)
save(os.path.join(STEMS, "foley_full_40s.wav"), full)
print(f"voice rms {20*np.log10(voice_rms):.1f} dBFS; full stem "
      f"{20*np.log10(np.sqrt(np.mean(full**2))):.1f} dBFS (-14.5 dB under voice)")

# --- preview premaster: v7 recipe with this stem REPLACING foley_synth_v7 --
music = load_wav(os.path.join(ROOT, "ep1-redo-audio/music_v6.wav"))
amb6 = load_wav(os.path.join(ROOT, "ep1-redo-audio/amb_v6.wav"))
sfx6 = load_wav(os.path.join(ROOT, "ep1-redo-audio/sfx_v6.wav"))
pre = voice + 0.50 * music + 0.80 * amb6 + 0.90 * sfx6 + full
peak = abs(pre).max()
if peak > 0.89:
    pre *= 0.89 / peak
save(os.path.join(OUT, "premaster_v7_foley.wav"), pre)
print("next: ffmpeg loudnorm premaster_v7_foley.wav -> mix_preview_foley.wav "
      "(-15 LUFS, same as mix_v7)")
