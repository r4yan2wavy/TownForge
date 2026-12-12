#!/usr/bin/env python3
"""Delivery gate: ffprobe specs, loudness (ebur128), blackdetect, size.
Usage: delivery_gate.py <video>  Exit 1 on FAIL.
Spec: 1080x1920, 24fps, h264/yuv420p, aac, duration 38..42s, size <=25MB (upload-friendly;
v5=18.2MB), integrated loudness -16..-12 LUFS, true peak <=-0.5 dBTP, no black >0.5s."""
import json, os, re, subprocess, sys
vid=sys.argv[1]
probe=json.loads(subprocess.run(["ffprobe","-v","error","-show_streams","-show_format","-of","json",vid],
 capture_output=True,text=True).stdout)
v=next(s for s in probe["streams"] if s["codec_type"]=="video")
a=next((s for s in probe["streams"] if s["codec_type"]=="audio"),{})
dur=float(probe["format"]["duration"]); size=os.path.getsize(vid)
fps=eval(v["r_frame_rate"])
loud=subprocess.run(["ffmpeg","-v","info","-i",vid,"-af","ebur128=peak=true","-f","null","-"],
 capture_output=True,text=True).stderr
m=re.findall(r"I:\s+(-?\d+\.\d+) LUFS",loud); tp=re.findall(r"Peak:\s+(-?\d+\.\d+) dBFS",loud)
lufs=float(m[-1]) if m else None; peak=float(tp[-1]) if tp else None
black=subprocess.run(["ffmpeg","-v","info","-i",vid,"-vf","blackdetect=d=0.25:pix_th=0.10","-an","-f","null","-"],
 capture_output=True,text=True).stderr
blacks=[(float(x),float(y)) for x,y in re.findall(r"black_start:(\S+) black_end:(\S+)",black)]
res={"video":vid,"codec":v["codec_name"],"pix_fmt":v.get("pix_fmt"),"width":v["width"],"height":v["height"],
 "fps":fps,"audio":a.get("codec_name"),"duration_s":round(dur,2),"size_mb":round(size/1e6,2),
 "lufs_I":lufs,"true_peak_dbtp":peak,"black_segments":blacks}
fails=[]
if (v["width"],v["height"])!=(1080,1920): fails.append("resolution")
if abs(fps-24)>0.1: fails.append(f"fps {fps}")
if v["codec_name"]!="h264" or v.get("pix_fmt")!="yuv420p": fails.append("codec/pix_fmt")
if a.get("codec_name")!="aac": fails.append("audio codec")
if not 38<=dur<=42: fails.append(f"duration {dur}")
if size>25e6: fails.append(f"size {size/1e6:.1f}MB >25MB")
if lufs is None or not -16<=lufs<=-12: fails.append(f"loudness {lufs} LUFS")
if peak is None or peak>-0.5: fails.append(f"true peak {peak}")
if sum(y-x for x,y in blacks)>0.5: fails.append(f"black {blacks}")
res["result"]="FAIL" if fails else "PASS"; res["fails"]=fails
print(json.dumps(res,indent=1)); sys.exit(1 if fails else 0)
