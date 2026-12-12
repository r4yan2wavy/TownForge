# TownForge

**Autonomous pipeline for vertical (1080×1920) blocky-town horror story
Shorts** — script → local TTS narration → Blender Workbench 3D scenes
(half-res render, upscaled) → procedural music/SFX + CC0 foley →
word-timed ALL-CAPS captions with a yellow keyword → FFmpeg mux →
automated QC gates.

It runs headless on a Linux CPU machine: **no GPU, no Roblox Studio,
no manual GUI steps.** The intended operator is an AI agent (Muse):
a human gives the episode idea and approvals, the agent does the
research, build, render, QC, and delivery end to end.

Episode 1, **"The Red Streetlights"** (40s): Leo and Maya stay out too
late, the streetlights turn red early, and something outside knocks
exactly like Maya. *"If that's me outside, why is it wearing my shoe?"*

> 🌐 **Website / visual guide:** enable GitHub Pages from `/docs` and
> open `docs/index.html` — hero, how it works, setup steps, Ep1 v7
> specs, credits, and FAQ in one page.

---

## Table of contents

1. [How it works](#how-it-works)
2. [Repository layout](#repository-layout)
3. [Prerequisites](#prerequisites)
4. [Setup, step by step](#setup-step-by-step)
5. [Making an episode](#making-an-episode)
6. [Autonomous operation with Muse](#autonomous-operation-with-muse)
7. [Episode 1 v7 — reference specs](#episode-1-v7--reference-specs)
8. [Troubleshooting](#troubleshooting)
9. [What's not included](#whats-not-included-by-design)
10. [Licenses & credits](#licenses--credits)

---

## How it works

```
 script.txt ──► local TTS (Kokoro / qwentts) ──► voice.wav + words.json
      │                                              │ word timings
      ▼                                              ▼
 shot list ──► Blender Workbench (headless,   captions.ass (72 chunks,
               540×960, outline hull,          ALL-CAPS, yellow keyword,
               fake-practical night glow)      pop animation)
      │                                              │
      ▼                                              ▼
 frames ──► lanczos upscale 1080×1920 ──► punch-ins ──► grade ──► captions LAST
 music/SFX/foley stems ──► ducking under voice ──► loudnorm −15 LUFS ──┘
      │
      ▼
 final.mp4 ──► QC gates (specs / loudness / black / freeze / captions) ──► ship
```

Key ideas that make CPU-only work:

- **Workbench, not Eevee/Cycles.** Workbench ignores shaders and
  lights, so night glow is *faked*: lamp halos, translucent light
  pools, wet streaks, lit windows, haze sheets. Eevee on CPU measured
  ~40 s/frame — over 10 hours per 40 s video. Workbench half-res
  renders an episode in tens of minutes.
- **Half-res + upscale.** Frames render at 540×960 and lanczos-upscale
  to 1080×1920. Softer than a GPU render; that's the accepted cost of
  full autonomy on CPU. (Real-CUGAN CPU upscaling benchmarked at
  ~17.7 s/frame ≈ 282 min/video — rejected as infeasible.)
- **Inverted-hull outlines** on characters (normal-offset shell +
  backface culling) so blocky characters pop day and night.
- **One fast narrator, ~264 wpm**, single voice, no pauses. Captions
  are rebuilt from the *actual* word timings of whichever voice is
  used — never reused across voices.
- **Resumable rendering.** Frames are numbered PNGs; a killed render
  resumes where it left off and validates the full sequence.
- **QC gates, not vibes.** Every deliverable must pass automated
  spec/loudness/black-frame/freeze/caption checks before shipping.

## Repository layout

| Path | What |
|---|---|
| `pipeline/` | Original procedural renderers (v1 2.5D, v2 software 3D) |
| `episodes/ep1/` | Ep1 script, caption builder, audio mix, final mux, shot ranges |
| `tools/` | Caption verifier/builder, punch-ins, QC gates, delivery gate, procedural SFX synth, voice blend A/B, CC0 prop converter + Blender helper, foley stem builder |
| `examples/` | Storyboard JSON examples for the procedural renderer |
| `docs/` | GitHub Pages site (`index.html`), build notes, license manifest, research notes, asset manifests with hashes |
| `ATTRIBUTION.md` | Every third-party component and its license |

> ⚠️ **Honest scope:** this repo is the original glue, tools, and docs.
> Upstream kits (character staging, TTS models, CC0 assets) are *not*
> vendored — you fetch them yourself in the setup below, under their
> own licenses. A fresh clone is therefore not turnkey until setup
> steps 3–5 are done. Some episode scripts reference the original
> build workspace layout (`~/workspace/in-this-town-prototype/…`);
> adapt those paths to your checkout.

## Prerequisites

| Requirement | Notes |
|---|---|
| Linux (x86-64) | Developed on a 4-core / 8 GB RAM CPU VM, **no GPU** |
| Python 3.11+ | Plus `Pillow`, `numpy`; `faster-whisper` for word alignment |
| FFmpeg | With `libx264`, `aac`, `ass`/`subtitles`, `loudnorm`, `ebur128` |
| Blender | Headless Workbench rendering; no GUI needed |
| CMake + C++ compiler | Only for building qwentts.cpp (voice B) from source |
| ~3 GB free disk | TTS models (~860 MB) + frames + renders |
| Git | To fetch upstream kits/assets |

No accounts, API keys, or paid services are required.

## Setup, step by step

### 1. Clone TownForge

```bash
git clone https://github.com/r4yan2wavy/TownForge.git
cd TownForge
```

### 2. Install system + Python dependencies

```bash
# Debian/Ubuntu example
sudo apt update
sudo apt install -y python3 python3-venv ffmpeg blender git cmake build-essential

python3 -m venv .venv
source .venv/bin/activate
pip install Pillow numpy faster-whisper
ffmpeg -version | head -1
blender --version | head -1
```

### 3. Fetch the character staging kit (kuorwel, MIT)

Blender R6 staging/acting and the original Kokoro narration path come
from [kuorwel/Roblox-shorts-kit](https://github.com/kuorwel/Roblox-shorts-kit)
(MIT). Clone it *next to* your episode workspace — do not vendor it
into this repo:

```bash
git clone https://github.com/kuorwel/Roblox-shorts-kit.git
# Follow its README for model downloads. Skip any bundled music
# download unless you have verified its license yourself.
```

Character/clothing assets from
[CocajolaOffical/town-story-engine](https://github.com/CocajolaOffical/town-story-engine)
are MIT *code*, but its bundled Roblox clothing is under Roblox terms:
video use only, **never redistribute it** (that's why it's not here).

### 4. Pick a narrator voice

**Voice A — Kokoro (Apache 2.0).** The original narrator
(`am_michael`, sped up to ~264 wpm). Download the Kokoro ONNX model +
voices file from the upstream Kokoro release and point the kit at
them. Fast and proven; captions in Ep1 v6 were timed to this voice.

**Voice B — qwentts / Qwen3-TTS (MIT code, Apache 2.0 weights).**
The Ep1 v7 blind-test voice (speaker "aiden"). Build from source —
never run blind binaries — and download the ~860 MB GGUF model:

```bash
git clone https://github.com/ServeurpersoCom/qwentts.cpp.git
cd qwentts.cpp
cmake -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j3 --target qwen-tts
# Download the Qwen3-TTS GGUF talker + tokenizer models from
# Hugging Face (Serveurperso/Qwen3-TTS-GGUF) into models/.
```

Reference numbers from Ep1 v7: 14 script lines synthesized per-line on
CPU (~8 min total), pauses tightened, `atempo ×1.34` to exactly
40.000 s / 264 wpm, word-aligned with faster-whisper. Full detail in
[`docs/voice-b-notes.md`](docs/voice-b-notes.md). Whichever voice you
use, **rebuild captions, shot cuts, and SFX cues from that voice's
word timings** — timings shift by up to ~0.7 s between voices.

### 5. Fetch CC0 assets (optional but recommended)

Both are CC0 1.0 — no attribution legally required, credited anyway:

```bash
git clone https://github.com/kayquer/kit-cidade-lowpoly.git
# 207 low-poly city GLBs: houses, shops, bus stop, cars, park props.
# Convert baseColor -> vertex colors for Workbench:
python3 tools/convert_glb_vertex_colors.py --help

git clone https://github.com/constructive-io/media-engine-library-foley.git
# Night ambience, knocks, heartbeat, footsteps, thunder, risers.
python3 tools/build_foley_stems.py --help
```

Exact Ep1 v7 asset lists + hashes: `docs/props-manifest.json`,
`docs/foley-manifest.json`.

### 6. Smoke-test the tools

```bash
python3 -m compileall pipeline episodes tools
python3 tools/qc_gates.py --help
python3 tools/verify_captions.py --help
```

## Making an episode

1. **Script.** ~175 words for 40 s at 264 wpm. Structure that works:
   town rule + personal deadline in the first 3 s → proof/funny
   mundane detail → plan/cheat → escalation → test → near-catch →
   final-line twist cliffhanger that loops to the hook. (Script
   structure/pace adapted from viewgum's CC BY 4.0 skill — credited.)
   Ep1's script: [`episodes/ep1/script.txt`](episodes/ep1/script.txt).
2. **Narration.** Synthesize per line, tighten pauses, time-stretch
   to target duration, align words with faster-whisper →
   `voice.wav` + `words.json` (176 words for Ep1).
3. **Captions.** Build ALL-CAPS chunks (1–4 words, one yellow keyword,
   center-frame, pop animation) from `words.json`:
   `episodes/ep1/make_captions.py`, then verify:
   `tools/verify_captions.py` (coverage, overlap, drift ≤ ~5 ms).
4. **Scenes.** Stage blocky characters in Blender, Workbench engine,
   540×960, outline hulls on, fake-practical night kit (halos, pools,
   lit windows, haze), CC0 props dressing backgrounds. Render frames
   headless and resumably; inspect test frames before the full batch.
5. **Audio.** Six-cue music layout + procedural SFX
   (`tools/synth_v6.py`) + CC0 foley, all ducked under the voice;
   heartbeat/risers/stingers cued to word anchors (e.g. crickets cut
   exactly when the lights turn red). Mix: `episodes/ep1/build_audio.py`.
6. **Mux.** Upscale → punch-in zooms on beats → grade → **captions
   last** → two-pass loudnorm (−15 LUFS, TP −1):
   `episodes/ep1/mux_final.py`. Target ≤ 20 MB, 1080×1920, 24 fps.
7. **QC gate.** Nothing ships without passing:

   ```bash
   python3 tools/qc_gates.py final.mp4 \
     --captions captions.ass --words words.json \
     --expect-duration 40 --max-size-mb 20
   ```

   Gates: delivery specs, loudness (−16…−12 LUFS, TP ≤ −0.5 dBTP),
   black frames, frozen frames, saturation, caption coverage/drift.
8. **Compare.** `episodes/ep1/make_compare.py` builds before/after
   frame sheets so every version change is visible, not claimed.

## Autonomous operation with Muse

TownForge was built to be operated by an AI agent — specifically
**Muse**, which researches, builds, renders, QCs, and delivers while
the human only gives direction and approvals. The working loop:

1. **Human:** gives the episode idea / version goal ("Ep1 v7",
   "blind-test voice B") and any constraints.
2. **Muse:** deep-checks any external repos first (license, safety,
   CPU feasibility — static inspection, nothing run blind), proposes
   a cherry-pick plan, and waits for a go-ahead on scope.
3. **Muse:** builds in parallel workstreams (visuals / audio /
   captions-QA), renders resumably on CPU, inspects frames itself,
   and runs the QC gates.
4. **Human approval gates:** building/running external code,
   downloading large models, and anything that leaves the machine
   require explicit human approval naming the step. (Voice B, CC0
   foley, and CC0 props in v7 were each approved this way.)
5. **Muse:** delivers the video + before/after comparison + honest
   limits, and stops at the agreed scope (e.g. no Episode 2 until
   Episode 1 is liked).

Rules that keep autonomy safe: no GPU/laptop hand-offs (the human
never has to render anything), no credentials/cookies, no unlicensed
assets, no curl|bash installers, licenses manifested per episode.

## Episode 1 v7 — reference specs

| Spec | Value |
|---|---|
| Duration / size | 40.000 s, 18.66 MB (≤ 20 MB target) |
| Video | 1080×1920, 24 fps, H.264 yuv420p, faststart |
| Audio | AAC 48 kHz, −15.0 LUFS, TP −0.9 dBTP |
| Narration | Voice B (qwentts "aiden"), 176 words, 264 wpm |
| Captions | 72 chunks, verifier PASS, max drift 5 ms |
| Frames | 965 verified (540×960 Workbench → lanczos upscale) |
| QC | PASS — no black/frozen frames (mono audio warning only) |

Full build notes: [`docs/ep1-v7-notes.md`](docs/ep1-v7-notes.md).

## Troubleshooting

| Symptom | Fix |
|---|---|
| Characters look flat / no glow | Expected in Workbench — shaders/lights are ignored. Use the fake-practical kit (halos, pools, haze), not Eevee lights. |
| Render takes forever | You're probably in Eevee/Cycles on CPU (~40 s/frame). Switch to Workbench, half-res. |
| Outline hull fills the character | Enable Workbench backface culling; hull thickness ~0.03 world units. |
| Captions drift after voice swap | Rebuild captions/cuts/cues from the new `words.json`; never reuse the old voice's timings. |
| qwentts build fails on BLAS | Build CPU-only without BLAS: plain `cmake -DCMAKE_BUILD_TYPE=Release`, target `qwen-tts`. |
| Voice sounds stretched | `atempo` beyond ~×1.35 artifacts. Tighten pauses first, then stretch less. |
| Props render grey in Workbench | GLB color is PBR material-only; bake baseColor → vertex colors (`tools/convert_glb_vertex_colors.py`). |
| Final file > 20 MB | Re-encode delivery at crf 23 (master crf 19); check loudnorm pass didn't balloon bitrate. |
| QC loudness FAIL | Two-pass loudnorm to −15 LUFS / TP −1; duck music/foley under voice instead of raising voice. |
| Render died mid-batch | Just re-run — numbered frames resume; validate the full sequence before mux. |

## What's not included (by design)

- Rendered videos (attach as GitHub Release downloads instead)
- TTS model weights (~860 MB qwentts / Kokoro — download separately)
- Roblox clothing/character assets (Roblox terms — video use only,
  not redistributable)
- Cloned upstream repositories (fetch them yourself, see Attribution)
- Any credentials or API keys

## Licenses & credits

Original code in this repo: **MIT** (see [LICENSE](LICENSE)).
Third-party components keep their own licenses — full table in
[ATTRIBUTION.md](ATTRIBUTION.md) and per-episode detail in
[`docs/LICENSE-MANIFEST-ep1-v7.md`](docs/LICENSE-MANIFEST-ep1-v7.md).
Highlights: kuorwel kit MIT · town-story-engine MIT code (Roblox
clothing excluded) · viewgum script skill CC BY 4.0 (credit: ViewGum)
· kit-cidade props CC0 · constructive-io foley CC0 · qwentts.cpp MIT /
Qwen3-TTS weights Apache 2.0 · Kokoro Apache 2.0.

This is an unofficial fan-made pipeline, **not affiliated with or
endorsed by Roblox Corporation**. Roblox is a trademark of Roblox
Corporation.
