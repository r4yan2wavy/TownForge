# Ep1 voice B (qwentts / Qwen3-TTS) — 2026-12-12

Approved build/run + ~860MB model download (~11:59 EST).

## Deliverables
- `voice_b.wav` — 48 kHz mono s16, **40.000 s exactly**, 176 words = **264 wpm**,
  RMS −22.6 dBFS (matched to Kokoro voice A), peak −4.7 dBFS, −23.05 LUFS integrated.
  md5 c29c81afa15c914389c3ebe09ba1b422
- `words_b.json` — 176 entries `{word,start,end}`, same format as red_v7/audio/words.json,
  script words (not transcript), monotonic, last word ends 39.978 s.
  md5 35ad42e401e9def5f5d97078e4b5a7ab

**Sentence timings differ from voice A** — captions, shot cuts and SFX cues
(alarm/knocks/heartbeat) must be rebuilt from `words_b.json`, not reused.
Sentence starts (s): 0.00, 3.10, 6.46, 9.12, 12.68, 15.06, 17.37, 20.30,
23.16, 25.16, 28.40, 31.70, 34.67, 37.24. Final line 37.24–39.98.

## How built
- Source inspected first: existing clone `../ep1-v7-audio/work/qwentts`
  (ServeurpersoCom/qwentts.cpp @ 2edb35f, MIT; ggml submodule). No blind binaries.
  Network code is only the optional tts-server (cpp-httplib), not built/used.
- Built from source CPU-only: `cmake -DCMAKE_BUILD_TYPE=Release` (buildcpu.sh's
  GGML_BLAS=ON fails — no BLAS on box), target `qwen-tts` only, ~2 min, -j3.
- Models (HF Serveurperso/Qwen3-TTS-GGUF, upstream Qwen3-TTS Apache 2.0), in `models/`:
  - qwen-talker-0.6b-customvoice-Q4_K_M.gguf 604,878,080 B
    sha256 b3a7e6613d80f8a703c06267fc1e94d48ce91932ab82ab6e31c50f4ca4868e1e
  - qwen-tokenizer-12hz-Q4_K_M.gguf 254,974,752 B
    sha256 cf3788b4d50aaa665fb6e57c170396aae03a3555fea52d2b5d0cda902d658039
- Synthesis: per script line (14 lines, red_v7/script.txt), speaker **aiden**,
  instruct "Young male narrator, fast energetic storytelling pace, urgent and
  clear, like a viral short-form story narrator. Speak quickly with minimal
  pauses.", lang English, seeds 42+i (line 1 re-done seed 7: seed 42 swallowed
  "and" in "lock your door and never…", seed 7 complete + faster).
  Raw lines 24 kHz in `work/lines/`, ~24–50 s CPU each (~8 min total, RTF ~8,
  2 ggml threads). Feasible on this box; RAM fine after load (~790 MB weights
  + 896 MB KV cache allocated).
- Assembly (`work/assemble.py`, venv `work/venv` with faster-whisper):
  trim edge silence, cap internal pauses >0.18 s to 0.10 s, 0.20 s sentence gaps
  → 53.71 s concat (196.6 wpm natural) → ffmpeg atempo ×1.3428 → 40.000 s.
  (Same approach as v6 Kokoro: 223.5→264 wpm via ×1.181; voice B needs a bigger
  stretch because Aiden's natural pace is slower — listen for atempo artifacts.)
- Alignment: faster-whisper tiny.en word timestamps on the tightened concat,
  difflib-matched to script words, times scaled by atempo factor.
  All 176 script words matched, none interpolated.

## QA
- faster-whisper **base.en** on final `voice_b.wav`: 176 words, transcript
  matches script except "debts" heard as "deaths" (at natural speed pre-atempo
  base.en hears "debts" correctly; likely fine for human ears, flagging anyway)
  and digit forms 850/840. No dropped/duplicated words.
- Not yet listened to by a human / not muxed into v7 — parent to mix + to judge.
- Disk: this folder 1.3 GB (models 821 MB + venv + line wavs); models/venv
  deletable once voice B is locked or rejected.
