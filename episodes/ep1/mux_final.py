#!/usr/bin/env python3
"""Mux Ep1 v7 updated: frames(540x960)->lanczos 1080x1920->punch(voiceB)
->grade->captions LAST; audio premaster two-pass loudnorm I=-15 TP=-1.
x264 crf19 medium (<=20MB target), aac 160k, faststart, exactly 40s/960f
(frames 1..965 @24fps trimmed to 40.000s)."""
import json, os, subprocess, sys
ROOT = os.path.expanduser("~/workspace/in-this-town-prototype")
FRAMES = os.path.join(ROOT, "kit-work/RobloxStories/videos/red_v7/frames/%04d.png")
CAP = os.path.join(ROOT, "ep1-v7-final/captions_v7b.ass")
PRE = os.path.join(ROOT, "ep1-v7-final/audio/premaster.wav")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "ep1-v7-final/candidate.mp4")
punch = open(os.path.join(ROOT, "ep1-v7-final/punch_in_v7b_filter.txt")).read().splitlines()[0]
vf = ",".join(["scale=1080:1920:flags=lanczos", punch,
               "eq=saturation=1.7:contrast=1.18:brightness=0.05:gamma=1.12",
               "unsharp=5:5:0.6", f"ass={CAP}"])
# pass 1 loudnorm measure
r = subprocess.run(["ffmpeg", "-v", "info", "-i", PRE, "-af",
                    "loudnorm=I=-15:TP=-1.0:LRA=11:print_format=json",
                    "-f", "null", "-"], capture_output=True, text=True)
meas = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}")+1])
print("loudnorm measured", meas)
ln = (f"loudnorm=I=-15:TP=-1.0:LRA=11:measured_I={meas['input_i']}"
      f":measured_TP={meas['input_tp']}:measured_LRA={meas['input_lra']}"
      f":measured_thresh={meas['input_thresh']}:offset={meas['target_offset']}"
      f":linear=true,aresample=48000")
cmd = ["ffmpeg", "-y", "-v", "error", "-framerate", "24", "-i", FRAMES,
       "-i", PRE, "-vf", vf, "-af", ln, "-map", "0:v", "-map", "1:a",
       "-c:v", "libx264", "-preset", "medium", "-crf", "19",
       "-pix_fmt", "yuv420p", "-r", "24", "-t", "40",
       "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", OUT]
print(" ".join(cmd))
subprocess.run(cmd, check=True)
print("muxed", OUT, os.path.getsize(OUT)/1e6, "MB")
