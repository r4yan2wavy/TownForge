#!/usr/bin/env python3
"""short_qa: luma/saturation/black/frozen-frame gate via ffmpeg signalstats+blackdetect+freezedetect.
Usage: short_qa.py <video> [--json out.json]  Exit 1 on FAIL.
Thresholds (1080x1920 short): mean YAVG 40..210, mean SATAVG >=25 (saturated grade),
black segments (pix_th=0.10,d>=0.25s) none >0.5s total, frozen (d>=1.0s) none."""
import json, re, subprocess, sys
vid=sys.argv[1]
def run(args): return subprocess.run(args,capture_output=True,text=True).stderr
meta=subprocess.run(["ffprobe","-v","error","-f","lavfi",
 f"movie={vid},signalstats","-show_entries","frame_tags=lavfi.signalstats.YAVG,lavfi.signalstats.SATAVG",
 "-of","csv=p=0"],capture_output=True,text=True).stdout
ys=[]; ss=[]
for ln in meta.splitlines():
 parts=ln.split(",")
 try: ys.append(float(parts[0])); ss.append(float(parts[1]))
 except Exception: pass
black=run(["ffmpeg","-v","info","-i",vid,"-vf","blackdetect=d=0.25:pix_th=0.10","-an","-f","null","-"])
blacks=[(float(a),float(b)) for a,b in re.findall(r"black_start:(\S+) black_end:(\S+)",black)]
freeze=run(["ffmpeg","-v","info","-i",vid,"-vf","freezedetect=n=0.003:d=1.0","-an","-f","null","-"])
freezes=re.findall(r"freeze_start: (\S+)",freeze)
import statistics as st
res={"video":vid,"frames_sampled":len(ys),
 "yavg_mean":round(st.mean(ys),1) if ys else None,"yavg_min":round(min(ys),1) if ys else None,"yavg_max":round(max(ys),1) if ys else None,
 "satavg_mean":round(st.mean(ss),1) if ss else None,
 "black_segments":blacks,"black_total_s":round(sum(b-a for a,b in blacks),2),
 "freeze_starts":freezes}
fails=[]
if not ys: fails.append("no signalstats frames")
else:
 if not 40<=res["yavg_mean"]<=210: fails.append(f"YAVG mean {res['yavg_mean']}")
 if res["satavg_mean"]<25: fails.append(f"SATAVG mean {res['satavg_mean']} (washed out?)")
if res["black_total_s"]>0.5: fails.append(f"black {res['black_total_s']}s {blacks}")
if freezes: fails.append(f"frozen frames at {freezes}")
res["result"]="FAIL" if fails else "PASS"; res["fails"]=fails
print(json.dumps(res,indent=1))
sys.exit(1 if fails else 0)
