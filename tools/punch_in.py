#!/usr/bin/env python3
"""Pause-snap punch-ins for Ep1 v6. Original implementation.
Moments anchored to words.json (red_v6): trigger word -> peak word -> release.
Envelope: smoothstep s(u)=u^2(3-2u), u clamped 0..1; z=1+0.12*(s_in - s_out), max 1.12x.
Filter: scale eval=frame to 1080z x 1920z (even dims), centre-crop 1080x1920.
ORDER IN FINAL MUX: punch-in FIRST, grade, then ass captions LAST so captions
are never cropped/scaled by the zoom. (v5 has captions already burned in, so
applying this to v5 stills visibly crops its burned captions - expected, proof
of order; new captions burned after zoom stay at pos 540,1215.)"""
import json, os
# (label, t_in_start, t_peak, t_hold_end, t_out_end, anchor note)
MOMENTS=[
 ("red-lights",15.84,16.21,17.41,17.85,"in on 'turned'(15.84) peak 'red'(16.08-16.21) hold thru 'minutes'(17.41)"),
 ("knock",     25.77,26.11,26.93,27.47,"in on 'Then'(25.77, after 0.29s pause) peak 'knocked'(26.11) hold thru 'times,'(26.76-26.93)"),
 ("cliffhanger",38.20,38.59,39.64,40.00,"in on 'if'(38.20) peak 'outside,'(38.59) hold thru 'my'(39.64) release to 1.0 at 40.00 for loop"),
]
def s_expr(a,b):
 u=f"clip((t-{a})/{b-a:.2f},0,1)"; return f"({u}*{u}*(3-2*{u}))"
def zoom_expr():
 terms="+".join(f"({s_expr(a,p)}-{s_expr(h,o)})" for _,a,p,h,o,_ in MOMENTS)
 return f"(1+0.12*({terms}))"
def filter_str():
 z=zoom_expr()
 return (f"scale=w='trunc(1080*{z}/2)*2':h='trunc(1920*{z}/2)*2':eval=frame:flags=lanczos,"
         f"crop=1080:1920")
if __name__=="__main__":
 print(filter_str())
 for m in MOMENTS: print(m)
