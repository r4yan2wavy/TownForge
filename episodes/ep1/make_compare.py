#!/usr/bin/env python3
"""v7old vs v7new compare sheet: same story beats (word-anchored times
per version), 8 exterior shots + knock + cliffhanger. Rows old/new."""
import json, os, subprocess
from PIL import Image, ImageDraw
ROOT = os.path.expanduser("~/workspace/in-this-town-prototype")
old_v = os.path.join(ROOT, "output/in-this-town-ep1-v7-pre-voiceb-backup.mp4")
new_v = os.path.join(ROOT, "output/in-this-town-ep1-v7.mp4")
ow = json.load(open(os.path.join(ROOT, "ep1-v7-final/words_voiceA.json.bak")))
nw = json.load(open(os.path.join(ROOT, "ep1-v7-voiceb/words_b.json")))
# (label, word index, offset s)
beats = [("1 HOOK", 8, 0), ("2 STORE", 22, 0), ("3 FINN", 34, 0),
         ("4 PARK", 46, 0), ("5 WATCH", 60, 0), ("6 RED", 73, 0),
         ("7 FACELESS", 84, 0), ("8 SPRINT", 96, 0),
         ("10 KNOCK", 118, 0.2), ("14 SHOE?", 172, 0)]
W, H = 216, 384
sheet = Image.new("RGB", (W*5, (H+26)*4), (18, 18, 22))
d = ImageDraw.Draw(sheet)
tmp = "/tmp/cmp_frame.png"
for row, (vid, words, tag) in enumerate([(old_v, ow, "v7 OLD (voice A)"),
                                         (new_v, nw, "v7 NEW (voice B+props)")]):
    for k, (label, wi, off) in enumerate(beats):
        tt = words[wi]["start"] + off
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(tt), "-i", vid,
                        "-frames:v", "1", tmp], check=True)
        im = Image.open(tmp).resize((W, H))
        x, y = (k % 5)*W, (row*2 + k//5)*(H+26)
        sheet.paste(im, (x, y+26))
        d.rectangle([x, y, x+W, y+26], fill=(0, 0, 0))
        d.text((x+6, y+6), f"{tag} | {label} {tt:.2f}s", fill=(255, 220, 80))
out = os.path.join(ROOT, "output/v7old-vs-v7new-compare.png")
sheet.save(out); print(out, sheet.size)
