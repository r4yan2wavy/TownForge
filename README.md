# TownForge

### The town builds itself. Just don't answer the knock.

**TownForge is an autonomous pipeline for vertical (1080×1920)
blocky-town horror story Shorts** — the "In This Town" formula: a town
rule in the first three seconds, a funny mundane detail, a test, a
near-catch, and a final-line twist that loops back to the hook.

Give it a rule and it forges the whole episode:

> **script → local TTS narration → true 3D blocky scenes → word-timed
> ALL-CAPS captions → procedural score + CC0 foley → FFmpeg mux →
> automated QC gates → finished Short**

**Built by Muse**, an AI agent that operates this instance end to end — and other AI coding agents (Claude Code, Codex, Gemini CLI, OpenCode, Aider, Cursor/Windsurf, Devin-like agents) can operate it too; see [AI agents that can operate TownForge](#ai-agents-that-can-operate-townforge). A human gives
the episode idea and the approvals; Muse researches and deep-checks
external repositories, builds, renders, inspects frames itself, runs
QC, and delivers with before/after comparisons and honest limits. The
default path runs headless on a Linux CPU machine — **no GPU, no
Roblox Studio, no manual GUI steps, no human render hand-off.** If you
have a suitable graphics card, an optional full-resolution Eevee path
is documented below.

**Episode 1, "The Red Streetlights" (40s, v7):** Leo and Maya stay out
too late, the streetlights turn red twenty minutes early, and
something outside knocks exactly like Maya. *"Leo, if that's me
outside, why is it wearing my shoe?"* — see the
[Episode 1 showcase](#episode-1-showcase--the-red-streetlights-v7).

**Yes, we stole from other projects — legally.** TownForge was
assembled by deep-checking dozens of public repositories (license,
safety, CPU feasibility) and cherry-picking only what survived:
kuorwel's character kit, town-story-engine dressing, laSenu's craft
rules, viewgum's script/music system, CC0 props and foley, and two
local narrator engines. Nothing is vendored here; every piece is
credited with its license in
[Cherry-picked components](#cherry-picked-components--what-we-stole-and-credited)
and [ATTRIBUTION.md](ATTRIBUTION.md). In the same spirit, the custom
**TownForge License v1.0** expressly lets you steal from us: use,
edit, copy files and snippets, distribute, and sell — commercial
included — just keep the license and attribution notice.

> 🌐 **Website:** [r4yan2wavy.github.io/TownForge](https://r4yan2wavy.github.io/TownForge/)
> — project intro, Episode 1, cherry-picked components, setup, GPU
> guide, license, and FAQ in one page (source: `docs/index.html`).

---

## Table of contents

1. [Cherry-picked components](#cherry-picked-components--what-we-stole-and-credited)
2. [How it works](#how-it-works)
3. [Repository layout](#repository-layout)
4. [Prerequisites](#prerequisites)
5. [Setup, step by step](#setup-step-by-step)
6. [Making an episode](#making-an-episode)
7. [Render on your own GPU](#render-on-your-own-gpu)
8. [Autonomous operation with Muse](#autonomous-operation-with-muse)
9. [AI agents that can operate TownForge](#ai-agents-that-can-operate-townforge)
10. [Episode 1 showcase — "The Red Streetlights" (v7)](#episode-1-showcase--the-red-streetlights-v7)
11. [Troubleshooting](#troubleshooting)
12. [What's not included](#whats-not-included-by-design)
13. [Licenses & credits](#licenses--credits)

---

## Cherry-picked components — what we stole, and credited

TownForge is a cherry-pick build. Dozens of public repositories were
deep-checked first (license, safety, CPU feasibility — static
inspection, nothing run blind); only the pieces below survived.
**None of it is vendored in this repository** — fetch each component
from upstream under its own license. "Kind" is honest about what was
actually incorporated: **code** we run, **assets** that appear in
episodes, or **knowledge** (rules/structure we reimplemented).

| Component | What we took | Kind | License |
|---|---|---|---|
| [kuorwel/Roblox-shorts-kit](https://github.com/kuorwel/Roblox-shorts-kit) | Blender R6 staging, acting/walk/run, Kokoro narration wiring (Voice A) — the character backbone | Code | MIT |
| [CocajolaOffical/town-story-engine](https://github.com/CocajolaOffical/town-story-engine) | Clothing/ground/ambience approach. Bundled Roblox clothing stays under Roblox terms — video use only, **not redistributed here** | Code + assets | MIT (code) |
| [laSenu/roblox-in-this-town](https://github.com/laSenu/roblox-in-this-town) | Craft rules: drawn face set & dosing, arm-grip rules, street continuation, hook QA. Studio pipeline not used | Knowledge | See upstream |
| [viewgum/in-this-town-story-skill](https://github.com/viewgum/in-this-town-story-skill) | Script structure, rule test, six-cue music layout, 264 wpm pace. Credit: ViewGum | Knowledge | CC BY 4.0 |
| [kayquer/kit-cidade-lowpoly](https://github.com/kayquer/kit-cidade-lowpoly) | City props dressing Ep1 (houses, bus stop, cars, shops, park), converted to vertex colors | Assets | CC0 1.0 |
| [constructive-io/media-engine-library-foley](https://github.com/constructive-io/media-engine-library-foley) | Night ambience, knocks, heartbeat, footsteps, thunder, re-cued to narration | Assets | CC0 1.0 |
| [ServeurpersoCom/qwentts.cpp](https://github.com/ServeurpersoCom/qwentts.cpp) + Qwen3-TTS weights | Voice B narrator engine (built from source) + model (downloaded separately) | Code | MIT / Apache 2.0 |
| Kokoro TTS | Voice A narrator | Code | Apache 2.0 |
| Kenney audio · ambientCG · BigSoundBank · DejaVu Sans | Earlier SFX, ground textures, whoosh, caption font | Assets | CC0 / CC0 / royalty-free / open |
| **TownForge originals** | Outline-hull characters, fake-practical night kit, caption pop/verifier, punch-ins, procedural score/SFX synth, QC gates, resumable render queue, compare sheets | Ours | TownForge License v1.0 |

Full detail: [ATTRIBUTION.md](ATTRIBUTION.md) ·
[`docs/LICENSE-MANIFEST-ep1-v7.md`](docs/LICENSE-MANIFEST-ep1-v7.md) ·
props/foley manifests with hashes in `docs/`.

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
| Linux, Windows, or macOS | Default path: multi-core CPU, **no GPU required**. Optional Eevee path: a supported discrete GPU (see VRAM tiers below) |
| Python 3.11+ | Plus `Pillow`, `numpy`; `faster-whisper` for word alignment |
| FFmpeg | With `libx264`, `aac`, `ass`/`subtitles`, `loudnorm`, `ebur128` |
| Blender | Headless Workbench for the CPU path; a desktop graphics session is recommended for Eevee |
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
   `episodes/ep1/mux_final.py`. Target 1080×1920, 24 fps.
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


## Render on your own GPU

TownForge's default CPU/Workbench path is the autonomous baseline.
If you are running it yourself and have a supported graphics card,
you can render the same staged scenes with **Blender Eevee at native
1080×1920**. This unlocks real materials, lights, shadows, emissive
surfaces, volumetrics, and compositor glow. It is optional: narration,
captions, audio, muxing, and QC stay exactly the same.

> Eevee is not a one-click quality switch. Workbench scenes often use
> flat colors, vertex colors, and fake glow geometry. Those assets
> still need Eevee-ready materials and lights, or the GPU render can
> look darker and flatter than the CPU version.

### Workbench CPU vs. Eevee GPU

|  | Workbench CPU (default) | Eevee GPU (optional) |
|---|---|---|
| Resolution | 540×960, lanczos-upscaled | Native 1080×1920 |
| Materials/shaders | Ignored; flat/vertex color | Principled/toon/emissive shader nodes |
| Lighting | Fake halos, pools, windows, haze | Real world, sun, point, spot, and area lights |
| Shadows | Faked/contact-style tricks | Real shadow maps |
| Glow | Translucent geometry | Emissive surfaces + compositor glare |
| Setup | Headless and predictable | Driver + graphics-context dependent |
| Best for | Autonomous batches and modest hardware | Final-quality renders on your own machine |

### VRAM tiers

These are practical starting points for stylized, low-poly town
scenes—not guarantees. Texture size, transparent objects, shadow
lights, volumetrics, and other apps using the GPU matter as much as
the headline VRAM number.

| GPU memory | Suggested starting point |
|---|---|
| Integrated graphics or under 4 GB | Try 540×960 or 720×1280 first; 16–32 render samples; ray tracing off; few shadow-casting lights; 1K textures; simplify background props |
| 4–6 GB discrete GPU | Native 1080×1920 is a reasonable test for low-poly scenes; 32–64 samples; ray tracing off or low; sparse volumetrics; keep textures and transparent layers controlled |
| 8 GB discrete GPU | Comfortable full-res starting tier; 64 samples; moderate ray tracing/volumetrics; selective 2K textures |
| 12 GB or more | More headroom for samples, shadows, volumetrics, and larger sets; consider split frame ranges only after measuring VRAM use |

Eevee uses one GPU for a render; extra cards do not combine into one
faster Eevee frame. A faster card mainly helps if the scene fits in
memory and the CPU can prepare each frame quickly enough.

### Step 1: update and verify the GPU

1. Install a current Blender release and your GPU vendor's current
   stable driver.
2. On a laptop or hybrid-graphics desktop, set Blender to use the
   discrete/high-performance GPU in the operating system or vendor
   control panel.
3. Open Blender and confirm in **Edit → Preferences → System** and/or
   the viewport/render log that Blender sees the intended GPU—not an
   integrated GPU or a software renderer such as llvmpipe.
4. Eevee renders through Blender's graphics API. Selecting a Cycles
   compute device does **not** configure Eevee, so do not debug Eevee
   by changing Cycles CUDA/HIP/Metal/oneAPI settings.

Render one representative still before converting a whole episode.
Eevee needs a working graphics context: a normal desktop session is
the safest option. Headless Linux may work with EGL depending on the
Blender build and driver; a display-less SSH session commonly fails
even when the same scene renders locally.

### Step 2: duplicate the scene and switch engines

Keep the known-good Workbench file untouched. Save a GPU copy, then:

1. **Render Properties → Render Engine → Eevee**.
2. **Output Properties:** 1080×1920, 100%, 24 fps.
3. **Output:** PNG, RGB (or RGBA only if you truly composite alpha),
   numbered frames such as `frames_gpu/frame_####`.
4. Turn **Film → Transparent** off for normal full-frame episodes.
5. Start with the settings below. Labels vary slightly by Blender
   version.

| Setting | Draft/test | Final starting point | Notes |
|---|---:|---:|---|
| Render samples | 16–32 | 64 | Raise only if edges/reflections still shimmer |
| Ray tracing | Off | Off or low | Test cost/benefit on night exteriors first |
| Shadows | On | On | Limit how many lights cast shadows |
| Volumetrics | Off or very sparse | Scene-dependent | Fog is often the first major slowdown |
| Motion blur | Off | Optional | Test against captions/punch-ins; it can soften fast cuts |
| Color management | AgX or Standard | Pick per look | Standard is punchier; AgX rolls off highlights more gently |
| Compositor | Off for material tests | Glare for bloom | Add glow after exposure is correct |

Do not enable every quality feature at once. Establish a clean,
correctly exposed frame first, then add ray tracing, volumetrics,
and glare one at a time so you know what caused a slowdown or artifact.

### Step 3: convert materials

Workbench color does not automatically become a good Eevee material.

- **Characters/clothing:** use Principled BSDF with the clothing/face
  texture in **Base Color**. Start around roughness `0.55–0.85` for
  cloth/plastic-looking blocky surfaces; avoid mirror-like specular
  unless the object is meant to be glossy.
- **Vertex-colored props:** add a **Color Attribute** node and connect
  it to Principled BSDF **Base Color**. Without that node, converted
  CC0 props may render grey or white.
- **Windows, lamps, signs:** use an Emission shader or Principled
  emission controls. Keep emission strength moderate and let the
  compositor Glare node create bloom; extreme emission clips to white.
- **Toon shaders:** now possible, but test them on faces and clothing
  before adopting one. A toon ramp that looks good on a house can
  flatten a face or destroy the yellow-keyword caption contrast.
- **Transparent fake-glow planes:** disable or greatly reduce the old
  halo/pool/haze geometry once real lights exist. Keeping both usually
  causes double glow, visible discs, and transparency sorting errors.
- **Textures:** pack or relink external textures before batch
  rendering, and check **File → External Data → Report Missing Files**.

### Step 4: light the night for real

A reliable starting rig for a TownForge street scene:

1. **World:** very dark blue, low strength, so unlit areas are not
   pure black.
2. **Moon/key light:** one dim blue Sun or large Area light for shape
   and readable faces.
3. **Streetlights:** warm Point or Spot lights at lamp heads. Enable
   shadows only on the lights that need to ground characters/props.
4. **Windows/practicals:** emissive materials first; add actual
   lights only where they must spill onto nearby geometry.
5. **Red-light beat:** keyframe lamp color and energy from warm to
   red on the exact narration/caption anchor. Keep faces readable—
   horror works better when the audience can still see the reaction.
6. **Interior:** cool window light plus one warm practical, with an
   under-door strip only if it still reads at phone size.

Judge exposure at 100% and at phone size. If blacks crush, raise the
world/fill slightly before raising every lamp; if highlights clip,
lower emission and use gentler glare.

### Step 5: keep the outline, retune it

The inverted-hull outline still works in Eevee and is usually cheaper
and more consistent than Freestyle for this style.

- Hull material: near-black, mostly unlit/emissive-looking.
- Enable **Backface Culling** on the hull material.
- Disable hull shadow casting/receiving where your Blender version
  exposes those controls.
- Start around `0.015–0.03` world units and inspect close-ups at
  native resolution. Full-res frames often need a thinner hull than
  the half-res CPU render.
- If the hull fills the character, check face orientation and
  backface culling before changing thickness.

### Step 6: test frames and benchmark

Render stills from the hardest shots, not the easiest: a wide night
street, a face close-up, the red-light snap, a sprint/motion shot,
and an interior. Check:

- faces and clothing are readable;
- lamp/window highlights are not clipped;
- transparent objects sort correctly;
- outlines are even and do not blob at joints;
- shadows ground the characters without acne or peter-panning;
- captions will still contrast against the brightest background.

Then render 10–30 consecutive frames and time the whole command,
including Blender startup and scene loading. Multiply by the episode
frame count before committing. A single still is not a benchmark.

### Step 7: batch-render frames

From a desktop terminal, render one test frame:

```bash
blender -b scene_gpu.blend -o //frames_gpu/frame_ -F PNG -f 1
```

Render a frame range or the full animation:

```bash
# Frames 1-240
blender -b scene_gpu.blend -o //frames_gpu/frame_ -F PNG -s 1 -e 240 -a

# Full scene frame range
blender -b scene_gpu.blend -o //frames_gpu/frame_ -F PNG -a
```

If you want the engine/resolution enforced by script rather than
saved in the `.blend`, use a small setup script. This selects Eevee
without hard-coding one Blender version's engine identifier:

```python
# gpu_render_setup.py
import bpy

scene = bpy.context.scene
engine_ids = {
    item.identifier
    for item in scene.render.bl_rna.properties["engine"].enum_items
}
scene.render.engine = (
    "BLENDER_EEVEE" if "BLENDER_EEVEE" in engine_ids
    else "BLENDER_EEVEE_NEXT"
)
scene.render.resolution_x = 1080
scene.render.resolution_y = 1920
scene.render.resolution_percentage = 100
scene.render.fps = 24
if hasattr(scene.eevee, "taa_render_samples"):
    scene.eevee.taa_render_samples = 64
```

```bash
blender -b scene.blend --python gpu_render_setup.py \
  -o //frames_gpu/frame_ -F PNG -a
```

For long episodes, split work into resumable ranges and keep the
numbered PNGs. You can run multiple Blender processes on separate
ranges, but each process duplicates the scene in VRAM and competes
for CPU/RAM—start with one process, watch memory, and only then try
two. Never point two processes at the same output frames.

### Step 8: mux and QC as usual

Feed the native 1080×1920 Eevee frames into the existing mux path and
skip the lanczos upscale step. Punch-ins, grade, captions-last order,
loudnorm, and QC gates do not change:

```bash
python3 tools/qc_gates.py final.mp4 \
  --captions captions.ass --words words.json \
  --expect-duration 40 --max-size-mb 20
```

Build a Workbench-vs-Eevee frame sheet before replacing a known-good
episode. If the sharper render pushes the file over your size target,
adjust delivery encoding (for example CRF) rather than re-rendering.

### GPU troubleshooting

| Symptom | Likely cause / fix |
|---|---|
| Blender uses integrated graphics or llvmpipe | Set Blender to the discrete/high-performance GPU in OS/vendor settings; update drivers; verify the render log |
| Black frame in Eevee | No world/light contribution, wrong camera, missing textures, or materials not converted from Workbench colors |
| Crash, freeze, or out-of-memory | Lower resolution/samples, disable ray tracing/volumetrics, reduce texture size and transparent layers, close other GPU apps, render fewer parallel processes |
| Headless render fails but GUI works | Eevee needs a graphics context; use a desktop session or a supported EGL setup instead of display-less SSH |
| Scene looks washed out or too dark | Fix world/fill/exposure first; compare AgX vs. Standard; do not compensate only with stronger lamps |
| Double glow or visible halo discs | Old fake-practical geometry is still enabled alongside real lights/emission/glare |
| Transparent objects pop or sort wrongly | Reduce stacked transparent planes; check material blend/transparency settings for your Blender version |
| Outline is too thick or fills the body | Enable backface culling, check normals, disable hull shadows, retune thickness at native resolution |
| Shadows flicker or crawl | Reduce shadow-casting lights, raise samples, adjust shadow bias/resolution controls, avoid tiny lights at grazing angles |
| GPU render is still slow | CPU scene preparation, volumetrics, many shadow lights, high samples, huge textures, or PNG compression may dominate; profile one feature at a time |
| Props are grey | Vertex colors exist but no Color Attribute node feeds Principled Base Color |
| Missing textures only in batch mode | Relink/pack external data and use paths that exist on the render machine |

Cycles is available on many GPUs, but it is not TownForge's
recommended GPU path: for stylized blocky Shorts, Eevee normally gives
the useful lighting/shader unlock at far lower render cost. Use
Cycles only if you specifically want path-traced realism and have
benchmarked the time.

## Autonomous operation with Muse

TownForge was built by **Muse** to be operated by an AI agent —
Muse researches, builds, renders, QCs, and delivers on this instance,
and other AI coding agents can run the same loop. The human gives
direction and approvals. The working loop:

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

Rules that keep autonomy safe: the default path never requires a
human render hand-off, no credentials/cookies, no unlicensed assets,
no curl|bash installers, licenses manifested per episode. The Eevee
section above is for people rendering TownForge on their own GPU;
Muse built TownForge and operates this instance of the pipeline; other AI coding agents can operate it too (see below).

## AI agents that can operate TownForge

TownForge itself was built by **Muse**, which also operates this
instance. Other coding agents can operate it too, provided they are given the
right environment and permissions. Listing an agent here is **not an
endorsement**, and TownForge has not been tested end to end with every
tool below. Capabilities, pricing, model access, and approval behavior
change over time; check each provider's current documentation.

### What any agent needs

- **Workspace access:** read/write access to the TownForge checkout and
  the external kits, assets, and model files fetched during setup.
- **Terminal access:** permission to run Python, FFmpeg, Git, and
  headless Blender commands, inspect logs, and read output files/frames.
- **Long-running work:** renders and model downloads can take a long
  time. The agent, terminal session, or background job must be able to
  keep running, resume interrupted frame ranges, and report progress.
- **Human approvals:** keep approval gates for installing or running
  external code, downloading large models, using credentials, spending
  money, publishing, sending files, or making other external changes.
- **A clear task and stop scope:** give the agent the episode goal,
  constraints, deliverable, and what not to do. Review frames, audio,
  captions, licenses, and QC results before publishing.

An agent that can only chat or edit isolated snippets is not enough for
the full pipeline. It needs to execute and verify work in the actual
environment where Blender and the project files live.

### Agent options

| Agent | How it would operate TownForge | What to set up / watch |
|---|---|---|
| **Muse** | Builder/operator of TownForge: research, code, parallel workstreams, headless rendering, frame inspection, QC, and delivery. | Human direction plus explicit approvals for external code, downloads, and outward actions. |
| **Claude Code** | Terminal-based coding agent that can work in the checkout, run build/render/QC commands, and iterate from logs. | Install/sign in per Anthropic's docs; grant workspace and command permissions carefully; keep long renders resumable or backgrounded. |
| **Muse** | Terminal-based coding agent for editing the repo, running scripts, diagnosing failures, and verifying outputs. | OpenAI account/model access as required by current docs; configure sandbox/approval settings so required local tools can run without granting unnecessary access. |
| **Gemini CLI** | Terminal agent that can inspect the project, edit files, and run shell-based pipeline steps. | Google account or API access as required; confirm command execution and file permissions in your installation, and supervise long-running jobs. |
| **OpenCode** | Terminal coding agent that can use a configured model provider to edit code and run pipeline commands. | Configure a supported provider/model and credentials through its own secure setup; verify shell access, context limits, and background-job behavior. |
| **Aider** | Git-oriented pair-programming agent, useful for code changes, scripts, and iterative fixes with human review. | Configure a model/API or local model; TownForge renders still need shell execution and supervision, and large binary/output files should stay out of Git. |
| **Cursor / Windsurf agents** | IDE agents that can edit the workspace and, depending on configuration, run terminal commands and inspect results. | Open the TownForge folder in the IDE, enable the needed terminal/file permissions, and keep the IDE/session available for long tasks or move renders to a background process. |
| **Devin-like cloud agents** | Hosted software agents that may clone the repo, provision a workspace, write code, and run tests or builds. | They need a provisioned Linux environment with Blender, FFmpeg, Python, storage, and any external assets/models; local files and GPU access are not automatic. Review credentials, cost, data handling, and approval controls. |

### Practical recommendation

Start with one agent in a disposable or backed-up checkout. Ask it to
read this README, verify prerequisites, run the smoke tests, and produce
a short plan before rendering. Approve external downloads and code
execution explicitly. For a full episode, prefer an agent setup that
can run commands for an extended period, preserve logs, inspect frames,
and stop cleanly at the agreed scope.

## Showcase

Watch how easy TownForge is: [TownForge showcase video](https://github.com/r4yan2wavy/TownForge/releases/download/v7-ep1/townforge-showcase.mp4) — one rule in, finished horror Short out.

## Episode 1 showcase — "The Red Streetlights" (v7)

> **Town rule:** if the streetlights turn red, lock your door and never
> answer a knock.

Leo and Maya stay out too late — and the streetlights turn red twenty
minutes early. They sprint home, kill the lights, and hold their breath
while something outside knocks on the door *exactly* like Maya. Then it
speaks in her voice. The final line loops straight back to the hook:

> *"Leo, if that's me outside, why is it wearing my shoe?"*

**▶ Watch / download:** [Episode 1 v7 release](https://github.com/r4yan2wavy/TownForge/releases/tag/v7-ep1) — the full
`in-this-town-ep1-v7.mp4` video is attached there as a GitHub Release
download (not stored in git history).

### What's in the v7 cut

- **Voice B narration** — qwentts.cpp (built from source, MIT) running
  Qwen3-TTS weights (Apache 2.0), speaker "aiden", blind-tested straight
  into v7. 176 words at 264 wpm, exactly 40.000 s. Shot cuts, captions,
  punch-ins, and audio cues were all re-derived from the new word
  timings (shifts up to 0.69 s vs. the previous voice).
- **Outline-hull characters** — inverted-hull shells (0.03 world units,
  Workbench backface culling) on Leo and Maya so the blocky characters
  pop day and night, Roblox-style, at zero shader cost.
- **Fake-practical night look** — lamp halos, translucent light pools
  and wet streaks that swap red at the snap, warm/cool lit windows,
  blue distance haze, moon-window glow and a warm under-door strip
  inside. All faked, because Workbench ignores real lights/shaders.
- **CC0 city props** — kit-cidade-lowpoly dressing (houses, bus stop,
  cars, shops, park trees/bench/fountain) converted to vertex colors
  for Workbench; 556 frames re-rendered for the dressed shots.
- **CC0 foley + procedural score** — constructive-io foley re-cued to
  voice B (crickets cut at red, knocks synced to the door shake,
  heartbeat, footsteps, thunder, door) layered over the six-cue
  procedural mix (heartbeat 74→102 bpm, risers, stingers, fluorescent
  hum dying, whisper under the outside voice), ducked under narration.
- **Captions & edit** — 72 ALL-CAPS chunks, yellow keyword, pop
  animation (115%→100% over 60 ms), punch-in zooms at the red lights,
  the knock, and the cliffhanger (returning to 1.0× for the loop).
- **QC gates PASS** — specs, loudness, black/frozen frames, and caption
  coverage/drift checked automatically before shipping.

### How Episode 1 was made (summary)

1. **Script** — town rule + deadline in the first 3 seconds, proof,
   plan, escalation, test, near-catch, final-line twist cliffhanger
   looping to the hook ([`episodes/ep1/script.txt`](episodes/ep1/script.txt)).
2. **Narration** — local TTS (voice B above) → `voice.wav` +
   `words.json` word timings; captions/cuts/cues derive from timings.
3. **Scenes** — true 3D blocky characters in Blender Workbench,
   headless, 540×960, drawn expression faces, outline hulls,
   fake-practical night kit, CC0 prop dressing.
4. **Render** — resumable numbered frames (965 verified), lanczos
   upscale to 1080×1920, punch-ins and grade, captions burned last.
5. **Audio** — six-cue procedural music/SFX + CC0 foley stems,
   sidechain-ducked under the voice, two-pass loudnorm to −15 LUFS.
6. **QC + delivery** — automated gates (below), before/after compare
   sheet, honest-limits notes, MP4 attached as a Release download.

### Reference specs

| Spec | Value |
|---|---|
| Duration / size | 40.000 s |
| Video | 1080×1920, 24 fps, H.264 yuv420p, faststart |
| Audio | AAC 48 kHz, −15.0 LUFS, TP −0.9 dBTP |
| Narration | Voice B (qwentts "aiden"), 176 words, 264 wpm |
| Captions | 72 chunks, verifier PASS, max drift 5 ms |
| Frames | 965 verified (540×960 Workbench → lanczos upscale) |
| QC | PASS — no black/frozen frames (mono audio warning only) |

Honest limits: half-res softness on the CPU path, mild ring banding on
flat walls from the glow discs, props read at frame edges in tight
portrait framing. Full build notes:
[`docs/ep1-v7-notes.md`](docs/ep1-v7-notes.md) ·
[`docs/voice-b-notes.md`](docs/voice-b-notes.md) ·
[`docs/LICENSE-MANIFEST-ep1-v7.md`](docs/LICENSE-MANIFEST-ep1-v7.md).

## Troubleshooting

| Symptom | Fix |
|---|---|
| Characters look flat / no glow | Expected in Workbench — shaders/lights are ignored. Use the fake-practical kit, or follow [Render on your own GPU](#render-on-your-own-gpu) and convert materials/lights for Eevee. |
| Render takes forever | Eevee/Cycles without a suitable GPU can be extremely slow. Use Workbench half-res, or verify Eevee is actually using your discrete GPU. |
| Outline hull fills the character | Enable Workbench backface culling; hull thickness ~0.03 world units. |
| Captions drift after voice swap | Rebuild captions/cuts/cues from the new `words.json`; never reuse the old voice's timings. |
| qwentts build fails on BLAS | Build CPU-only without BLAS: plain `cmake -DCMAKE_BUILD_TYPE=Release`, target `qwen-tts`. |
| Voice sounds stretched | `atempo` beyond ~×1.35 artifacts. Tighten pauses first, then stretch less. |
| Props render grey in Workbench | GLB color is PBR material-only; bake baseColor → vertex colors (`tools/convert_glb_vertex_colors.py`). |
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

Original code in this repo: **TownForge License v1.0** (see [LICENSE](LICENSE)) — use, edit, copy snippets, distribute, and sell freely, commercial included; just keep the license + attribution notice.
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

