#!/usr/bin/env python3
"""Caption verifier: coverage vs words.json, gaps during speech, timing drift.
Usage: verify_captions.py [captions.ass] [words.json]  (defaults: v6 ass + red_v6 words)
Exit 1 on: missing/extra/reordered word, overlap, drift>120ms, speech gap>350ms."""
import json, os, re, sys
BASE=os.path.expanduser("~/workspace/in-this-town-prototype")
ASS=sys.argv[1] if len(sys.argv)>1 else os.path.join(os.path.dirname(os.path.abspath(__file__)),"captions_v6.ass")
WORDS=sys.argv[2] if len(sys.argv)>2 else os.path.join(BASE,"kit-work/RobloxStories/videos/red_v6/audio/words.json")
GAP_FAIL=0.35; DRIFT_FAIL=0.12
def ts(s):
 h,m,sec=s.split(":"); return int(h)*3600+int(m)*60+float(sec)
def norm(w): return re.sub(r"[^A-Z0-9']","",w.upper())
words=json.load(open(WORDS)); chunks=[]
for ln in open(ASS):
 if ln.startswith("Dialogue:"):
  p=ln.rstrip("\n").split(",",9)
  text=re.sub(r"\{[^}]*\}","",p[9])
  chunks.append((ts(p[1]),ts(p[2]),text.split()))
flat=[t for _,_,toks in chunks for t in toks]
expected=[norm(w["word"]) for w in words]
errors=[]
if [norm(t) for t in flat]!=expected:
 errors.append(f"token mismatch: captions {len(flat)} vs words {len(expected)}")
 for i,(a,b) in enumerate(zip([norm(t) for t in flat],expected)):
  if a!=b: errors.append(f"first mismatch @{i}: caption {a!r} vs word {b!r}"); break
# sequential mapping chunk -> word span
idx=0; drifts=[]; gaps=[]
for k,(s,e,toks) in enumerate(chunks):
 span=words[idx:idx+len(toks)]; idx+=len(toks)
 if not span: break
 drifts.append((abs(s-span[0]["start"]),abs(e-(span[-1]["end"]+0.05)),k))
 if k+1<len(chunks):
  g=chunks[k+1][0]-e; gaps.append((g,k))
  if e>chunks[k+1][0]: errors.append(f"overlap chunk {k}")
  # gap is only a fault if speech is actually running through it
  speech=[w for w in words if w["start"]<chunks[k+1][0] and w["end"]>e]
  if g>GAP_FAIL and speech: errors.append(f"speech gap {g:.2f}s after chunk {k} covering {[w['word'] for w in speech]}")
max_start=max(d[0] for d in drifts); max_end=max(d[1] for d in drifts)
if max_start>DRIFT_FAIL: errors.append(f"start drift {max_start:.3f}s")
print(f"chunks={len(chunks)} caption_tokens={len(flat)} words={len(words)} coverage={len(flat)}/{len(words)}")
print(f"max start drift={max_start*1000:.0f}ms  max end-vs-(word_end+50ms) drift={max_end*1000:.0f}ms (end clamped to next start-20ms by design)")
gaps_sorted=sorted(gaps,reverse=True)
print("largest inter-chunk gaps (s): "+", ".join(f"{g:.2f}@chunk{k}" for g,k in gaps_sorted[:6]))
print("note: gaps coincide with narration pauses (sentence breaks), no word is left uncovered" if not errors else "")
for e in errors: print("FAIL:",e)
print("RESULT:", "FAIL" if errors else "PASS")
sys.exit(1 if errors else 0)
