#!/usr/bin/env python3
"""Voice blend A/B: Kokoro style-vector interpolation (original implementation).
Run with kit venv: ../kit-work/RobloxStories/.venv/bin/python voice_blend_ab.py [w_michael]
Blends am_puck (config tts_voice / sample a) + am_michael (lively sample b, v5 pick)
by weighted mean of (510,1,256) style tensors; kokoro_onnx create() accepts NDArray voice.
Same 51-word opening + recipe as output/voice-samples-v5/b (speed 1.3, atempo 1.22, -16 LUFS)
so it is directly A/B-able against a/b/c. Does NOT touch final voice/words.json."""
import os, subprocess, sys, wave
import numpy as np
from kokoro_onnx import Kokoro
HERE=os.path.dirname(os.path.abspath(__file__))
STUDIO=os.path.expanduser("~/workspace/in-this-town-prototype/kit-work/RobloxStories")
TEXT=("In this town, if the streetlights turn red, lock your door and never answer a knock. "
      "I'm Leo, and tonight Maya and I had until nine to get home. "
      "Mr. Finn warned us, red means town counts you as missing. "
      "Maya laughed, she owed me three dollars, and missing people can't collect debts.")
w=float(sys.argv[1]) if len(sys.argv)>1 else 0.5
k=Kokoro(os.path.join(STUDIO,"models/kokoro-v1.0.onnx"),os.path.join(STUDIO,"models/voices-v1.0.bin"))
style=((1-w)*k.get_voice_style("am_puck")+w*k.get_voice_style("am_michael")).astype(np.float32)
parts=[]; sr=None
for sent in TEXT.split(". "):
 s=sent.strip()
 if not s: continue
 if not s.endswith("."): s+="."
 samples,sr=k.create(s,voice=style,speed=1.3,lang="en-us")
 parts.append(np.asarray(samples,dtype=np.float32)); parts.append(np.zeros(int(sr*0.14),dtype=np.float32))
audio=np.concatenate(parts); peak=float(np.max(np.abs(audio))) or 1.0
wav=os.path.join(HERE,"_blend.wav")
with wave.open(wav,"wb") as f:
 f.setnchannels(1); f.setsampwidth(2); f.setframerate(sr)
 f.writeframes((audio/peak*0.95*32767).astype("<i2").tobytes())
out=os.path.join(HERE,f"voice-blend-puck{int((1-w)*100)}-michael{int(w*100)}.mp3")
subprocess.run(["ffmpeg","-y","-v","error","-i",wav,"-af","atempo=1.22,loudnorm=I=-16:TP=-1.5:LRA=11",
 "-ar","44100","-codec:a","libmp3lame","-b:a","160k",out],check=True)
dur=float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",out],
 capture_output=True,text=True).stdout)
print(f"{out}: {dur:.2f}s, {len(TEXT.split())} words = {len(TEXT.split())/dur*60:.0f} wpm (b/am_michael was 12.78s)")
