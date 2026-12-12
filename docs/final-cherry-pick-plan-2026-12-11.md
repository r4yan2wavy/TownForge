# In This Town — Final Cherry-Pick Plan (2026-12-11, batches 1-7 deep-checked)

~55 repos verified static-only. No character-quality breakthrough exists for the CPU VM; ceiling is half-res Workbench softness. Only real quality jump = full-res EEVEE on Rayan's RTX 3050 laptop.

## Phase 1 — Quick-wins pack (~1.5 days, VM, Ep2 prep)
Audio: lostwave (CC0, pin 0.4.0) + owoevan sfx-skill recipes + motion-graphics CC0 one-shots + Meta/Oculus horror foley subset (CC BY credit in description) + sfx-kit subset placed by sync.at schema.
Captions/edit: caption pop tag, wordcaps verifier on narrator stem, ffmpeg-mcp zoom/duck recipes, MakeMyClip pause-snap punch-ins, word-captions chunker rules, ffmpeg-skill check/look/loudness delivery gate (pinned).
QA/animation rules: camcheck + short_qa, snx bug-check gate, toolkit QA thresholds, dillydog audit thresholds, Robo-Skill numeric rules clean-room (no license), yuzhang spring/first-second rules.
Voice: Kokoro voice blending A/B.
Night/render: fake-practicals kit (lamp glow discs, warm windows, wet streaks), resumable render queue rewrite.

## Phase 2 — Spikes (test, keep only if wins)
- bene-proggen-maps vs open-city town backdrop still vs v5 street (Workbench kills night/palette both)
- pocket-tts CC0 voice A/B vs Kokoro (voice licenses vary, some NC)
- French Houses background dressing pilot
- KittenTTS mini audition (backup voice)
- audio-as-code one music-box cue A/B

## Phase 3 — Laptop (when Rayan on RTX 3050)
- EEVEE full-res Ep1 test render + PseudoRenderingFarm 2 instances
- RBX_Toolbox offline template mining (never login/update/pip/AI key)
- Optional: ESRGAN upscale A/B, Chatterbox/WanGP accent experiments, official Studio MCP session

## Never touch
No-license: mantice, BuildingNodes code, Leon street gen, swing-city, Robo-Skill verbatim, localDirector code. Noncommercial: vex, ctc-aligner default model, pocket NC voices, NC upscalers. Security: Roqer, gfxblit, sound-forge-pro-suite, kelvara, captions-cli, bridge.py/exec sockets, curl|bash installers, unlicensed MP3s (playlikemen), any .ROBLOSECURITY handling, FreeVideo MiniMax weights (exclude USA).

## Ep2 flow with pack
viewgum rule test -> script ~60s -> checker -> voice blend narration -> staging with bug-check/camcheck gates -> fake-practicals night -> resumable render -> SFX layers + six-cue music -> captions pop+verifier -> ffmpeg delivery gate -> <=20MB.
