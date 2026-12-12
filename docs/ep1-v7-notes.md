# Ep1 v7 UPDATED — final integration (2026-12-12)

Deliverable: `../output/in-this-town-ep1-v7.mp4` — 18.66 MB, 1080x1920,
24 fps, 40.000 s, h264/yuv420p + AAC 48 kHz mono, faststart.
md5 `5d26578c2f28698b76978513c1376156`. Master (crf19, 36.1 MB):
`in-this-town-ep1-v7-master-crf19.mp4`; delivery = crf23 re-encode.
Old v7: `../output/in-this-town-ep1-v7-pre-voiceb-backup.mp4`
(md5 de33bb61…, verified identical to pre-update v7 before overwrite).
Compare: `../output/v7old-vs-v7new-compare.png` (word-anchored beats).
QC: `qc_v7new.json` — PASS (see below). Licenses: `LICENSE-MANIFEST.md`.

## What changed vs old v7
1. **Voice B** (qwentts/Qwen3-TTS "aiden", 176 words/264 wpm) replaces
   Kokoro voice A. All timing re-derived from `ep1-v7-voiceb/words_b.json`
   (copied to `red_v7/audio/words.json`; voice A words/shots/captions
   backed up in this folder). Shot cuts shift up to 0.69 s.
2. **CC0 props** (kit-cidade-lowpoly, 35 models) dress shots 1–8
   backgrounds via `dress_street/store/park()` in `red_v7/shots.py`
   (`V7_PROPS=0` disables). Hero lamps/bench/store/school stay procedural
   (red-swap + sitting poses depend on them). Portrait framing is tight,
   so props sit at frame edges/sidewalks: kit houses, bus stop, parked
   cars, hydrant/trash/planters/fences (street); neighbour shops, bike
   rack+bike, planters, kiosk, taxi (store); ipê/araucaria, extra bench,
   fountain, kiosk, bus stop, fences, library/school far (park).
   Test frame per shot rendered + visually checked before batch
   (`test_shots1-8_sheet.png`, `test_early_sheet.png`); fixed stale
   material-cache bug in prop import across shot resets.
3. **CC0 foley** (constructive-io, 9 sounds) re-cued to voice B:
   crickets cut at red 15.94, knock 25.84/26.26/26.68 (door-shake sync),
   heartbeat red→cliffhanger, footsteps hook/faceless/sprint, thunder
   under "Outside," 28.40, door lock/handle, riser ends on red.
   Stem RMS −14.5 dB under voice, ducked (knock/heartbeat half-depth).
4. **No doubling**: `sfx_v6`/`amb_v6` and synth heartbeat dropped —
   foley owns knock/heartbeat/footsteps/door/night/wind/room.
   Music = own pad (time-warped to voice-B anchors) + drone/stingers/
   risers, ducked 0.38; texture = hum/static/drips; sfx-lite =
   alarm/impact/bell/whoosh/scrape/whisper. Gains 1.0/0.50/0.80/0.90/1.0
   (voice/music/texture/sfx/foley), two-pass loudnorm −15 LUFS TP −1.
5. **Captions** rebuilt exact from words_b: same 72 chunks/yellow/pop,
   verifier PASS, max start drift 5 ms, coverage 176/176.
   Punch-ins re-anchored: red 15.76–17.35, knock 25.16–26.92,
   cliffhanger 38.18–40.00. Grade/order unchanged (captions last).

## Frames
- Shots 1–8 re-rendered at voice-B ranges (556 frames, half-res
  Workbench, outline hull kept): 1:1–74 2:75–155 3:156–219 4:220–304
  5:305–361 6:362–417 7:418–487 8:488–556.
- Shots 9–14 interior reused, time-remapped old→new ranges (animation
  is t0-relative; 409 frames, no re-render): 9:557–604 … 14:895–965.
  Total 965 frames, all verified 540x960 readable. Old frames preserved
  in `red_v7/frames_pre_voiceb/` (966).
- Render survived a runtime restart mid-batch (767 frames on disk,
  resumable renderer finished the remaining 198; no corrupt frames).

## QC gates (qc_gates.py, --max-size-mb 20)
PASS: 1080x1920/24fps/h264/yuv420p, 40.00 s, 18.66 MB, −15.0 LUFS,
TP −0.9 dBTP, black 0 s, no freeze ≥1 s, YAVG 99.8, SATAVG 26.7,
captions PASS. Only warning: mono audio (as before).
Frames visually verified: test sheet, new shots 1–8 sheet, compare sheet.

## Caveats
- Voice B not yet human-judged; atempo ×1.34 artifacts possible;
  whisper heard "debts" as "deaths" (see voiceb NOTES).
- Props read at frame edges (portrait + big characters); store/park
  dressing is subtle at mid-shot, clearer early/late in shots.
- Interior knock/handle animation offsets shift ≤0.2 s vs foley cues
  (remapped frames); knock hits land on door-shake beats by design.
