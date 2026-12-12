#!/usr/bin/env python3
"""captions.ass -> captions_v6.ass: add 115%->100% pop over 60ms at each chunk start.
Original implementation. Preserves chunks, timings, pos(540,1215), yellow keyword.
ASS: {\\pos(540,1215)\\fscx115\\fscy115\\t(0,60,\\fscx100\\fscy100)}
Alignment 5 (center) + \\pos = scale pops around caption centre, no drift."""
import re, sys, os
SRC=os.path.expanduser("~/workspace/in-this-town-prototype/kit-work/RobloxStories/videos/red_v6/captions.ass")
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),"captions_v6.ass")
POP=r"{\pos(540,1215)\fscx115\fscy115\t(0,60,\fscx100\fscy100)}"
def parse_ts(s):
 h,m,sec=s.split(":"); return int(h)*3600+int(m)*60+float(sec)
lines=open(SRC).read().splitlines(); out=[]; spans=[]; yellow=0; pops=0
for ln in lines:
 if ln.startswith("Dialogue:"):
  parts=ln.split(",",9); assert len(parts)==10, ln
  spans.append((parse_ts(parts[1]),parse_ts(parts[2])))
  assert r"{\pos(540,1215)}" in parts[9], parts[9]
  parts[9]=parts[9].replace(r"{\pos(540,1215)}",POP,1); pops+=1
  yellow+=parts[9].count(r"\c&H00D7FF&")
  ln=",".join(parts)
 out.append(ln)
assert pops==72, pops
assert yellow==72, f"yellow keywords {yellow} != 72"
for k in range(len(spans)-1):
 assert spans[k][1] <= spans[k+1][0], f"overlap chunk {k}: {spans[k]} vs {spans[k+1]}"
 assert spans[k][0] < spans[k][1]
open(OUT,"w").write("\n".join(out)+"\n")
print(f"OK {OUT}: {pops} chunks, {yellow} yellow keywords, non-overlap assert passed, pop 115->100/60ms")
