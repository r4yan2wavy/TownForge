# Repo batches deep-checked — Dec 11, 2026 (late evening)

Rayan sent results from multiple other AIs using Muse's detailed prompt.
Batches 1–6 deep-checked (claims verified, not trusted). Rayan said
"i think im gonna do one more" — final updated ranked plan waits for
that last batch. Do not start building from these until he says go.

## Quick wins pack (~1 day total, Ep. 2 prep)
1. lostwave + owoevan-dev/sfx-skill — CC0 horror SFX palettes
   (stingers/heartbeat/footsteps/creaks) into the six-cue mix.
   owoevan: 43 recipes, loudness-matched — best find in batch 3.
   lostwave: MIT + CC0, 41 presets, tiny — best find in batch 2.
2. Caption pop tag + wordcaps verifier — punchier captions, coverage QA.
3. camcheck + short_qa (blocky-horror / playlikemen QA scripts) —
   camera speed/jerk checks, automated video QA. NOT playlikemen's
   renderer (docs say 6 min on 64 cores, weaker characters,
   unlicensed MP3s inside).
4. dillydog580 animation audit rules + Robo-Skill numbers —
   foot-drift/loop thresholds, blink/reaction timing.
   Clean-room only: Robo-Skill has no license.
5. Kokoro voice blending — unique narrator identity, ~20 lines;
   skip Kokoro-FastAPI's Docker server.
6. ffmpeg-mcp zoom/duck recipes — timed punch-ins, music ducking;
   steal code, not the server.
7. Batch 5 additions: motion-graphics CC0 one-shots, MakeMyClip
   punch-in rules.
8. Batch 6 additions: fake-practicals night kit (lamp glow discs,
   warm windows, wet-streak planes — fakes Eevee lighting in
   Workbench, zero render cost) and a resumable render queue.

## Spikes (test before committing)
- bene-proggen-maps town backdrop vs v5 street (2–4h) — Workbench
  kills its night lights; may only pay off on the RTX 3050.
- open-city (batch 5) — real, but night mode/palette die in
  Workbench, same trap as bene.
- pocket-tts voice A/B vs Kokoro (1–2h) — some voice licenses
  noncommercial.
- KittenTTS — audition only.
- French Houses (IRCSS) background dressing pilot — medieval style
  may clash.
- Piper en_US-sam as backup voice only.
- RBX_Toolbox bundled templates offline (better hair/clothing/
  staging) — never log in with it.

## Character / video quality verdict (given to Rayan Dec 11)
- On Muse's CPU VM: polish only; half-res upscale softness is the
  ceiling, characters stay a bit blurry/flat.
- Only real quality jump: full-res EEVEE on Rayan's RTX 3050 +
  i5-13th-gen laptop (+ PseudoRenderingFarm there; parallel gain
  on Muse's 4 cores ≈ zero). Crisp 1080×1920, real lighting/
  shadows, minutes instead of ~39.
- Real Roblox Studio via official Studio MCP: authentic but
  multi-day setup, window-recording capture, account needed.
- Batch 5's AI confirmed: no better character rig/face repo exists
  than what we already have. Ceiling is hardware, not search.
- Suggested path: Ep. 2 on the VM with quick wins; test one EEVEE
  render of Ep. 1 when Rayan is on his laptop.

## Never touch / skip
- No license: mantice, BuildingNodes, Leon street generator,
  swing-city (also wrong style).
- Noncommercial: vex (PolyForm), ctc-forced-aligner model.
- Security: Roqer (silent auto-update exe), gfxblit
  (unauthenticated exec socket + hardcoded API key),
  sound-forge-pro, Callikino (stub features + shell injection +
  fake license).
- FreeVideo weights (exclude USA), unlicensed MP3s in
  playlikemen, any .ROBLOSECURITY tool, curl|bash installers.
- blender-mcp (GPL not MIT, telemetry on by default, our scripts
  already do it), procedural_city_generation (dead since 2016),
  edge-tts (blocked on VM), latentscore (calm ambient, heavy
  downloads), stable-ts (archived), SuperImageDenoiser (Cycles on
  VM CPU = hours), BlenderGIS, lightstudio (Workbench ignores
  lights), captions-cli (paywalled karaoke), Chrrxs
  robloxstudio-mcp (official Studio MCP safer).
- Several batch AIs got licenses/safety claims wrong — always
  verify before trusting a batch report.

## Batch 8 (2026-12-12, best-of-best no-specs prompt)
- MaximumADHD/Roblox-Plugins SKIP (Studio GUI, claims wrong)
- Character-Realism/ragdoll PARTIAL steal numbers; RigConverter/radiosity SKIP GPL dormant
- USE: kayquer/kit-cidade-lowpoly CC0 subset (bake vertex colors), constructive-io foley CC0 subset
- PARTIAL: outfit-studio UV tables, realcugan CPU spike, qwentts A/B, CyclesTooner outline reimplement, agent-video-toolkit QC patterns, acestep offline library only
- SKIP: LSCherry, zeberus, mistwright addon, eyecandy, advanced-classic-clothing no-license, loudness duplicate, rhubarb for now
- Autonomous only, no laptop 3050 (Rayan 2026-12-12)
