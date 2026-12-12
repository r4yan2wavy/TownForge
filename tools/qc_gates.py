#!/usr/bin/env python3
"""Unified POST/QC gates for 'in this town' shorts (Ep1 v6/v7+).

Usage:
  qc_gates.py <video.mp4> [--captions captions.ass] [--words words.json]
              [--json out.json] [--expect-duration 40] [--max-size-mb 25]

Gates (FAIL = exit 1):
  delivery specs : 1080x1920, 24fps, h264/yuv420p, aac audio present,
                   duration expect+-2s, size <= max-size-mb
  loudness       : integrated -16..-12 LUFS, true peak <= -0.5 dBTP (ebur128)
  blackdetect    : total black (pix_th=0.10, d>=0.25s) <= 0.5s
  freezedetect   : no frozen segment >= 1.0s (n=0.003)
  signalstats    : mean YAVG 40..210, mean SATAVG >= 25 (saturated grade)
  captions       : (if --captions) reuses ep1-redo-qa/verify_captions.py —
                   word coverage vs words.json, overlap, drift, speech gaps
Warnings (never fail): mono audio, sample rate != 48000, faststart absent.
Patterns adapted from ep1-redo-qa/{delivery_gate,short_qa,verify_captions}.py
(agent-video-toolkit QC pattern: one gate script, JSON verdict, exit code).
"""
import argparse, json, os, re, subprocess, sys, statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)

def run(args):
    return subprocess.run(args, capture_output=True, text=True)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--captions", default=os.path.join(BASE, "ep1-redo-qa/captions_v6.ass"))
    ap.add_argument("--words", default=os.path.join(
        BASE, "kit-work/RobloxStories/videos/red_v6/audio/words.json"))
    ap.add_argument("--json", dest="json_out")
    ap.add_argument("--expect-duration", type=float, default=40.0)
    ap.add_argument("--max-size-mb", type=float, default=25.0)
    ap.add_argument("--skip-captions", action="store_true")
    a = ap.parse_args()
    vid = a.video
    fails, warns = [], []

    probe = json.loads(run(["ffprobe", "-v", "error", "-show_streams",
                            "-show_format", "-of", "json", vid]).stdout)
    v = next(s for s in probe["streams"] if s["codec_type"] == "video")
    au = next((s for s in probe["streams"] if s["codec_type"] == "audio"), {})
    dur = float(probe["format"]["duration"]); size = os.path.getsize(vid)
    num, den = v["r_frame_rate"].split("/"); fps = float(num) / float(den)
    if (v["width"], v["height"]) != (1080, 1920): fails.append(f"resolution {v['width']}x{v['height']}")
    if abs(fps - 24) > 0.1: fails.append(f"fps {fps}")
    if v["codec_name"] != "h264" or v.get("pix_fmt") != "yuv420p":
        fails.append(f"codec/pix_fmt {v['codec_name']}/{v.get('pix_fmt')}")
    if au.get("codec_name") != "aac": fails.append(f"audio codec {au.get('codec_name')}")
    if abs(dur - a.expect_duration) > 2: fails.append(f"duration {dur:.2f}s (expect ~{a.expect_duration})")
    if size > a.max_size_mb * 1e6: fails.append(f"size {size/1e6:.1f}MB > {a.max_size_mb}MB")
    if au.get("channels") == 1: warns.append("audio mono (platforms accept; stereo preferred)")
    if au.get("sample_rate") not in (None, "48000"):
        warns.append(f"audio sample_rate {au.get('sample_rate')} (48000 preferred; loudnorm upsamples)")
    with open(vid, "rb") as f:
        head = f.read(1 << 20)
    if b"moov" not in head: warns.append("moov not in first 1MB (no faststart)")

    # one decode pass: loudness + black + freeze
    loud = run(["ffmpeg", "-v", "info", "-i", vid, "-af", "ebur128=peak=true",
                "-f", "null", "-"]).stderr
    m = re.findall(r"I:\s+(-?\d+\.\d+) LUFS", loud)
    tp = re.findall(r"Peak:\s+(-?\d+\.\d+) dBFS", loud)
    lufs = float(m[-1]) if m else None; peak = float(tp[-1]) if tp else None
    if lufs is None or not -16 <= lufs <= -12: fails.append(f"loudness {lufs} LUFS (want -16..-12)")
    if peak is None or peak > -0.5: fails.append(f"true peak {peak} dBTP (want <=-0.5)")

    # single video decode pass: black + freeze + signalstats together
    vpass = run(["ffmpeg", "-v", "info", "-i", vid, "-vf",
                 "blackdetect=d=0.25:pix_th=0.10,freezedetect=n=0.003:d=1.0,"
                 "signalstats,metadata=print:key=lavfi.signalstats.YAVG,"
                 "metadata=print:key=lavfi.signalstats.SATAVG",
                 "-an", "-f", "null", "-"]).stderr
    blacks = [(float(x), float(y)) for x, y in
              re.findall(r"black_start:(\S+) black_end:(\S+)", vpass)]
    black_total = round(sum(y - x for x, y in blacks), 2)
    if black_total > 0.5: fails.append(f"black {black_total}s {blacks}")
    freezes = re.findall(r"freeze_start: (\S+)", vpass)
    if freezes: fails.append(f"frozen frames >=1s at {freezes}")
    ys = [float(x) for x in re.findall(r"lavfi\.signalstats\.YAVG=([\d.]+)", vpass)]
    ss = [float(x) for x in re.findall(r"lavfi\.signalstats\.SATAVG=([\d.]+)", vpass)]
    yavg = round(st.mean(ys), 1) if ys else None
    satavg = round(st.mean(ss), 1) if ss else None
    if not ys: fails.append("no signalstats frames")
    else:
        if not 40 <= yavg <= 210: fails.append(f"YAVG mean {yavg}")
        if satavg < 25: fails.append(f"SATAVG mean {satavg} (washed out?)")

    cap = None
    if not a.skip_captions:
        verifier = os.path.join(BASE, "ep1-redo-qa/verify_captions.py")
        r = run([sys.executable, verifier, a.captions, a.words])
        cap = {"ass": a.captions, "exit": r.returncode,
               "output": r.stdout.strip().splitlines()}
        if r.returncode != 0: fails.append("caption verifier FAIL (see captions.output)")

    res = {"video": vid, "codec": v["codec_name"], "pix_fmt": v.get("pix_fmt"),
           "width": v["width"], "height": v["height"], "fps": fps,
           "audio": au.get("codec_name"), "audio_channels": au.get("channels"),
           "audio_sample_rate": au.get("sample_rate"),
           "duration_s": round(dur, 2), "size_mb": round(size / 1e6, 2),
           "lufs_I": lufs, "true_peak_dbtp": peak,
           "black_segments": blacks, "black_total_s": black_total,
           "freeze_starts": freezes, "frames_sampled": len(ys),
           "yavg_mean": yavg, "satavg_mean": satavg,
           "captions": cap, "warnings": warns,
           "result": "FAIL" if fails else "PASS", "fails": fails}
    print(json.dumps(res, indent=1))
    if a.json_out:
        with open(a.json_out, "w") as f: json.dump(res, f, indent=1)
    sys.exit(1 if fails else 0)

if __name__ == "__main__":
    main()
