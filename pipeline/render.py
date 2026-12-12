#!/usr/bin/env python3
"""In This Town — original 2.5D blocky-town vertical story renderer.

Pipeline: storyboard.json -> Piper TTS per line -> procedural Pillow frames
-> procedural music/SFX (numpy) -> FFmpeg 1080x1920 MP4.
No third-party game assets are used; every shape is drawn in code.
"""
import json, math, os, subprocess, sys, textwrap, wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).parent
W, H = 1080, 1920
FPS = 24
SR = 44100
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONTB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
VOICES = {  # piper model paths; override with env PIPER_VOICE_DIR
    "ryan": "en_US-ryan-high.onnx",
    "amy": "en_US-amy-medium.onnx",
    "joe": "en_US-joe-medium.onnx",
}
SPEAKER_VOICE = {"narrator": "ryan"}
SPEAKER_LABEL = {"narrator": "Narrator"}
SPEAKER_COLOR = {"narrator": (255, 210, 80), "leo": (90, 200, 255),
                 "maya": (255, 130, 190), "finn": (190, 190, 200), "shadow": (255, 80, 80)}

def font(size, bold=True):
    return ImageFont.truetype(FONTB if bold else FONT, size)

def lerp(a, b, t): return a + (b - a) * t
def clamp(v, lo=0.0, hi=1.0): return max(lo, min(hi, v))
def mix(c1, c2, t): return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))

SKIES = {
    "day":       ((90, 180, 255), (190, 230, 255)),
    "afternoon": ((110, 170, 240), (255, 220, 170)),
    "sunset":    ((70, 60, 140), (255, 140, 80)),
    "night":     ((8, 10, 35), (35, 40, 80)),
}

# ---------------------------------------------------------------- backgrounds
def sky_gradient(sky):
    top, bot = SKIES[sky]
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    for y in range(H):
        arr[y, :, :] = mix(top, bot, y / H)
    return Image.fromarray(arr)

def house(d, x, y, w, h, body, roof, lit, night):
    d.rectangle([x, y, x + w, y + h], fill=body, outline=(0, 0, 0), width=4)
    d.polygon([(x - 18, y), (x + w / 2, y - h * 0.42), (x + w + 18, y)], fill=roof, outline=(0, 0, 0))
    d.rectangle([x + w * 0.4, y + h * 0.45, x + w * 0.6, y + h], fill=(110, 70, 40), outline=(0, 0, 0), width=3)
    for wx in (x + w * 0.12, x + w * 0.68):
        c = (255, 220, 120) if lit else ((40, 50, 80) if night else (180, 225, 255))
        d.rectangle([wx, y + h * 0.2, wx + w * 0.2, y + h * 0.45], fill=c, outline=(0, 0, 0), width=3)

def streetlight(img, x, y, mode, t):
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([x - 7, y - 430, x + 7, y], fill=(45, 48, 58))
    d.rectangle([x - 7, y - 445, x + 95, y - 428], fill=(45, 48, 58))
    lamp = {"off": (200, 205, 215), "white": (255, 250, 215), "red": (255, 40, 40)}[mode]
    if mode != "off":
        glow = Image.new("RGBA", (420, 420), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        pulse = 0.75 + 0.25 * math.sin(t * 6) if mode == "red" else 1.0
        for r in range(200, 0, -20):
            a = int(115 * pulse * (1 - r / 210))
            gd.ellipse([210 - r, 210 - r, 210 + r, 210 + r], fill=lamp + (a,))
        img.paste(Image.alpha_composite(img.convert("RGBA"), _place(glow, x + 88, y - 436)).convert("RGB"), (0, 0))
        d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([x + 55, y - 452, x + 122, y - 420], 10, fill=lamp, outline=(0, 0, 0), width=3)

def _place(layer, cx, cy):
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    canvas.alpha_composite(layer, (int(cx - layer.width / 2), int(cy - layer.height / 2)))
    return canvas

def background(location, sky, lights, t):
    img = sky_gradient(sky)
    d = ImageDraw.Draw(img, "RGBA")
    night = sky in ("night", "sunset")
    ground_y = 1420
    if sky == "night":
        rng = np.random.default_rng(7)
        for _ in range(140):
            x, y = rng.integers(0, W), rng.integers(0, 900)
            d.ellipse([x, y, x + 4, y + 4], fill=(255, 255, 255, 200))
        d.ellipse([600, 300, 710, 410], fill=(240, 240, 220))
        d.ellipse([570, 285, 675, 395], fill=SKIES["night"][0] + (255,))
    elif sky in ("day", "afternoon"):
        d.ellipse([610, 300, 750, 440], fill=(255, 230, 110))
        for cx, cy in ((220, 330), (520, 270)):
            for dx, dy, r in ((0, 0, 70), (70, 10, 55), (-70, 12, 50)):
                d.ellipse([cx + dx - r, cy + dy - r * 0.55, cx + dx + r, cy + dy + r * 0.55], fill=(255, 255, 255, 235))
    if location == "interior":
        d.rectangle([0, 0, W, H], fill=(88, 66, 92) if lights != "red" else (70, 45, 70))
        for x in range(0, W, 180):
            d.line([x, 0, x, ground_y], fill=(0, 0, 0, 35), width=3)
        # window with red/white light outside
        wx, wy, ww, wh = 640, 330, 340, 460
        outside = (120, 15, 25) if lights == "red" else (30, 40, 90)
        d.rectangle([wx, wy, wx + ww, wy + wh], fill=outside, outline=(40, 28, 20), width=14)
        d.line([wx + ww / 2, wy, wx + ww / 2, wy + wh], fill=(40, 28, 20), width=10)
        d.line([wx, wy + wh / 2, wx + ww, wy + wh / 2], fill=(40, 28, 20), width=10)
        if lights == "red":
            d.ellipse([wx + 210, wy + 60, wx + 290, wy + 140], fill=(255, 60, 60))
        # door
        d.rectangle([90, 560, 360, ground_y], fill=(120, 78, 45), outline=(40, 28, 20), width=8)
        d.rectangle([125, 620, 325, 950], outline=(90, 55, 30), width=6)
        d.ellipse([305, 1010, 340, 1045], fill=(230, 190, 80), outline=(0, 0, 0), width=3)
        d.rectangle([0, ground_y, W, H], fill=(105, 74, 52))
        for x in range(-200, W, 160):
            d.line([x, H, x + 260, ground_y], fill=(0, 0, 0, 60), width=4)
        return img
    # distant hills / buildings
    hill = (60, 140, 80) if not night else (22, 45, 40)
    d.polygon([(0, ground_y - 260), (260, ground_y - 470), (560, ground_y - 300),
               (820, ground_y - 500), (W, ground_y - 320), (W, ground_y), (0, ground_y)], fill=hill)
    if location == "street":
        house(d, 40, 880, 300, 420, (245, 220, 180), (190, 70, 60), night, night)
        house(d, 400, 920, 270, 380, (200, 225, 245), (70, 90, 160), night, night)
        house(d, 740, 870, 310, 430, (250, 205, 215), (130, 70, 150), night, night)
        d.rectangle([0, ground_y, W, H], fill=(70, 72, 82))
        d.rectangle([0, ground_y, W, ground_y + 46], fill=(150, 152, 160))
        for x in range(30, W, 190):
            d.rectangle([x, ground_y + 210, x + 110, ground_y + 238], fill=(255, 220, 90))
        streetlight(img, 150, ground_y + 30, lights, t)
        streetlight(img, 860, ground_y + 30, lights, t)
    elif location == "store":
        d.rectangle([90, 700, 990, ground_y], fill=(240, 235, 220), outline=(0, 0, 0), width=5)
        d.rectangle([90, 700, 990, 830], fill=(220, 60, 60), outline=(0, 0, 0), width=5)
        d.text((W / 2, 765), "FINN'S STORE", font=font(74), fill=(255, 255, 255), anchor="mm",
               stroke_width=3, stroke_fill=(120, 20, 20))
        for i, x in enumerate((150, 420, 690)):
            d.rectangle([x, 900, x + 230, 1180], fill=(170, 220, 245) if not night else (255, 220, 140),
                        outline=(0, 0, 0), width=4)
            for j, c in enumerate([(255, 90, 90), (90, 200, 120), (90, 140, 255)]):
                d.rectangle([x + 22 + j * 68, 1030, x + 72 + j * 68, 1120], fill=c, outline=(0, 0, 0), width=3)
        d.rectangle([465, 1180, 615, ground_y], fill=(110, 70, 40), outline=(0, 0, 0), width=4)
        d.rectangle([0, ground_y, W, H], fill=(120, 125, 135))
        d.rectangle([0, ground_y, W, ground_y + 40], fill=(165, 168, 175))
        streetlight(img, 60, ground_y + 20, lights, t)
    elif location == "park":
        for x, s in ((130, 1.0), (880, 1.15), (520, 0.8)):
            d.rectangle([x - 16 * s, ground_y - 330 * s, x + 16 * s, ground_y], fill=(100, 65, 40))
            leaf = (45, 150, 70) if sky != "night" else (25, 80, 50)
            for dx, dy, r in ((0, -430, 150), (-110, -350, 105), (110, -350, 105)):
                d.ellipse([x + dx * s - r * s, ground_y + dy * s - r * s, x + dx * s + r * s, ground_y + dy * s + r * s],
                          fill=leaf, outline=(0, 0, 0, 60), width=3)
        # school silhouette behind
        d.rectangle([300, 1010, 780, ground_y], fill=(215, 180, 150), outline=(0, 0, 0), width=4)
        d.polygon([(280, 1010), (540, 900), (800, 1010)], fill=(150, 70, 60), outline=(0, 0, 0))
        d.text((540, 1085), "SCHOOL", font=font(52), fill=(90, 50, 40), anchor="mm")
        d.rectangle([0, ground_y, W, H], fill=(70, 165, 80) if sky != "night" else (35, 90, 55))
        d.polygon([(430, H), (520, ground_y), (620, ground_y), (760, H)], fill=(210, 190, 150))
        streetlight(img, 210, ground_y + 30, lights, t)
        streetlight(img, 900, ground_y + 30, lights, t)
    if lights == "red" and location != "interior":
        overlay = Image.new("RGBA", (W, H), (255, 30, 30, 42))
        img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    return img

# ------------------------------------------------------------------- avatars
def limb(d, x, y, length, width, angle_deg, color):
    a = math.radians(angle_deg)
    x2, y2 = x + length * math.sin(a), y + length * math.cos(a)
    d.line([x, y, x2, y2], fill=color, width=int(width))
    d.ellipse([x2 - width / 2, y2 - width / 2, x2 + width / 2, y2 + width / 2], fill=color)
    return x2, y2

def avatar(img, spec, cx, ground_y, scale, action, t, face="normal", speaking=False):
    s = scale
    bob = 0.0
    arm_l = arm_r = 12.0
    leg_l = leg_r = 10.0
    jump = 0.0
    if action in ("walk", "run"):
        speed = 9 if action == "walk" else 15
        ph = math.sin(t * speed)
        bob = -abs(math.cos(t * speed)) * 14 * s
        swing = 38 if action == "walk" else 58
        arm_l, arm_r = swing * ph, -swing * ph
        leg_l, leg_r = -swing * 0.8 * ph, swing * 0.8 * ph
    elif action == "wave":
        arm_r = 155 + math.sin(t * 10) * 28
        bob = math.sin(t * 4) * 5 * s
    elif action == "point":
        if cx > W / 2:
            arm_l = 88 + math.sin(t * 3) * 4
        else:
            arm_r = 88 + math.sin(t * 3) * 4
    elif action == "jump":
        jump = -abs(math.sin(t * 5.2)) * 95 * s
        arm_l = arm_r = 140
        leg_l, leg_r = 26, -26
    elif action == "scared":
        arm_l = arm_r = 62 + math.sin(t * 22) * 7
        bob = math.sin(t * 26) * 3.5 * s
    else:
        bob = math.sin(t * 2.4) * 5 * s
        arm_l = 12 + math.sin(t * 2.4) * 5
        arm_r = 12 - math.sin(t * 2.4) * 5
    if speaking and action not in ("wave", "point", "run"):
        arm_r = 45 + math.sin(t * 9) * 16
    base = ground_y + bob + jump
    leg_len, torso_h, head = 150 * s, 185 * s, 128 * s
    hip_y = base - leg_len
    shoulder_y = hip_y - torso_h
    head_cy = shoulder_y - head * 0.58
    d = ImageDraw.Draw(img, "RGBA")
    sh_w = 150 * s * (1 + jump / 500)
    d.ellipse([cx - sh_w / 2, ground_y - 16 * s, cx + sh_w / 2, ground_y + 20 * s], fill=(0, 0, 0, 85))
    skin, shirt, pants = tuple(spec["skin"]), tuple(spec["shirt"]), tuple(spec["pants"])
    if spec.get("hair_style") == "long":
        d.rounded_rectangle([cx - head * 0.62, head_cy - head * 0.55, cx + head * 0.62, hip_y + 30 * s],
                            34 * s, fill=tuple(spec["hair"]))
    limb(d, cx - 38 * s, hip_y, leg_len, 52 * s, leg_l, pants)
    limb(d, cx + 38 * s, hip_y, leg_len, 52 * s, leg_r, pants)
    # torso (blocky, slight 2.5D side face)
    tw = 168 * s
    d.rectangle([cx - tw / 2, shoulder_y, cx + tw / 2, hip_y + 8 * s], fill=shirt, outline=(0, 0, 0), width=4)
    d.polygon([(cx + tw / 2, shoulder_y), (cx + tw / 2 + 26 * s, shoulder_y - 20 * s),
               (cx + tw / 2 + 26 * s, hip_y - 12 * s), (cx + tw / 2, hip_y + 8 * s)],
              fill=mix(shirt, (0, 0, 0), 0.28), outline=(0, 0, 0))
    limb(d, cx - tw / 2 + 6 * s, shoulder_y + 26 * s, 158 * s, 46 * s, -arm_l, shirt)
    limb(d, cx + tw / 2 - 6 * s, shoulder_y + 26 * s, 158 * s, 46 * s, arm_r, shirt)
    # head
    hx0, hy0, hx1, hy1 = cx - head / 2, head_cy - head / 2, cx + head / 2, head_cy + head / 2
    d.rounded_rectangle([hx0, hy0, hx1, hy1], 26 * s, fill=skin, outline=(0, 0, 0), width=4)
    hair = tuple(spec["hair"])
    style = spec.get("hair_style", "cap")
    if style == "cap":
        d.rounded_rectangle([hx0 - 4, hy0 - 8 * s, hx1 + 4, hy0 + head * 0.34], 24 * s, fill=hair)
        d.rectangle([hx0 - 4, hy0 + head * 0.2, hx1 + 34 * s, hy0 + head * 0.34], fill=hair)
    elif style == "long":
        d.rounded_rectangle([hx0 - 4, hy0 - 8 * s, hx1 + 4, hy0 + head * 0.3], 22 * s, fill=hair)
    elif style == "hood":
        d.rounded_rectangle([hx0 - 16 * s, hy0 - 16 * s, hx1 + 16 * s, hy1 + 70 * s], 34 * s, fill=hair)
        d.rounded_rectangle([hx0 + 8 * s, hy0 + 10 * s, hx1 - 8 * s, hy1], 22 * s, fill=skin)
    if face != "none":
        ey = head_cy - 4 * s
        scared = action == "scared" or face == "scared"
        for ex in (cx - 30 * s, cx + 30 * s):
            if scared:
                d.ellipse([ex - 11 * s, ey - 14 * s, ex + 11 * s, ey + 14 * s], fill=(255, 255, 255), outline=(0, 0, 0), width=3)
                d.ellipse([ex - 4 * s, ey - 4 * s, ex + 4 * s, ey + 6 * s], fill=(0, 0, 0))
            else:
                d.ellipse([ex - 7 * s, ey - 11 * s, ex + 7 * s, ey + 11 * s], fill=(20, 20, 20))
        my = head_cy + 34 * s
        if scared:
            d.ellipse([cx - 15 * s, my - 8 * s, cx + 15 * s, my + 20 * s], fill=(90, 30, 30), outline=(0, 0, 0), width=3)
        elif speaking:
            open_h = (10 + 8 * abs(math.sin(t * 13))) * s
            d.rounded_rectangle([cx - 24 * s, my - 4 * s, cx + 24 * s, my + open_h], 5 * s,
                                fill=(120, 45, 45), outline=(0, 0, 0), width=3)
        else:
            d.arc([cx - 30 * s, my - 22 * s, cx + 30 * s, my + 22 * s], 15, 165, fill=(20, 20, 20), width=int(6 * s))
    # name tag
    name = spec["name"]
    f = font(int(40 * s))
    twd = d.textlength(name, font=f)
    nx, ny = cx - twd / 2 - 16 * s, hy0 - 78 * s
    d.rounded_rectangle([nx, ny, nx + twd + 32 * s, ny + 56 * s], 14 * s, fill=(0, 0, 0, 150))
    d.text((cx, ny + 28 * s), name, font=f, fill=(255, 255, 255), anchor="mm")
    return head_cy - head / 2

def bubble(img, cx, top_y, text):
    d = ImageDraw.Draw(img, "RGBA")
    f = font(42, bold=False)
    lines = textwrap.wrap(text, width=24)[:3]
    w = max(d.textlength(l, font=f) for l in lines) + 56
    h = len(lines) * 54 + 40
    x0 = clamp(cx - w / 2, 24, W - w - 24)
    y0 = max(210, top_y - h - 96)
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], 28, fill=(255, 255, 255, 242), outline=(0, 0, 0), width=3)
    d.polygon([(cx - 18, y0 + h - 2), (cx + 18, y0 + h - 2), (cx, y0 + h + 34)], fill=(255, 255, 255, 242))
    for i, l in enumerate(lines):
        d.text((x0 + w / 2, y0 + 20 + i * 54), l, font=f, fill=(25, 25, 35), anchor="ma")

def ui_overlay(img, title, episode, cast_names, scene_i, n_scenes):
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([28, 28, 560, 118], 20, fill=(0, 0, 0, 165))
    d.text((52, 73), title, font=font(52), fill=(255, 255, 255), anchor="lm")
    ew = d.textlength(episode, font=font(34)) + 44
    d.rounded_rectangle([28, 132, 28 + ew, 196], 16, fill=(200, 30, 40, 215))
    d.text((48, 164), episode, font=font(34), fill=(255, 255, 255), anchor="lm")
    # player list (top right)
    d.rounded_rectangle([W - 300, 28, W - 28, 78 + 52 * len(cast_names)], 18, fill=(0, 0, 0, 150))
    d.text((W - 272, 58), "PLAYERS", font=font(32), fill=(180, 220, 255), anchor="lm")
    for i, n in enumerate(cast_names):
        d.ellipse([W - 272, 96 + i * 52, W - 248, 120 + i * 52], fill=(80, 230, 120))
        d.text((W - 232, 108 + i * 52), n, font=font(36), fill=(255, 255, 255), anchor="lm")
    # progress dots
    for i in range(n_scenes):
        x = W / 2 + (i - (n_scenes - 1) / 2) * 44
        c = (255, 210, 80) if i == scene_i else (255, 255, 255, 110)
        d.ellipse([x - 11, 226, x + 11, 248], fill=c)
    # hotbar
    for i in range(5):
        x = W / 2 - 250 + i * 104
        d.rounded_rectangle([x, H - 128, x + 92, H - 36], 14, fill=(0, 0, 0, 130),
                            outline=(255, 255, 255, 160), width=3)
        d.text((x + 46, H - 82), str(i + 1), font=font(38), fill=(255, 255, 255, 200), anchor="mm")

def caption_bar(img, speaker, text, cast):
    d = ImageDraw.Draw(img, "RGBA")
    label = SPEAKER_LABEL.get(speaker, cast.get(speaker, {}).get("name", speaker))
    color = SPEAKER_COLOR.get(speaker, (255, 255, 255))
    f = font(50)
    lines = textwrap.wrap(text, width=34)
    h = 64 + len(lines) * 62 + 26
    y0 = H - 150 - h
    d.rounded_rectangle([36, y0, W - 36, y0 + h], 26, fill=(0, 0, 0, 185))
    d.text((70, y0 + 34), label.upper(), font=font(38), fill=color, anchor="lm")
    for i, l in enumerate(lines):
        d.text((W / 2, y0 + 78 + i * 62), l, font=f, fill=(255, 255, 255), anchor="ma",
               stroke_width=2, stroke_fill=(0, 0, 0))

# --------------------------------------------------------------------- audio
def tts_line(text, voice, out_wav):
    voice_dir = Path(os.environ.get("PIPER_VOICE_DIR", "/tmp/pipervoices"))
    model = voice_dir / VOICES[voice]
    piper = os.environ.get("PIPER_BIN", "/tmp/ttsvenv/bin/piper")
    if model.exists() and Path(piper).exists():
        p = subprocess.run([piper, "-m", str(model), "--length-scale", "0.93", "-f", str(out_wav)],
                           input=text.encode(), capture_output=True)
        if p.returncode == 0 and out_wav.exists():
            return True
    return False

def read_wav(path):
    with wave.open(str(path)) as wf:
        sr, n, ch = wf.getframerate(), wf.getnframes(), wf.getnchannels()
        data = np.frombuffer(wf.readframes(n), dtype=np.int16).astype(np.float32) / 32768
    if ch > 1:
        data = data.reshape(-1, ch).mean(axis=1)
    if sr != SR:
        idx = np.linspace(0, len(data) - 1, int(len(data) * SR / sr))
        data = np.interp(idx, np.arange(len(data)), data)
    return data

def write_wav(path, data):
    data = np.clip(data, -1, 1)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes((data * 32767).astype(np.int16).tobytes())

def music_track(duration, red_ranges, knock_times):
    t = np.arange(int(duration * SR)) / SR
    out = np.zeros_like(t)
    # dark minor pad: Am - F - C - G roots, slow chord change every 4s
    roots = [110.0, 87.31, 130.81, 98.0]
    for i, root in enumerate(roots * int(duration // 16 + 1)):
        start = i * 4.0
        if start >= duration: break
        seg = (t >= start) & (t < start + 4.4)
        env = np.minimum(1, (t[seg] - start) / 0.8) * np.minimum(1, (start + 4.4 - t[seg]) / 0.8)
        for mult, amp in ((1, 0.16), (1.5, 0.07), (2, 0.05), (2.52, 0.03)):
            out[seg] += amp * env * np.sin(2 * np.pi * root * mult * t[seg])
    # sparse pluck melody (A minor pentatonic-ish)
    notes = [440, 523.25, 659.25, 523.25, 392, 440, 329.63, 440]
    rng = np.random.default_rng(3)
    tt = 1.2
    while tt < duration - 1:
        f = notes[rng.integers(0, len(notes))]
        seg = (t >= tt) & (t < tt + 0.9)
        out[seg] += 0.10 * np.exp(-(t[seg] - tt) * 5) * np.sin(2 * np.pi * f * (t[seg] - tt))
        tt += float(rng.uniform(1.4, 2.6))
    # heartbeat + low drone during red-light scenes
    for a, b in red_ranges:
        seg = (t >= a) & (t < b)
        out[seg] += 0.10 * np.sin(2 * np.pi * 55 * t[seg])
        bt = a + 0.3
        while bt < b:
            for off, amp in ((0, 0.5), (0.22, 0.35)):
                s2 = (t >= bt + off) & (t < bt + off + 0.16)
                out[s2] += amp * np.exp(-(t[s2] - bt - off) * 28) * np.sin(2 * np.pi * 58 * (t[s2] - bt - off))
            bt += 0.95
    # knocks
    for kt in knock_times:
        for off in (0, 0.45, 0.9):
            seg = (t >= kt + off) & (t < kt + off + 0.12)
            noise = rng.standard_normal(seg.sum())
            out[seg] += 0.55 * np.exp(-(t[seg] - kt - off) * 45) * (0.6 * np.sin(2 * np.pi * 95 * (t[seg] - kt - off)) + 0.25 * noise)
    fade = np.minimum(1, np.minimum(t / 0.6, (duration - t) / 1.2))
    return out * fade * 0.8

# ---------------------------------------------------------------------- main
def main():
    board = json.loads((ROOT / "storyboard.json").read_text())
    cast = board["cast"]
    work = ROOT / "work"; work.mkdir(exist_ok=True)
    (ROOT / "output").mkdir(exist_ok=True)
    PAUSE, SCENE_PAD = 0.26, 0.35

    # 1) voice lines + timeline
    timeline, cursor, tts_ok = [], 0.0, 0
    voice_parts = []
    for si, scene in enumerate(board["scenes"]):
        scene_start = cursor
        for li, line in enumerate(scene["lines"]):
            spk = line["speaker"]
            voice = SPEAKER_VOICE.get(spk) or cast[spk]["voice"]
            wav = work / f"line_{si}_{li}.wav"
            if tts_line(line["text"], voice, wav):
                audio = read_wav(wav); tts_ok += 1
            else:  # silent fallback timed by reading speed
                audio = np.zeros(int(SR * max(1.6, len(line["text"]) / 14)))
            dur = len(audio) / SR
            timeline.append({"scene": si, "speaker": spk, "text": line["text"],
                             "start": cursor, "end": cursor + dur})
            voice_parts.append((cursor, audio))
            cursor += dur + PAUSE
        cursor += SCENE_PAD
        scene["start"], scene["end"] = scene_start, cursor
    total = cursor + 0.4
    print(f"lines={len(timeline)} tts_ok={tts_ok} total={total:.1f}s")

    # 2) audio mix
    voice = np.zeros(int(total * SR) + SR)
    for start, audio in voice_parts:
        i = int(start * SR)
        voice[i:i + len(audio)] += audio
    red_ranges = [(s["start"], s["end"]) for s in board["scenes"] if s["lights"] == "red"]
    knock = [l["start"] + 0.2 for l in timeline if "knocking" in l["text"]]
    music = music_track(total, red_ranges, knock)
    n = min(len(voice), len(music))
    mixdown = voice[:n] * 0.95 + music[:n] * 0.55
    mixdown = np.tanh(mixdown * 2.1) * 0.94
    write_wav(work / "mix.wav", mixdown)

    # 3) frames -> ffmpeg
    out_mp4 = ROOT / "output" / "in-this-town-ep1.mp4"
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-i", str(work / "mix.wav"),
         "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(out_mp4)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    cast_names = [cast[c]["name"] for c in ("leo", "maya", "finn")]
    bg_cache = {}
    n_frames = int(total * FPS)
    for fi in range(n_frames):
        t = fi / FPS
        scene = next((s for s in board["scenes"] if s["start"] <= t < s["end"]), board["scenes"][-1])
        si = board["scenes"].index(scene)
        line = next((l for l in timeline if l["start"] <= t < l["end"] + PAUSE), None)
        key = (scene["location"], scene["sky"], scene["lights"], round(t * 2) / 2)
        if key not in bg_cache:
            if len(bg_cache) > 24: bg_cache.clear()
            bg_cache[key] = background(scene["location"], scene["sky"], scene["lights"], t)
        img = bg_cache[key].copy()
        # scene fade-in
        fade = clamp((t - scene["start"]) / 0.35)
        ground_y = 1560
        heads = {}
        for member in scene["cast"]:
            cid = member["id"]
            prog = clamp((t - scene["start"]) / max(0.1, scene["end"] - scene["start"]))
            x = lerp(member["x"], member.get("walk_to", member["x"]), prog) * W
            speaking = bool(line and line["speaker"] == cid)
            heads[cid] = avatar(img, cast[cid], x, ground_y, member.get("scale", 1.0),
                                member.get("action", "idle"), t,
                                face=member.get("face", "normal"), speaking=speaking)
            member["_x"] = x
        if line and line["speaker"] in heads:
            member = next(m for m in scene["cast"] if m["id"] == line["speaker"])
            bubble(img, member["_x"], heads[line["speaker"]], line["text"])
        if fade < 1:
            img = Image.blend(Image.new("RGB", (W, H), (0, 0, 0)), img, fade)
        ui_overlay(img, board["title"], board["episode"], cast_names, si, len(board["scenes"]))
        if line:
            caption_bar(img, line["speaker"], line["text"], cast)
        ff.stdin.write(np.asarray(img, dtype=np.uint8).tobytes())
        if fi % 240 == 0:
            print(f"frame {fi}/{n_frames}")
    ff.stdin.close(); ff.wait()
    print("wrote", out_mp4)

if __name__ == "__main__":
    main()
