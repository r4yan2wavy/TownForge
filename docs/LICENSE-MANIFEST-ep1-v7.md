# Ep1 v7 UPDATED — license manifest (2026-12-12)

Final: `output/in-this-town-ep1-v7.mp4` (voice B + CC0 props + CC0 foley).
Old v7 preserved: `output/in-this-town-ep1-v7-pre-voiceb-backup.mp4`.

## Voice B
- Qwen3-TTS model (Apache 2.0) via qwentts.cpp (MIT), speaker "aiden";
  details/hashes in `../ep1-v7-voiceb/NOTES.md`. Script words unchanged.

## Background props (shots 1–8)
- **kayquer/kit-cidade-lowpoly** @ `4545073dfe82620e6ebaf4173121d79f39f48e3f`:
  **CC0 1.0 Universal**, commercial use, attribution optional.
  35 models converted (vertex-color/scale baked) in `../ep1-v7-props/`
  (`manifest.json` SHA-256s, `LICENSE-CC0.txt`, `INTEGRATION.md`).
  Placed via own `props_blender.py` import helper; no upstream code run.

## Foley
- **constructive-io/media-engine-library-foley** @
  `34efd0022ff71510c8c8462722c5673a1f3d8aa3`: **CC0 1.0 Universal**.
  9 sounds (night, wind, room-tone, knock, heartbeat, thunder, footsteps,
  riser, door), hashes in `../ep1-v7-foley/manifest.json`.
  Re-cued to voice B + ducked in `build_audio.py`; no upstream code run.

## Music / texture / sfx-lite (own synth + cleared samples)
- Original procedural synth (numpy/scipy, seed 20261211 lineage from
  `../ep1-redo-audio/synth_v6.py`): drone, stinger, riser, impact, bell,
  alarm, fluorescent hum, VHS static, drip, scrape, whisper-noise,
  tape saturation. Music pad `music_ours.wav` is our own v5/v6 procedural
  chord pad, time-warped to voice-B anchors.
- `whoosh_0.wav`: BigSoundBank royalty-free (commercial use; do not resell
  raw sound) — see `../ep1-redo-audio/LICENSE-MANIFEST.md`.
- Six-cue music structure follows viewgum in-this-town story-skill layout
  (CC BY 4.0, structural only, no audio used).
- NOT used in this mix: `sfx_v6.wav` / `amb_v6.wav` (would double foley
  knock/heartbeat/footsteps), synth heartbeat, Kenney knock/step samples,
  Kokoro voice A, synth crickets/wind layer.

## Visuals
- Own Blender/Workbench scenes + inverted-hull outline (own implementation);
  shirt textures repaired in v7 assets. No Roblox Studio, no GPU,
  no unlicensed assets. Fonts: DejaVu Sans (captions, open license).
