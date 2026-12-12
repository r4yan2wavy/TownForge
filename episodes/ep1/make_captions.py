#!/usr/bin/env python3
"""Rebuild captions exact from words_b.json: same 72 chunks/yellow/pop as
captions_v6.ass, retimed start=first word start, end=min(last end+50ms,
next start-20ms). Also punch-in filter re-derived to voice B anchors."""
import json, os, re
ROOT=os.path.expanduser("~/workspace/in-this-town-prototype")
words=json.load(open(os.path.join(ROOT,"ep1-v7-voiceb/words_b.json")))
src=open(os.path.join(ROOT,"ep1-redo-qa/captions_v6.ass")).read().splitlines()
def ts(x):
    return f"{int(x//3600)}:{int(x%3600//60):02d}:{x%60:05.2f}"
chunks=[]; head=[]
for ln in src:
    if ln.startswith("Dialogue:"):
        p=ln.split(",",9); toks=re.sub(r"\{[^}]*\}","",p[9]).split()
        chunks.append((len(toks),p[9]))
    else: head.append(ln)
assert sum(c for c,_ in chunks)==len(words)==176, (sum(c for c,_ in chunks),len(words))
lines=[]; idx=0
for k,(cnt,text) in enumerate(chunks):
    span=words[idx:idx+cnt]; idx+=cnt
    start=span[0]["start"]; end=span[-1]["end"]+0.05
    if k+1<len(chunks): end=min(end,words[idx]["start"]-0.02)
    if end<=start: end=start+0.08
    lines.append(f"Dialogue: 0,{ts(start)},{ts(end)},Cap,,0,0,0,,{text}")
out=os.path.join(ROOT,"ep1-v7-final/captions_v7b.ass")
open(out,"w").write("\n".join(head+lines)+"\n")
# also canonical red_v7 captions
open(os.path.join(ROOT,"kit-work/RobloxStories/videos/red_v7/captions.ass"),"w").write("\n".join(head+lines)+"\n")
print(out,len(lines),"chunks")
# punch-ins: (label,in,peak,hold_end,out) voice-B word anchors
w=lambda i:words[i]["start"]; we=lambda i:words[i]["end"]
MOMENTS=[("red-lights",w(70),we(71),we(76),w(78)-0.02),
         ("knock",w(115),we(117),we(119),we(119)+0.54),
         ("cliffhanger",w(166),w(169),w(174),40.0)]
def s_expr(a,b):
    u=f"clip((t-{a:.3f})/{b-a:.3f},0,1)"; return f"({u}*{u}*(3-2*{u}))"
z="(1+0.12*("+"+".join(f"({s_expr(a,p)}-{s_expr(h,o)})" for _,a,p,h,o in MOMENTS)+"))"
filt=(f"scale=w='trunc(1080*{z}/2)*2':h='trunc(1920*{z}/2)*2':eval=frame:flags=lanczos,crop=1080:1920")
open(os.path.join(ROOT,"ep1-v7-final/punch_in_v7b_filter.txt"),"w").write(filt+"\n"+repr(MOMENTS)+"\n")
print("punch",MOMENTS)
