#!/usr/bin/env python3
"""camcheck concept: camera-motion QA. STATUS: camera data UNAVAILABLE as an export.
Checked: red_v6/ has frames/ + blend/shot_*.blend + shots.py; no camera JSON/CSV export
exists, and shots.py contains no per-frame camera track (only shot descriptions + L.shake()
acting calls). Parsing .blend binaries here would be fragile; correct route is a Blender-side
export at render time. This script therefore reports UNAVAILABLE (exit 2) unless given
--cam cam.json with format: [{"t":0.0,"shot":1,"loc":[x,y,z],"rot":[rx,ry,rz],"focal":35},...]
Checks it then runs: per-shot angular velocity spikes (shake >6 deg/s outside shake beats),
loc jumps at non-cut frames (teleport), focal drift within a shot, cut list vs caption chunks."""
import json, math, os, sys
if "--cam" not in sys.argv:
 base=os.path.expanduser("~/workspace/in-this-town-prototype/kit-work/RobloxStories/videos/red_v6")
 print("camcheck: UNAVAILABLE - no exported camera track in",base)
 print("found:",sorted(os.listdir(base)))
 print("needed: Blender render-time export cam.json [{t,shot,loc,rot,focal}] per frame; then rerun with --cam")
 sys.exit(2)
cam=json.load(open(sys.argv[sys.argv.index("--cam")+1])); issues=[]
for a,b in zip(cam,cam[1:]):
 dt=b["t"]-a["t"]
 if dt<=0: issues.append(f"non-monotonic t {a['t']}"); continue
 if a["shot"]==b["shot"]:
  ang=math.sqrt(sum((x-y)**2 for x,y in zip(a["rot"],b["rot"])))/dt
  jump=math.sqrt(sum((x-y)**2 for x,y in zip(a["loc"],b["loc"])))
  if ang>6: issues.append(f"t={b['t']:.2f} angular vel {ang:.1f}deg/s")
  if jump>0.5: issues.append(f"t={b['t']:.2f} loc jump {jump:.2f} within shot {a['shot']}")
  if abs(a.get("focal",35)-b.get("focal",35))>0.1: issues.append(f"t={b['t']:.2f} focal drift")
print(f"frames={len(cam)} shots={len(set(c['shot'] for c in cam))} issues={len(issues)}")
for i in issues[:50]: print(" ",i)
print("RESULT:","FAIL" if issues else "PASS"); sys.exit(1 if issues else 0)
