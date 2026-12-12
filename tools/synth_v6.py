#!/usr/bin/env python3
"""
Ep1 redo v6 audio stems — ORIGINAL procedural synth (numpy/scipy only).

No samples from any pack/repo clone are used. Horror layers (heartbeat,
stinger, drone, fluorescent hum, static/VHS, scrape, drip, bell,
whisper-noise, riser, impact, tape saturation) are synthesized here from
sines / filtered noise with a fixed RNG seed.

Bases kept from the v5/v6 six-cue mix (tools/finish_v6.py):
  - music_ours.wav  (our own procedural chord pad, six-cue gain envelope)
  - amb_town.wav    (town-work amb_* beds, BigSoundBank royalty-free)
  - sfx rebuilt from town-work/assets/sfx (Kenney CC0 / BigSoundBank)
    using the same cue placements as finish_v6.py, except the shoe whoosh
    starts 2 frames (2/24 s) early, per sync-point practice.
Voice (voice.wav) is NOT modified and NOT included in any stem; it is only
read to derive a sidechain-style ducking envelope for music/amb.

Output: music_v6.wav / amb_v6.wav / sfx_v6.wav, 48 kHz mono 16-bit, 40.0 s.
No muxing. Existing files are never overwritten (new output directory).
"""
import json, os, wave
import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000
DUR = 40.0
N = int(DUR * SR)
ROOT = os.path.expanduser("~/workspace/in-this-town-prototype")
AUDIO = os.path.join(ROOT, "kit-work/RobloxStories/videos/red_v6/audio")
TOWN_SFX = os.path.join(ROOT, "town-work/assets/sfx")
OUT = os.path.join(ROOT, "ep1-redo-audio")
rng = np.random.default_rng(20261211)
t = np.arange(N) / SR

words = json.load(open(os.path.join(AUDIO, "words.json")))
cues = json.load(open(os.path.join(AUDIO, "cues.json")))
def wt(i): return words[i]["start"]
TROUBLE, DRIVE, SHOE, HOLD, LIFT, HOME = wt(67), wt(91), wt(98), wt(103), wt(127), wt(163)
RED = wt(71)          # "red" — stinger/impact hit inside the trouble cue
FRAME = 1.0 / 24.0

# ---------------------------------------------------------------- helpers
def load_wav(path):
    with wave.open(path, "rb") as w:
        sr, ch, frames = w.getframerate(), w.getnchannels(), w.getnframes()
        raw = w.readframes(frames)
    x = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    if ch > 1:
        x = x.reshape(-1, ch).mean(axis=1)
    if sr != SR:
        idx = np.linspace(0, len(x) - 1, int(len(x) * SR / sr))
        x = np.interp(idx, np.arange(len(x)), x)
    return x

def fit(x):
    """Trim / zero-pad to exactly 40.0 s."""
    if len(x) >= N:
        return x[:N].copy()
    return np.pad(x, (0, N - len(x)))

def add(dst, snd, at, gain=1.0):
    a = int(round(at * SR))
    if a >= len(dst) or a + len(snd) <= 0:
        return
    s0 = max(0, -a); d0 = max(0, a)
    m = min(len(snd) - s0, len(dst) - d0)
    if m > 0:
        dst[d0:d0 + m] += snd[s0:s0 + m] * gain

def bp(x, lo, hi, order=4):
    return sosfilt(butter(order, [lo, hi], btype="band", fs=SR, output="sos"), x)

def lp(x, hi, order=4):
    return sosfilt(butter(order, hi, btype="low", fs=SR, output="sos"), x)

def hp(x, lo, order=2):
    return sosfilt(butter(order, lo, btype="high", fs=SR, output="sos"), x)

def section_env(t0, t1, fade=0.6):
    e = np.clip((t - t0) / fade, 0, 1) * np.clip((t1 - t) / fade, 0, 1)
    return e * e * (3 - 2 * e)  # smoothstep edges

def noise(dur):
    return rng.standard_normal(int(dur * SR))

# ------------------------------------------------- original synth layers
def heartbeat(t0, t1, bpm0, bpm1, gain):
    """Lub-dub: pitch-dropping low sine thumps, tempo ramps bpm0->bpm1."""
    out = np.zeros(N)
    beat_t, phase = t0, 0.0
    while beat_t < t1:
        bpm = bpm0 + (bpm1 - bpm0) * (beat_t - t0) / max(t1 - t0, 1e-6)
        for off, g, f0 in ((0.0, 1.0, 62.0), (0.16, 0.55, 52.0)):  # lub, dub
            tt = np.arange(int(0.28 * SR)) / SR
            f = f0 * np.exp(-tt * 6) + 38
            ph = 2 * np.pi * np.cumsum(f) / SR
            thump = np.sin(ph) * np.exp(-tt * 14) * (1 - np.exp(-tt * 220))
            add(out, thump, beat_t + off, gain * g)
        beat_t += 60.0 / bpm
    return out * section_env(t0 - 0.1, t1 + 0.2, 0.5)

def drone():
    """Detuned low drone; swells trouble->drive, thins in hold, back at lift."""
    base = (np.sin(2*np.pi*55.0*t) + 0.7*np.sin(2*np.pi*55.6*t)
            + 0.45*np.sin(2*np.pi*82.41*t) + 0.25*np.sin(2*np.pi*110.3*t))
    base *= 0.75 + 0.25 * np.sin(2*np.pi*0.11*t)
    env = (0.25 * section_env(0, TROUBLE, 2.0)
           + 1.0 * section_env(TROUBLE, DRIVE, 1.2)
           + 0.8 * section_env(DRIVE, HOLD, 0.8)
           + 0.35 * section_env(HOLD, LIFT, 1.0)
           + 0.95 * section_env(LIFT, HOME, 1.0)
           + 0.7 * section_env(HOME, DUR, 0.8))
    return lp(base, 300) * env * 0.055

def stinger(dur=1.6, gain=0.16):
    """Dissonant cluster (m2 + tritone partials) with bowed-noise edge."""
    tt = np.arange(int(dur * SR)) / SR
    x = np.zeros_like(tt)
    for f, g in ((220.0, 1.0), (233.08, 0.9), (311.13, 0.7), (466.16, 0.45), (622.25, 0.3)):
        x += g * np.sin(2*np.pi*f*tt + 0.6*np.sin(2*np.pi*5.3*tt))  # slight vibrato wobble
    x += 0.35 * bp(noise(dur), 1800, 5200) * np.exp(-tt * 3.5)
    env = (1 - np.exp(-tt * 90)) * np.exp(-tt * 2.6)
    return x * env * gain / 2.2

def riser(dur, gain=0.13):
    """Noise + sine sweep that ENDS exactly on its hit (placed backwards)."""
    tt = np.arange(int(dur * SR)) / SR
    sweep_f = 180 * (1400 / 180) ** (tt / dur)
    sweep = np.sin(2*np.pi*np.cumsum(sweep_f)/SR)
    nz = bp(noise(dur), 400, 6000)
    # brighten noise over time by mixing in a highpassed copy progressively
    nz = nz * (0.4 + 0.6 * tt / dur) + hp(noise(dur), 5000) * (tt / dur) ** 2 * 0.5
    env = (tt / dur) ** 1.8
    env[-int(0.012*SR):] *= np.linspace(1, 0.15, int(0.012*SR))  # tiny pre-hit dip
    return (0.55 * sweep + 0.45 * nz) * env * gain

def impact(gain=0.5):
    """Sub drop + filtered noise thud."""
    tt = np.arange(int(0.9 * SR)) / SR
    f = 120 * np.exp(-tt * 7) + 34
    sub = np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-tt * 5.5)
    thud = lp(noise(0.9), 900) * np.exp(-tt * 16)
    return (sub + 0.6 * thud) * gain

def bell(gain=0.14, dur=2.8):
    """Inharmonic partials, long decay — distant town bell."""
    tt = np.arange(int(dur * SR)) / SR
    x = np.zeros_like(tt)
    for ratio, g, dec in ((1.0, 1.0, 1.1), (2.02, 0.6, 1.8), (2.74, 0.45, 2.6),
                          (3.76, 0.3, 3.6), (5.4, 0.15, 5.0)):
        x += g * np.sin(2*np.pi*196.0*ratio*tt) * np.exp(-tt * dec)
    return x * (1 - np.exp(-tt * 300)) * gain

def fluorescent_hum():
    """120 Hz mains hum + harmonics, flicker AM. Dies when lights are killed."""
    flicker = 0.82 + 0.18 * np.sin(2*np.pi*7.7*t) * np.sin(2*np.pi*0.37*t)
    # random sputter dropouts, denser near the end of the indoor section
    gate = (rng.random(N) > 0.0006).astype(float)
    gate = lp(gate, 30) / max(lp(gate, 30).max(), 1e-9)
    hum = (np.sin(2*np.pi*120*t) + 0.5*np.sin(2*np.pi*240*t)
           + 0.28*np.sin(2*np.pi*360*t) + 0.12*np.sin(2*np.pi*480*t))
    env = (0.55 * section_env(TROUBLE, HOLD, 0.8)          # streetlights, red
           + 0.8 * section_env(HOLD, wt(109), 0.4)          # indoors, until "lights,"
           + 0.3 * section_env(LIFT, HOME, 1.2))            # faint, outside voice
    return hum * flicker * np.clip(gate, 0.25, 1.0) * env * 0.016

def vhs_static():
    """Continuous tape hiss + tracking-glitch bursts at trouble/lift/home."""
    hiss = hp(noise(DUR), 3500) * 0.0045
    hiss *= 0.8 + 0.2 * np.sin(2*np.pi*0.23*t)             # slow wow in level
    out = hiss * section_env(0, DUR, 1.5)
    for t0 in (TROUBLE, LIFT, HOME):
        tt = np.arange(int(0.35 * SR)) / SR
        burst = bp(noise(0.35), 900, 7000) * np.exp(-tt * 9)
        chirp = np.sin(2*np.pi*(2600 - 5200*tt)*tt) * np.exp(-tt * 14) * 0.4
        add(out, burst + chirp, t0 - 0.05, 0.05)
    return out

def drip(gain=0.10):
    """Pitch-dropping sine blip + tiny splash — indoor leak in the hold."""
    tt = np.arange(int(0.22 * SR)) / SR
    f = 1450 * np.exp(-tt * 22) + 620
    blip = np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-tt * 26) * (1 - np.exp(-tt * 400))
    splash = bp(noise(0.22), 2500, 8000) * np.exp(-tt * 40) * 0.25
    return (blip + splash) * gain

def scrape(dur=0.75, gain=0.16):
    """Resonant filtered-noise scrape (door handle / shadow at window)."""
    tt = np.arange(int(dur * SR)) / SR
    nz = noise(dur)
    # sweep a narrow band by crossfading three fixed bands
    lo, mid, hi = bp(nz, 500, 1100), bp(nz, 1100, 2400), bp(nz, 2400, 4800)
    u = tt / dur
    x = lo * (1-u)**2 + mid * 2*u*(1-u) + hi * u**2
    env = np.sin(np.pi * np.clip(u, 0, 1)) ** 1.5
    creak = np.sin(2*np.pi*(140 + 90*np.sin(2*np.pi*2.2*tt))*tt) * 0.18 * env
    return (x * 1.6 + creak) * env * gain

def whisper_noise(dur=1.9, gain=0.075):
    """Breathy formant-swept noise — unintelligible whisper texture, no voice."""
    tt = np.arange(int(dur * SR)) / SR
    nz = noise(dur)
    # three formant bands, crossfaded like shifting vowels
    bands = [bp(nz, 300, 700), bp(nz, 900, 1600), bp(nz, 2000, 3400)]
    u = 0.5 + 0.5 * np.sin(2*np.pi*0.9*tt + 1.3*np.sin(2*np.pi*0.37*tt))
    x = bands[0]*(1-u) + bands[1]*u + bands[2]*0.5*np.sin(np.pi*u)
    # syllable-ish breath envelope: irregular pulses
    env = np.zeros_like(tt)
    pos = 0.0
    while pos < dur - 0.15:
        L = rng.uniform(0.12, 0.30)
        a, b = int(pos*SR), min(len(tt), int((pos+L)*SR))
        env[a:b] += np.sin(np.pi*np.arange(b-a)/max(b-a, 1)) ** 2 * rng.uniform(0.5, 1.0)
        pos += L + rng.uniform(0.03, 0.12)
    return hp(x, 250) * env * gain

def tape_saturate(x, drive=1.6):
    """Soft-clip saturation + gentle HF roll-off (tape), level-compensated."""
    y = np.tanh(drive * x) / np.tanh(drive * 0.5) * 0.5
    return lp(y, 9500)

# ------------------------------------------------------- voice ducking
voice = fit(load_wav(os.path.join(AUDIO, "voice.wav")))
def duck_gain(depth, attack_s=0.012, release_s=0.28):
    """Sidechain-style: gain dips under voice activity (RMS envelope)."""
    win = int(0.03 * SR)
    rms = np.sqrt(np.convolve(voice**2, np.ones(win)/win, mode="same") + 1e-12)
    act = np.clip(rms / 0.09, 0, 1)                      # activity 0..1
    # attack/release smoothing (one-pole, direction-dependent)
    a_att = np.exp(-1.0 / (attack_s * SR)); a_rel = np.exp(-1.0 / (release_s * SR))
    sm = np.zeros(N); cur = 0.0
    # block-wise for speed, 64-sample blocks
    blk = 64
    act_b = act.reshape(-1, blk).mean(axis=1)
    sm_b = np.zeros_like(act_b)
    aa = np.exp(-blk / (attack_s * SR)); ar = np.exp(-blk / (release_s * SR))
    for i, v in enumerate(act_b):
        coef = aa if v > cur else ar
        cur = coef * cur + (1 - coef) * v
        sm_b[i] = cur
    sm = np.repeat(sm_b, blk)[:N]
    return 1.0 - depth * sm

# ------------------------------------------------------------------ music
music_base = fit(load_wav(os.path.join(AUDIO, "music_ours.wav")))  # six-cue pad
music_bed = tape_saturate(music_base) + drone()
music_bed += heartbeat(TROUBLE, DRIVE, 74, 102, 0.20)   # trouble: pulse rises
music_bed += heartbeat(HOLD, LIFT, 62, 78, 0.13)        # hold: quiet, held breath
music_bed += heartbeat(LIFT, HOME, 88, 112, 0.19)       # lift: panic under voice
music = music_bed * duck_gain(depth=0.38)               # duck bed under voice
# accents post-duck so sync hits still land:
add(music, riser(1.05), TROUBLE - 1.05)                 # riser ENDS on trouble
add(music, stinger(gain=0.17), RED)                     # hit on "red"
add(music, riser(1.15), LIFT - 1.15)                    # riser ENDS on "Outside,"
add(music, stinger(gain=0.15), LIFT)
add(music, riser(1.2), HOME - 1.2)                      # riser ENDS on cliffhanger
add(music, stinger(dur=2.4, gain=0.13), HOME)

# -------------------------------------------------------------------- amb
amb_base = fit(load_wav(os.path.join(AUDIO, "amb_town.wav")))
amb_bed = amb_base + fluorescent_hum() + vhs_static()
amb = amb_bed * duck_gain(depth=0.28)
for t0, g in ((25.45, 0.09), (28.62, 0.07), (33.95, 0.08)):   # drips in hold/lift
    add(amb, drip(g), t0)

# -------------------------------------------------------------------- sfx
# Rebuilt exactly as finish_v6.py (town SFX), whoosh 2 frames early.
sfx = np.zeros(N)
def alarm():
    tt = np.arange(int(0.7 * SR)) / SR
    return 0.22 * np.sin(2*np.pi*(880 + 220*np.sin(2*np.pi*6*tt))*tt) * np.exp(-tt * 2.5)
for c in cues:
    if c["name"] == "door":
        add(sfx, load_wav(os.path.join(TOWN_SFX, "wood_knock_0.wav")), c["t"], 1.4 * c.get("vol", 1))
        add(sfx, load_wav(os.path.join(TOWN_SFX, "door_close_1.wav")), c["t"] + 0.02, 0.35 * c.get("vol", 1))
    elif c["name"] == "alarm":
        add(sfx, alarm(), c["t"], c.get("vol", 1))
    elif c["name"] == "footsteps":
        for i in range(10):
            add(sfx, load_wav(os.path.join(TOWN_SFX, f"step_concrete_{i%5}.wav")), c["t"] + i * 0.27, 0.9)
add(sfx, load_wav(os.path.join(TOWN_SFX, "whoosh_0.wav")), SHOE - 2 * FRAME, 0.5)
# original synth accents:
add(sfx, impact(0.42), RED)                             # streetlights turn red
add(sfx, bell(0.11), TROUBLE)                           # distant bell, trouble cue
add(sfx, impact(0.30), HOLD)                            # door locked / inside
add(sfx, whisper_noise(1.9, 0.070), LIFT + 0.45)        # outside "Maya" texture
add(sfx, scrape(0.75, 0.15), wt(154))                   # handle turned
add(sfx, scrape(0.9, 0.11), wt(159))                    # shadow pressed to window
add(sfx, impact(0.38), HOME)                            # cliffhanger hit
add(sfx, bell(0.13), HOME)                              # bell under final lines
add(sfx, whisper_noise(1.5, 0.055), HOME + 0.25)        # whisper under "whispered"

# ------------------------------------------------------------- finalize
def finalize(x, peak_target):
    peak = np.max(np.abs(x))
    if peak > peak_target:
        x = x * (peak_target / peak)
    # 12 ms end fade so the 40.0 s cut never clicks; 5 ms head fade
    x[:int(0.005*SR)] *= np.linspace(0, 1, int(0.005*SR))
    x[-int(0.012*SR):] *= np.linspace(1, 0, int(0.012*SR))
    return x

stems = {
    "music_v6.wav": finalize(music, 0.50),   # -6.0 dBFS ceiling
    "amb_v6.wav":   finalize(amb,   0.28),   # -11.1 dBFS ceiling
    "sfx_v6.wav":   finalize(sfx,   0.89),   # -1.0 dBFS ceiling
}
os.makedirs(OUT, exist_ok=True)
for name, x in stems.items():
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(os.path.join(OUT, name), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    peak = np.max(np.abs(x)); rms = np.sqrt(np.mean(x**2))
    print(f"{name}: {len(x)/SR:.3f}s peak {peak:.4f} ({20*np.log10(peak):.1f} dBFS) "
          f"rms {rms:.4f} ({20*np.log10(rms):.1f} dBFS) clipped={int(np.sum(np.abs(x) >= 1.0))}")

# simulated mux sum at suggested gains (pre-loudnorm, amix-style /4 noted in notes)
mix = voice + 0.50*stems["music_v6.wav"] + 0.80*stems["amb_v6.wav"] + 0.90*stems["sfx_v6.wav"]
print(f"sim mix (voice + .5 mus + .8 amb + .9 sfx): peak {np.max(np.abs(mix)):.3f} "
      f"rms {np.sqrt(np.mean(mix**2)):.4f}; with ffmpeg amix normalize (/4) peak "
      f"{np.max(np.abs(mix))/4:.3f} -> loudnorm I=-14 TP=-1 as in finish_v6.py")
print(f"beats trouble={TROUBLE:.3f} red={RED:.3f} drive={DRIVE:.3f} shoe={SHOE:.3f} "
      f"(whoosh at {SHOE-2*FRAME:.3f}) hold={HOLD:.3f} lift={LIFT:.3f} home={HOME:.3f}")
