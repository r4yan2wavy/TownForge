#!/usr/bin/env python3
"""Ep1 v7 updated audio: voice B + CC0 foley (re-cued to words_b) + music.

Anti-doubling: foley OWNS knock/heartbeat/footsteps/door/night/wind/room.
Synth side keeps only music pad+drone/stinger/risers(lift,home), hum/static
texture, alarm/impact/bell/whoosh/scrape/whisper. sfx_v6/amb_v6 NOT used
(they contain knock/heartbeat/footsteps + old-timing ambience).
Ducking: sidechain from voice_b (30ms RMS, 12ms att/280ms rel);
music depth .38, texture .28, foley max -3.1dB (knock/heartbeat -1.4dB).
Foley stem RMS -14.5dB under voice. Premaster peak<=0.89; loudnorm in mux.
Outputs ep1-v7-final/audio/{foley_full,music,texture,sfx_lite,premaster}.wav
"""
import json, os, subprocess, wave
import numpy as np
from scipy.signal import butter, sosfilt

SR, DUR = 48000, 40.0
N = int(SR * DUR)
ROOT = os.path.expanduser("~/workspace/in-this-town-prototype")
OUT = os.path.join(ROOT, "ep1-v7-final/audio"); os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(20261211)
t = np.arange(N) / SR
words = json.load(open(os.path.join(ROOT, "ep1-v7-voiceb/words_b.json")))
old_words = json.load(open(os.path.join(ROOT, "ep1-v7-final/words_voiceA.json.bak")))
def w(i): return words[i]["start"]
TROUBLE, RED, RAN, SHOE, HOME_IN = w(67), w(71), w(91), w(98), w(103)
KNOCK, OUTSIDE, HANDLE, HOME = w(118), w(127), w(154), w(163)
print(f"cues trouble={TROUBLE:.3f} red={RED:.3f} ran={RAN:.3f} inside={HOME_IN:.3f} "
      f"knock={KNOCK:.3f} outside={OUTSIDE:.3f} handle={HANDLE:.3f} home={HOME:.3f}")

def load_wav(path):
    with wave.open(path, "rb") as f:
        sr, ch, n = f.getframerate(), f.getnchannels(), f.getnframes()
        x = np.frombuffer(f.readframes(n), dtype="<i2").astype(np.float64) / 32768
    if ch > 1: x = x.reshape(-1, ch).mean(1)
    assert sr == SR, (path, sr)
    return np.pad(x[:N], (0, max(0, N - len(x))))

def save(name, x):
    x = x.copy()
    x[:240] *= np.linspace(0, 1, 240); x[-576:] *= np.linspace(1, 0, 576)
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(os.path.join(OUT, name), "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR)
        f.writeframes(pcm.tobytes())
    print(f"{name}: peak {20*np.log10(abs(x).max()):.1f} dBFS "
          f"rms {20*np.log10(np.sqrt(np.mean(x**2))):.1f} dBFS clipped={int(np.sum(np.abs(x)>=1))}")
    return x

def filt(x, kind, f, order=4):
    return sosfilt(butter(order, f, btype=kind, fs=SR, output="sos"), x)
def env(points): return np.interp(t, [p[0] for p in points], [p[1] for p in points])
def section_env(t0, t1, fade=0.6):
    e = np.clip((t - t0) / fade, 0, 1) * np.clip((t1 - t) / fade, 0, 1)
    return e * e * (3 - 2 * e)
def noise(dur): return rng.standard_normal(int(dur * SR))
def add(dst, snd, at, gain=1.0):
    a = int(round(at * SR)); s0 = max(0, -a); d0 = max(0, a)
    m = min(len(snd) - s0, len(dst) - d0)
    if m > 0 and a < len(dst): dst[d0:d0+m] += snd[s0:s0+m] * gain

voice = load_wav(os.path.join(ROOT, "ep1-v7-voiceb/voice_b.wav"))
voice_rms = np.sqrt(np.mean(voice ** 2))

def duck(depth):
    win = int(0.03 * SR)
    rms = np.sqrt(np.convolve(voice**2, np.ones(win)/win, mode="same") + 1e-12)
    act = np.clip(rms / 0.09, 0, 1).reshape(-1, 64).mean(1)
    sm = np.zeros_like(act); cur = 0.0
    aa, ar = np.exp(-64/(0.012*SR)), np.exp(-64/(0.28*SR))
    for i, v in enumerate(act):
        k = aa if v > cur else ar; cur = k*cur + (1-k)*v; sm[i] = cur
    return 1.0 - depth * np.repeat(sm, 64)[:N]

# ============================ FOLEY (CC0) ============================
SRC = os.path.join(ROOT, "ep1-v7-foley/source")
def decode(name):
    ch = 1 if name in ("knock", "heartbeat", "footsteps") else 2
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(SRC, name + ".flac"),
                        "-f", "f32le", "-acodec", "pcm_f32le", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(p.stdout, dtype="<f4").reshape(-1, ch).astype(np.float64).mean(1)
def looped(x, offset=0.0):
    s = int(offset * SR) % len(x)
    return np.tile(x, int(np.ceil((N + s) / len(x))) + 1)[s:s+N]
def place(track, clip, at, gain, fade_in=0.005, fade_out=0.03, lowpass=None):
    if lowpass: clip = filt(clip, "low", lowpass)
    clip = clip.copy() * gain
    fi, fo = int(fade_in*SR), int(fade_out*SR)
    if fi: clip[:fi] *= np.linspace(0, 1, fi)
    if fo and len(clip) > fo: clip[-fo:] *= np.linspace(1, 0, fo)
    add(track, clip, at)

amb = np.zeros(N)
amb += looped(decode("night")) * env([(0,.55),(w(16),.55),(w(16)+0.8,.10),(w(40),.10),
        (w(53),.35),(RED-0.5,.45),(RED-0.05,.45),(RED+0.20,0),(DUR,0)])  # crickets cut at red
amb += filt(looped(decode("wind"), 5.0), "low", 1400) * env([(0,.20),(w(16),.10),
        (w(53),.16),(TROUBLE,.30),(RED,.55),(w(78),.45),(RAN,.65),
        (HOME_IN,.22),(HOME_IN+0.6,.10),(DUR,.08)])
amb += looped(decode("room-tone"), 2.0) * env([(0,0),(HOME_IN,0),(HOME_IN+0.8,.22),(DUR,.20)])
amb *= duck(0.30)

one, cue = np.zeros(N), np.zeros(N)
steps = decode("footsteps")
slices = [steps[int(a*SR):int(b*SR)] for a, b in [(0.03,0.58),(0.60,1.14),(1.14,1.72),(1.72,2.40)]]
for i, at in enumerate(np.arange(0.25, w(16)-0.2, 0.57)): place(one, slices[i%4], at, 0.10)
for i, off in enumerate((0.14, 0.94, 1.74)): place(one, slices[i%4], w(78)+off, 0.05, lowpass=700)
for i, at in enumerate(np.arange(RAN+0.09, HOME_IN-0.1, 0.30)): place(one, slices[i%4], at, 0.16)
place(one, decode("riser")[int(2.3*SR):], RED-1.2, 0.12, fade_in=0.15, fade_out=0.02)
place(one, decode("thunder"), OUTSIDE-0.14, 0.14, lowpass=800)
door = decode("door")
place(one, door, HOME_IN+1.55, 0.20)                    # shot9 lock turn
place(one, door, HANDLE, 0.07, lowpass=600)             # handle thud
for at, g in [(RED+0.07,.14),(w(78)+0.05,.12),(w(115)+0.13,.16),(w(121),.18),
              (w(129),.16),(w(140),.18),(w(152),.22),(w(160),.20),(w(166),.24)]:
    place(cue, decode("heartbeat"), at, g)
knock_src = decode("knock")
for i, (a, b) in enumerate([(0.0,0.18),(0.18,0.36),(0.36,0.70)]):
    place(cue, knock_src[int(a*SR):int(b*SR)], KNOCK+i*0.42, 0.30, fade_out=0.05)
oneshots = one*duck(0.30) + cue*duck(0.15)
k = (voice_rms * 10**(-14.5/20)) / np.sqrt(np.mean((amb+oneshots)**2))
amb, oneshots = amb*k, oneshots*k
foley = amb + oneshots
assert abs(foley).max() < 10**(-9/20), abs(foley).max()
save("foley_ambience.wav", amb); save("foley_oneshots.wav", oneshots)
save("foley_full.wav", foley)
print(f"foley -14.5dB under voice (voice rms {20*np.log10(voice_rms):.1f} dBFS)")

# ============================ MUSIC (synth, no heartbeat) ============================
def warp_old_to_new(x):
    """Piecewise-linear time warp voice-A timeline -> voice-B (word anchors)."""
    oa = np.array([0.0] + [q["start"] for q in old_words] + [40.0])
    na = np.array([0.0] + [q["start"] for q in words] + [40.0])
    src_t = np.interp(t, na, oa)
    return np.interp(src_t*SR, np.arange(N), x)
pad = warp_old_to_new(load_wav(os.path.join(
    ROOT, "kit-work/RobloxStories/videos/red_v6/audio/music_ours.wav")))
pad = filt(np.tanh(1.6*pad)/np.tanh(0.8)*0.5, "low", 9500)  # tape saturate
drone_base = (np.sin(2*np.pi*55*t)+0.7*np.sin(2*np.pi*55.6*t)
              +0.45*np.sin(2*np.pi*82.41*t)+0.25*np.sin(2*np.pi*110.3*t))
drone_base *= 0.75+0.25*np.sin(2*np.pi*0.11*t)
drone = filt(drone_base, "low", 300) * 0.055 * (
    0.25*section_env(0,TROUBLE,2.0)+1.0*section_env(TROUBLE,RAN,1.2)
    +0.8*section_env(RAN,HOME_IN,0.8)+0.35*section_env(HOME_IN,OUTSIDE,1.0)
    +0.95*section_env(OUTSIDE,HOME,1.0)+0.7*section_env(HOME,DUR,0.8))
def stinger(dur=1.6, gain=0.16):
    tt = np.arange(int(dur*SR))/SR; x = np.zeros_like(tt)
    for f, g in ((220,1),(233.08,.9),(311.13,.7),(466.16,.45),(622.25,.3)):
        x += g*np.sin(2*np.pi*f*tt+0.6*np.sin(2*np.pi*5.3*tt))
    x += 0.35*filt(noise(dur), "band", [1800,5200])*np.exp(-tt*3.5)
    return x*(1-np.exp(-tt*90))*np.exp(-tt*2.6)*gain/2.2
def riser(dur, gain=0.13):
    tt = np.arange(int(dur*SR))/SR
    sweep = np.sin(2*np.pi*np.cumsum(180*(1400/180)**(tt/dur))/SR)
    nz = filt(noise(dur), "band", [400,6000])
    nz = nz*(0.4+0.6*tt/dur)+filt(noise(dur), "high", 5000, 2)*(tt/dur)**2*0.5
    e = (tt/dur)**1.8; e[-int(0.012*SR):] *= np.linspace(1,0.15,int(0.012*SR))
    return (0.55*sweep+0.45*nz)*e*gain
music = (pad+drone)*duck(0.38)
add(music, stinger(1.6,0.17), RED)
add(music, riser(1.15), OUTSIDE-1.15); add(music, stinger(1.6,0.15), OUTSIDE)
add(music, riser(1.2), HOME-1.2);      add(music, stinger(2.4,0.13), HOME)
if abs(music).max() > 0.50: music *= 0.50/abs(music).max()
save("music.wav", music)

# ============================ TEXTURE (hum/static/drip) ============================
flicker = 0.82+0.18*np.sin(2*np.pi*7.7*t)*np.sin(2*np.pi*0.37*t)
gate = filt((rng.random(N) > 0.0006).astype(float), "low", 30)
gate = gate/max(gate.max(),1e-9)
hum = (np.sin(2*np.pi*120*t)+0.5*np.sin(2*np.pi*240*t)
       +0.28*np.sin(2*np.pi*360*t)+0.12*np.sin(2*np.pi*480*t))
hum *= flicker*np.clip(gate,0.25,1.0)*0.016*(
    0.55*section_env(TROUBLE,HOME_IN,0.8)+0.8*section_env(HOME_IN,w(109),0.4)
    +0.3*section_env(OUTSIDE,HOME,1.2))
hiss = filt(noise(DUR), "high", 3500, 2)*0.0045*(0.8+0.2*np.sin(2*np.pi*0.23*t))
static = hiss*section_env(0,DUR,1.5)
for t0 in (TROUBLE, OUTSIDE, HOME):
    tt = np.arange(int(0.35*SR))/SR
    add(static, filt(noise(0.35),"band",[900,7000])*np.exp(-tt*9)
        +np.sin(2*np.pi*(2600-5200*tt)*tt)*np.exp(-tt*14)*0.4, t0-0.05, 0.05)
texture = (hum+static)*duck(0.28)
def drip(gain):
    tt = np.arange(int(0.22*SR))/SR
    blip = np.sin(2*np.pi*np.cumsum(1450*np.exp(-tt*22)+620)/SR)*np.exp(-tt*26)*(1-np.exp(-tt*400))
    return (blip+filt(noise(0.22),"band",[2500,8000])*np.exp(-tt*40)*0.25)*gain
for at, g in ((w(115)-0.3,0.09),(OUTSIDE-0.47,0.07),(w(148),0.08)):
    add(texture, drip(g), at)
save("texture.wav", texture)

# ============================ SFX LITE (no knock/heart/steps/door) ============================
def impact(gain):
    tt = np.arange(int(0.9*SR))/SR
    return (np.sin(2*np.pi*np.cumsum(120*np.exp(-tt*7)+34)/SR)*np.exp(-tt*5.5)
            +0.6*filt(noise(0.9),"low",900)*np.exp(-tt*16))*gain
def bell(gain, dur=2.8):
    tt = np.arange(int(dur*SR))/SR; x = np.zeros_like(tt)
    for r,g,d in ((1,1,1.1),(2.02,.6,1.8),(2.74,.45,2.6),(3.76,.3,3.6),(5.4,.15,5.0)):
        x += g*np.sin(2*np.pi*196*r*tt)*np.exp(-tt*d)
    return x*(1-np.exp(-tt*300))*gain
def scrape(dur, gain):
    tt = np.arange(int(dur*SR))/SR; nz = noise(dur); u = tt/dur
    x = (filt(nz,"band",[500,1100])*(1-u)**2+2*filt(nz,"band",[1100,2400])*u*(1-u)
         +filt(nz,"band",[2400,4800])*u**2)
    e = np.sin(np.pi*np.clip(u,0,1))**1.5
    return (x*1.6+np.sin(2*np.pi*(140+90*np.sin(2*np.pi*2.2*tt))*tt)*0.18*e)*e*gain
def whisper(dur, gain):
    tt = np.arange(int(dur*SR))/SR; nz = noise(dur)
    bands = [filt(nz,"band",[300,700]),filt(nz,"band",[900,1600]),filt(nz,"band",[2000,3400])]
    u = 0.5+0.5*np.sin(2*np.pi*0.9*tt+1.3*np.sin(2*np.pi*0.37*tt))
    x = bands[0]*(1-u)+bands[1]*u+bands[2]*0.5*np.sin(np.pi*u)
    e = np.zeros_like(tt); pos = 0.0
    while pos < dur-0.15:
        L = rng.uniform(0.12,0.30); a,b = int(pos*SR), min(len(tt),int((pos+L)*SR))
        e[a:b] += np.sin(np.pi*np.arange(b-a)/max(b-a,1))**2*rng.uniform(0.5,1.0)
        pos += L+rng.uniform(0.03,0.12)
    return filt(x,"high",250,2)*e*gain
sfx = np.zeros(N)
tt = np.arange(int(0.7*SR))/SR
add(sfx, 0.22*np.sin(2*np.pi*(880+220*np.sin(2*np.pi*6*tt))*tt)*np.exp(-tt*2.5), w(70), 0.5)  # alarm
whoosh = load_wav(os.path.join(ROOT, "town-work/assets/sfx/whoosh_0.wav"))
nz = np.nonzero(np.abs(whoosh) > 1e-4)[0]
add(sfx, whoosh[nz[0]:nz[-1]+1] if len(nz) else whoosh, SHOE-2/24, 0.5)
add(sfx, impact(0.42), RED); add(sfx, bell(0.11), TROUBLE); add(sfx, impact(0.30), HOME_IN)
add(sfx, whisper(1.9,0.070), OUTSIDE+0.45)
add(sfx, scrape(0.75,0.15), HANDLE); add(sfx, scrape(0.9,0.11), w(159))
add(sfx, impact(0.38), HOME); add(sfx, bell(0.13), HOME); add(sfx, whisper(1.5,0.055), HOME+0.25)
if abs(sfx).max() > 0.89: sfx *= 0.89/abs(sfx).max()
save("sfx_lite.wav", sfx)

# ============================ PREMASTER ============================
pre = voice + 0.50*music + 0.80*texture + 0.90*sfx + 1.00*foley
if abs(pre).max() > 0.89: pre *= 0.89/abs(pre).max()
save("premaster.wav", pre)
print("gains voice1.0 music0.50 texture0.80 sfx_lite0.90 foley1.00; "
      "NO sfx_v6/amb_v6 (knock/heartbeat doubling avoided)")
