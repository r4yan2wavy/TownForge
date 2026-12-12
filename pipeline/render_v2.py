#!/usr/bin/env python3
"""In This Town Ep.1 v2 — reference style, TRUE 3D.

Original software 3D renderer (numpy/Pillow): classic blocky avatar models
(rectangular head/torso/arms/legs, face decals, hair) in 3D town sets,
perspective camera close-ups with slow push-ins. One fast first-person
narrator, ALL-CAPS center captions with yellow keywords, no HUD/chat bubbles.
No ripped assets — every model is boxes/prisms defined here.
"""
import json, math, os, re, subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

import render as r

ROOT = Path(__file__).parent
W, H, FPS, SR = r.W, r.H, r.FPS, r.SR
CAP_FONT = "/usr/share/fonts/truetype/noto/NotoSans-CondensedExtraBold.ttf"
HIGHLIGHT = {"red", "never", "knock", "nine", "missing", "dollars", "fifty",
             "forty", "early", "face", "watching", "shoe", "locked", "window",
             "three", "outside", "beside", "shadow", "whispered", "wearing"}

def cfont(size):
    return ImageFont.truetype(CAP_FONT, size)

# ---------------------------------------------------------------- 3D engine
class Cam:
    def __init__(self, x=0.0, y=0.7, dist=9.0, yaw=0.0, pitch=0.04, f=1150):
        self.x, self.y, self.dist, self.yaw, self.pitch, self.f = x, y, dist, yaw, pitch, f
    def proj(self, p):
        x, y, z = p[0] - self.x, p[1] - self.y, p[2] + self.dist
        cy, sy = math.cos(self.yaw), math.sin(self.yaw)
        x, z = x * cy + z * sy, -x * sy + z * cy
        cp, sp = math.cos(self.pitch), math.sin(self.pitch)
        y, z = y * cp - z * sp, y * sp + z * cp
        if z < 0.4:
            return None
        return (W / 2 + self.f * x / z, H / 2 - self.f * y / z, z)

def rot(p, rx=0.0, ry=0.0, rz=0.0):
    x, y, z = p
    if rx:
        c, s = math.cos(rx), math.sin(rx); y, z = y * c - z * s, y * s + z * c
    if ry:
        c, s = math.cos(ry), math.sin(ry); x, z = x * c + z * s, -x * s + z * c
    if rz:
        c, s = math.cos(rz), math.sin(rz); x, y = x * c - y * s, x * s + y * c
    return (x, y, z)

LIGHT = np.array([-0.45, 0.75, -0.65]); LIGHT /= np.linalg.norm(LIGHT)
FACES = [((0, 1, 2, 3), (0, 0, -1)), ((5, 4, 7, 6), (0, 0, 1)),
         ((4, 0, 3, 7), (-1, 0, 0)), ((1, 5, 6, 2), (1, 0, 0)),
         ((3, 2, 6, 7), (0, 1, 0)), ((4, 5, 1, 0), (0, -1, 0))]

class Scene3D:
    def __init__(self, cam):
        self.cam = cam
        self.items = []  # (depth, kind, payload)
    def poly(self, pts, color, outline=(18, 16, 24), width=2, shade=True, normal=None):
        proj = [self.cam.proj(p) for p in pts]
        if any(p is None for p in proj):
            return
        if shade and normal is not None:
            n = np.array(normal, dtype=float)
            n /= (np.linalg.norm(n) or 1)
            k = 0.62 + 0.5 * max(0.0, float(n @ LIGHT))
            color = tuple(min(255, int(c * k)) for c in color)
        depth = sum(p[2] for p in proj) / len(proj)
        self.items.append((depth, "poly", ([(p[0], p[1]) for p in proj], color, outline, width)))
    def box(self, c, size, color, rx=0.0, ry=0.0, rz=0.0, pivot=None):
        sx, sy, sz = (v / 2 for v in size)
        corners = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
                   (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
        pv = pivot or (0, 0, 0)
        world = []
        for p in corners:
            q = rot((p[0] - pv[0], p[1] - pv[1], p[2] - pv[2]), rx, ry, rz)
            world.append((q[0] + pv[0] + c[0], q[1] + pv[1] + c[1], q[2] + pv[2] + c[2]))
        for idx, nrm in FACES:
            n = rot(nrm, rx, ry, rz)
            self.poly([world[i] for i in idx], color, normal=n)
    def prism_roof(self, c, size, color):
        sx, sy, sz = size[0] / 2, size[1], size[2] / 2
        a = (c[0] - sx, c[1], c[2] - sz); b = (c[0] + sx, c[1], c[2] - sz)
        d_ = (c[0] + sx, c[1], c[2] + sz); e = (c[0] - sx, c[1], c[2] + sz)
        f1 = (c[0], c[1] + sy, c[2] - sz); f2 = (c[0], c[1] + sy, c[2] + sz)
        self.poly([a, b, f1], color, normal=(0, 0.6, -0.8))
        self.poly([d_, e, f2], color, normal=(0, 0.6, 0.8))
        self.poly([b, d_, f2, f1], color, normal=(0.8, 0.6, 0))
        self.poly([e, a, f1, f2], color, normal=(-0.8, 0.6, 0))
    def quad(self, pts, color, normal=(0, 0, -1), shade=True, outline=None):
        self.poly(pts, color, outline=outline, width=2, shade=shade, normal=normal)
    def text3d(self, center, text, size, color):
        p = self.cam.proj(center)
        if p:
            self.items.append((p[2] - 0.01, "text", (p[0], p[1], text, int(size * self.cam.f / p[2] / 10), color)))
    def decal(self, depth_pt, fn):
        p = self.cam.proj(depth_pt)
        if p:
            self.items.append((p[2] - 0.02, "decal", fn))
    def render(self, img):
        d = ImageDraw.Draw(img)
        for depth, kind, payload in sorted(self.items, key=lambda i: -i[0]):
            if kind == "poly":
                pts, color, outline, width = payload
                d.polygon(pts, fill=color, outline=outline, width=1)
            elif kind == "text":
                x, y, text, size, color = payload
                d.text((x, y), text, font=r.font(max(18, size)), fill=color, anchor="mm",
                       stroke_width=3, stroke_fill=(90, 15, 20))
            else:
                payload(d, self.cam)

# ------------------------------------------------------------------- avatar
def avatar3d(sc, spec, cx, cz, scale, action, expr, t, ground=-3.1):
    """Classic blocky proportions, facing camera (-z). Height ~5*scale."""
    s = scale
    bob = math.sin(t * 3.0) * 0.05 * s
    arm_l = arm_r = 0.10          # rz raise (rad), outward
    swing_l = swing_r = 0.0       # rx swing
    leg_l = leg_r = 0.0
    jump = 0.0
    if action == "run":
        ph = math.sin(t * 13)
        bob = abs(math.cos(t * 13)) * 0.16 * s
        swing_l, swing_r = 0.95 * ph, -0.95 * ph
        leg_l, leg_r = -0.8 * ph, 0.8 * ph
    elif action == "wave":
        arm_r = 2.7 + math.sin(t * 10) * 0.45
    elif action == "point":
        swing_r = -1.5
    elif action == "jump":
        jump = abs(math.sin(t * 5.2)) * 0.8 * s
        arm_l = arm_r = 2.5; leg_l, leg_r = 0.4, -0.4
    elif action == "scared":
        arm_l = arm_r = 1.05 + math.sin(t * 22) * 0.12
        bob = math.sin(t * 26) * 0.035 * s
    base = ground + bob + jump
    leg_h, torso_h, head = 1.45 * s, 1.65 * s, 1.08 * s
    hip = base + leg_h
    shoulder = hip + torso_h
    skin, shirt, pants = tuple(spec["skin"]), tuple(spec["shirt"]), tuple(spec["pants"])
    hair = tuple(spec["hair"]); style = spec.get("hair_style", "cap")
    # shadow blob
    sc.quad([(cx - 0.85 * s, ground + 0.02, cz - 0.4 * s), (cx + 0.85 * s, ground + 0.02, cz - 0.4 * s),
             (cx + 0.85 * s, ground + 0.02, cz + 0.55 * s), (cx - 0.85 * s, ground + 0.02, cz + 0.55 * s)],
            (28, 28, 34), normal=(0, 1, 0), shade=False)
    if style == "long":
        sc.box((cx, shoulder + head * 0.1, cz + 0.34 * s), (1.25 * s, 2.5 * s, 0.34 * s), hair)
    # legs (pivot at hip)
    for side, swing in ((-1, leg_l), (1, leg_r)):
        sc.box((cx + side * 0.30 * s, hip - leg_h / 2, cz), (0.56 * s, leg_h, 0.62 * s), pants,
               rx=swing, pivot=(0, leg_h / 2, 0))
        # shoe
        sc.box((cx + side * 0.30 * s, base + 0.09 * s, cz - 0.08 * s), (0.58 * s, 0.18 * s, 0.8 * s),
               (245, 245, 245) if spec['name'] != '???' else (18, 18, 24), rx=swing, pivot=(0, leg_h - 0.09 * s, 0.08 * s))
    # torso
    sc.box((cx, hip + torso_h / 2, cz), (1.5 * s, torso_h, 0.78 * s), shirt)
    # arms (pivot at shoulder)
    for side, raise_, swing in ((-1, arm_l, swing_l), (1, arm_r, swing_r)):
        sc.box((cx + side * 1.02 * s, shoulder - 0.72 * s, cz), (0.5 * s, 1.5 * s, 0.56 * s), shirt,
               rx=swing, rz=side * raise_, pivot=(-side * 0.0, 0.72 * s, 0))
    # head
    head_cy = shoulder + head / 2 + 0.06 * s
    sc.box((cx, head_cy, cz), (head, head, head * 0.95), skin)
    if style == "cap":
        sc.box((cx, head_cy + head * 0.42, cz + 0.05 * s), (head * 1.08, head * 0.34, head * 1.02), hair)
        sc.box((cx, head_cy + head * 0.30, cz - head * 0.62), (head * 1.08, head * 0.10, head * 0.42), hair)
        # spiky top
        for dx in (-0.32, 0, 0.32):
            sc.box((cx + dx * s, head_cy + head * 0.66, cz), (0.3 * s, 0.34 * s, 0.5 * s), hair, rz=dx)
    elif style == "long":
        sc.box((cx, head_cy + head * 0.40, cz + 0.06 * s), (head * 1.1, head * 0.38, head * 1.04), hair)
        for side in (-1, 1):
            sc.box((cx + side * head * 0.56, head_cy - head * 0.25, cz - 0.1 * s),
                   (0.24 * s, 1.15 * s, 0.6 * s), hair)
    elif style == "hood":
        sc.box((cx, head_cy + head * 0.30, cz + 0.16 * s), (head * 1.22, head * 0.72, head * 1.1), hair)
        for side in (-1, 1):
            sc.box((cx + side * head * 0.58, head_cy - head * 0.2, cz), (0.26 * s, 1.3 * s, 0.9 * s), hair)
    if style == "bald":
        for side in (-1, 1):
            sc.box((cx + side * head * 0.54, head_cy + head * 0.18, cz), (0.18 * s, 0.55 * s, 0.8 * s), hair)
    if expr == "none":
        return
    fz = cz - head * 0.475 - 0.015
    def draw_face(d, cam, cx=cx, head_cy=head_cy, s=s, fz=fz, expr=expr):
        def P(x, y):
            p = cam.proj((x, y, fz)); return (p[0], p[1]) if p else (0, 0)
        p0 = cam.proj((cx, head_cy, fz))
        u = cam.f / p0[2] * s  # px per avatar unit
        ey = head_cy + 0.08 * s
        for side in (-1, 1):
            ex = cx + side * 0.24 * s
            c = P(ex, ey)
            if expr in ("shocked", "worried"):
                d.ellipse([c[0] - 0.10 * u, c[1] - 0.14 * u, c[0] + 0.10 * u, c[1] + 0.14 * u],
                          fill=(255, 255, 255), outline=(0, 0, 0), width=max(2, int(0.03 * u)))
                d.ellipse([c[0] - 0.04 * u, c[1] - 0.04 * u, c[0] + 0.04 * u, c[1] + 0.06 * u], fill=(0, 0, 0))
                d.line([P(ex - 0.14 * s, ey + 0.26 * s), P(ex + 0.14 * s, ey + 0.32 * s)],
                       fill=(0, 0, 0), width=max(3, int(0.05 * u)))
            elif expr == "smug":
                d.arc([c[0] - 0.12 * u, c[1] - 0.10 * u, c[0] + 0.12 * u, c[1] + 0.10 * u],
                      200, 340, fill=(0, 0, 0), width=max(3, int(0.05 * u)))
            else:
                d.ellipse([c[0] - 0.055 * u, c[1] - 0.10 * u, c[0] + 0.055 * u, c[1] + 0.10 * u], fill=(15, 15, 15))
        my = head_cy - 0.28 * s
        c = P(cx, my)
        if expr == "shocked":
            d.ellipse([c[0] - 0.14 * u, c[1] - 0.10 * u, c[0] + 0.14 * u, c[1] + 0.22 * u],
                      fill=(90, 25, 25), outline=(0, 0, 0), width=max(2, int(0.03 * u)))
        elif expr == "worried":
            pts = [P(cx - 0.26 * s + i * 0.065 * s, my + math.sin(i * 1.6) * 0.05 * s) for i in range(9)]
            d.line(pts, fill=(0, 0, 0), width=max(3, int(0.05 * u)))
        elif expr == "smug":
            d.arc([c[0] - 0.24 * u, c[1] - 0.22 * u, c[0] + 0.30 * u, c[1] + 0.16 * u],
                  10, 120, fill=(0, 0, 0), width=max(3, int(0.05 * u)))
        elif expr == "grimace":
            d.rounded_rectangle([c[0] - 0.25 * u, c[1] - 0.09 * u, c[0] + 0.25 * u, c[1] + 0.13 * u],
                                0.04 * u, fill=(255, 255, 255), outline=(0, 0, 0), width=max(2, int(0.03 * u)))
            for i in range(-2, 3):
                d.line([c[0] + i * 0.10 * u, c[1] - 0.09 * u, c[0] + i * 0.10 * u, c[1] + 0.13 * u],
                       fill=(0, 0, 0), width=max(2, int(0.02 * u)))
        else:
            d.arc([c[0] - 0.24 * u, c[1] - 0.18 * u, c[0] + 0.24 * u, c[1] + 0.18 * u],
                  15, 165, fill=(0, 0, 0), width=max(3, int(0.05 * u)))
    sc.decal((cx, head_cy, fz), draw_face)

# ---------------------------------------------------------------------- sets
SKIES = {"day": ((70, 165, 255), (185, 230, 255)), "afternoon": ((95, 160, 245), (255, 215, 165)),
         "sunset": ((65, 55, 140), (255, 135, 75)), "night": ((6, 9, 38), (30, 38, 85))}
_sky_cache = {}
def sky_img(sky):
    if sky not in _sky_cache:
        top, bot = SKIES[sky]
        arr = np.zeros((H, W, 3), dtype=np.uint8)
        for y in range(H):
            arr[y, :, :] = r.mix(top, bot, y / H)
        img = Image.fromarray(arr)
        d = ImageDraw.Draw(img, "RGBA")
        if sky == "night":
            rng = np.random.default_rng(7)
            for _ in range(160):
                x, y = rng.integers(0, W), rng.integers(0, 850)
                d.ellipse([x, y, x + 4, y + 4], fill=(255, 255, 255, 210))
            d.ellipse([790, 150, 905, 265], fill=(242, 242, 222))
            d.ellipse([755, 135, 870, 250], fill=SKIES["night"][0] + (255,))
        else:
            d.ellipse([800, 130, 950, 280], fill=(255, 232, 105))
            for cx, cy in ((200, 230), (560, 170)):
                for dx, dy, rad in ((0, 0, 78), (80, 12, 60), (-80, 14, 55)):
                    d.ellipse([cx + dx - rad, cy + dy - rad * 0.55, cx + dx + rad, cy + dy + rad * 0.55],
                              fill=(255, 255, 255, 238))
        _sky_cache[sky] = img
    return _sky_cache[sky].copy()

def house3d(sc, x, z, body, roof, lit):
    sc.box((x, -1.1, z), (3.6, 4.0, 3.2), body)
    sc.prism_roof((x, 0.9, z), (4.1, 1.7, 3.7), roof)
    sc.box((x, -2.15, z - 1.62), (0.95, 1.9, 0.1), (115, 72, 42))
    for dx in (-1.05, 1.05):
        c = (255, 222, 125) if lit else (165, 220, 250)
        sc.box((x + dx, -0.55, z - 1.62), (0.85, 1.0, 0.1), c)
        sc.box((x + dx, -0.55, z - 1.68), (0.09, 1.0, 0.05), (60, 45, 35))
        sc.box((x + dx, -0.55, z - 1.68), (0.85, 0.09, 0.05), (60, 45, 35))

def streetlight3d(sc, x, z, mode):
    sc.box((x, -0.9, z), (0.16, 4.6, 0.16), (45, 48, 60))
    sc.box((x + 0.55, 1.42, z), (1.25, 0.14, 0.14), (45, 48, 60))
    lamp = {"off": (205, 210, 220), "white": (255, 250, 215), "red": (255, 38, 38)}[mode]
    sc.box((x + 1.15, 1.28, z), (0.55, 0.3, 0.4), lamp)

def tree3d(sc, x, z, s, night):
    sc.box((x, -2.0, z), (0.42 * s, 2.4 * s, 0.42 * s), (105, 68, 42))
    leaf = (38, 165, 72) if not night else (24, 95, 55)
    sc.box((x, -0.1 * s, z), (2.3 * s, 2.1 * s, 2.3 * s), leaf, ry=0.4)
    sc.box((x + 0.7 * s, 0.75 * s, z), (1.6 * s, 1.5 * s, 1.6 * s), leaf, ry=-0.3)
    sc.box((x - 0.75 * s, 0.6 * s, z + 0.3), (1.4 * s, 1.4 * s, 1.4 * s), leaf, ry=0.9)

def build_set(sc, location, sky, lights):
    night = sky in ("night", "sunset")
    G = -3.1
    if location == "interior":
        wall = (96, 72, 110) if lights != "red" else (78, 50, 82)
        sc.box((0, 4.5, 4.6), (19, 17, 0.4), wall)
        sc.box((-7.6, 4.5, 0.5), (0.4, 17, 8.5), r.mix(wall, (0, 0, 0), 0.22))
        sc.box((0, G - 0.15, 0.8), (17, 0.3, 9.5), (118, 82, 56))
        for i in range(-4, 5):
            sc.box((i * 1.9, G + 0.01, 0.8), (0.08, 0.03, 9.5), (90, 60, 40))
        # door (left)
        sc.box((-3.4, -0.55, 4.32), (2.1, 5.1, 0.22), (128, 84, 48))
        sc.box((-3.4, 0.35, 4.18), (1.55, 2.2, 0.1), (105, 66, 38))
        sc.box((-2.62, -0.75, 4.12), (0.22, 0.22, 0.22), (235, 195, 85))
        # window (right) with red/white glow pane
        pane = (150, 18, 28) if lights == "red" else (35, 48, 105)
        sc.box((3.6, 1.15, 4.34), (2.7, 3.4, 0.16), pane)
        sc.box((3.6, 1.15, 4.22), (0.14, 3.4, 0.1), (45, 32, 24))
        sc.box((3.6, 1.15, 4.22), (2.7, 0.14, 0.1), (45, 32, 24))
        sc.box((3.6, 2.92, 4.2), (3.0, 0.22, 0.2), (45, 32, 24))
        sc.box((3.6, -0.62, 4.2), (3.0, 0.22, 0.2), (45, 32, 24))
        if lights == "red":
            sc.box((4.35, 2.0, 4.24), (0.62, 0.62, 0.08), (255, 70, 70))
        # rug + couch hint
        sc.box((0.4, G + 0.03, 1.6), (5.6, 0.06, 3.2), (120, 52, 72))
        sc.box((5.6, -2.15, 3.4), (3.2, 1.5, 1.4), (40, 130, 140))
        sc.box((5.6, -1.15, 3.95), (3.2, 1.5, 0.45), (34, 112, 122))
        return
    # outdoor ground
    ground_c = {"street": (88, 150, 82), "store": (128, 132, 142), "park": (66, 172, 82)}[location]
    if night:
        ground_c = r.mix(ground_c, (10, 16, 40), 0.45)
    sc.box((0, G - 0.2, 3.5), (30, 0.4, 17), ground_c)
    if location == "street":
        sc.box((0, G + 0.02, -1.6), (30, 0.08, 4.6), (62, 64, 76))       # road
        sc.box((0, G + 0.05, 0.95), (30, 0.1, 0.85), (158, 160, 168))    # sidewalk
        for i in range(-4, 5):
            sc.box((i * 3.2, G + 0.08, -1.6), (1.5, 0.05, 0.3), (255, 222, 95))
        house3d(sc, -5.2, 5.6, (248, 222, 182), (195, 70, 60), night)
        house3d(sc, 0.1, 6.4, (198, 226, 248), (70, 92, 165), night)
        house3d(sc, 5.4, 5.6, (252, 206, 218), (135, 72, 155), night)
        streetlight3d(sc, -3.6, 1.4, lights)
        streetlight3d(sc, 3.9, 1.4, lights)
        tree3d(sc, -7.6, 3.4, 1.0, night); tree3d(sc, 7.8, 3.6, 1.1, night)
    elif location == "store":
        sc.box((0, -0.35, 5.2), (11.5, 5.6, 3.4), (244, 238, 224))
        sc.box((0, 1.95, 3.42), (11.5, 1.25, 0.25), (222, 58, 58))
        sc.text3d((0, 1.95, 3.25), "FINN'S STORE", 11, (255, 255, 255))
        sc.box((0, 1.05, 2.95), (10.6, 0.16, 1.5), (255, 150, 60), rx=0.42)  # awning
        for x in (-3.7, 0.0, 3.7):
            sc.box((x, -0.95, 3.44), (2.7, 2.5, 0.14), (255, 224, 145) if night else (175, 224, 248))
            for j, c in enumerate([(255, 90, 90), (90, 205, 125), (95, 145, 255)]):
                sc.box((x - 0.75 + j * 0.75, -1.45, 3.34), (0.55, 0.95, 0.12), c)
        sc.box((0, -2.0, 3.4), (1.5, 2.3, 0.18), (115, 72, 42))
        streetlight3d(sc, -6.4, 1.2, lights)
        tree3d(sc, 7.4, 3.2, 1.05, night)
    elif location == "park":
        sc.box((0, -0.9, 7.2), (7.6, 4.4, 3.0), (218, 182, 152))          # school
        sc.prism_roof((0, 1.3, 7.2), (8.2, 1.6, 3.5), (152, 72, 62))
        sc.text3d((0, 0.55, 5.62), "SCHOOL", 9, (95, 52, 42))
        for x in (-2.6, -0.9, 0.9, 2.6):
            sc.box((x, -1.15, 5.66), (1.05, 1.25, 0.12), (255, 224, 145) if night else (175, 224, 248))
        sc.box((0.6, G + 0.04, 0.6), (2.4, 0.08, 9.5), (216, 194, 152))   # path
        tree3d(sc, -5.4, 3.0, 1.25, night); tree3d(sc, 5.8, 3.4, 1.35, night)
        tree3d(sc, -7.8, 0.8, 0.95, night); tree3d(sc, 8.0, 0.6, 0.9, night)
        sc.box((-3.4, -2.55, 1.8), (2.6, 0.18, 0.8), (140, 95, 58))       # bench
        sc.box((-3.4, -2.05, 2.15), (2.6, 0.9, 0.16), (140, 95, 58))
        streetlight3d(sc, -2.9, 1.6, lights)
        streetlight3d(sc, 4.4, 1.6, lights)

def prop3d(sc, kind, t):
    if kind == "clock":
        cx, cy, cz, rad = 3.1, 1.7, 1.2, 1.25
        pts = [(cx + math.sin(a) * rad, cy + math.cos(a) * rad, cz)
               for a in [i * math.pi / 10 for i in range(20)]]
        sc.poly(pts, (255, 250, 235), outline=(15, 15, 20), width=5, shade=False)
        rim = [(cx + math.sin(a) * rad * 1.09, cy + math.cos(a) * rad * 1.09, cz + 0.06)
               for a in [i * math.pi / 10 for i in range(20)]]
        sc.poly(rim, (220, 45, 55), outline=(15, 15, 20), width=4, shade=False)
        def hand(ang, ln, col, wdt):
            sc.decal((cx, cy, cz - 0.05), lambda d, cam, ang=ang, ln=ln, col=col, wdt=wdt:
                     d.line([cam.proj((cx, cy, cz - 0.05))[:2],
                             cam.proj((cx + math.sin(ang) * rad * ln, cy + math.cos(ang) * rad * ln, cz - 0.05))[:2]],
                            fill=col, width=wdt))
        hand(8.83 / 12 * 2 * math.pi, 0.5, (10, 10, 10), 15)
        hand(50 / 60 * 2 * math.pi, 0.78, (220, 30, 40), 10)
    elif kind == "shoe":
        x, z = -2.7, -1.7
        sc.box((x, -2.82, z), (1.7, 0.22, 0.72), (250, 250, 250))
        sc.box((x - 0.45, -2.42, z), (0.75, 0.62, 0.66), (255, 82, 172))
        sc.box((x + 0.38, -2.58, z), (0.95, 0.34, 0.66), (255, 82, 172), rz=-0.1)
        for i in range(3):
            sc.box((x - 0.05 + i * 0.3, -2.28 + i * 0.02, z - 0.36), (0.34, 0.09, 0.06), (255, 255, 255), rz=0.5)
    elif kind == "knock":
        for i, rad in enumerate((0.55, 0.95, 1.35)):
            pts = [(-3.4 + math.sin(a) * rad, -0.55 + math.cos(a) * rad, 4.05)
                   for a in [j * math.pi / 8 for j in range(16)]]
            sc.poly(pts, (255, 222, 95), outline=None, shade=False)

# ------------------------------------------------------------------ captions
def chunks_of(text):
    words = text.split()
    chunks, i = [], 0
    while i < len(words):
        n = 3 if len(words) - i != 4 else 2
        chunks.append(words[i:i + n]); i += n
    return chunks

def draw_caption(img, chunk):
    d = ImageDraw.Draw(img, "RGBA")
    disp = [w.strip(",").upper() for w in chunk]
    key = next((w for w in chunk if re.sub(r"[^a-z']", "", w.lower()) in HIGHLIGHT), None)
    if key is None:
        key = max(chunk, key=lambda w: len(re.sub(r"[^a-z]", "", w.lower())))
    size = 104
    while size > 54:
        f = cfont(size)
        total = sum(d.textlength(w, font=f) for w in disp) + 26 * (len(disp) - 1)
        if total <= W - 90:
            break
        size -= 6
    f = cfont(size)
    widths = [d.textlength(w, font=f) for w in disp]
    total = sum(widths) + 26 * (len(disp) - 1)
    x = (W - total) / 2
    y = H * 0.635
    for w, wd, raw in zip(disp, widths, chunk):
        col = (255, 214, 40) if raw == key else (255, 255, 255)
        d.text((x, y), w, font=f, fill=col, anchor="lm", stroke_width=11, stroke_fill=(0, 0, 0))
        x += wd + 26

# --------------------------------------------------------------------- audio
def synth(text, out_wav, length_scale):
    model = Path(os.environ.get("PIPER_VOICE_DIR", "/tmp/pipervoices")) / "en_US-joe-medium.onnx"
    piper = os.environ.get("PIPER_BIN", "/tmp/ttsvenv/bin/piper")
    if out_wav.exists() and os.environ.get("REUSE_SEG_WAVS"):
        return r.read_wav(out_wav)
    p = subprocess.run([piper, "-m", str(model), "--length-scale", f"{length_scale:.3f}",
                        "--sentence-silence", "0.05", "-f", str(out_wav)],
                       input=text.encode(), capture_output=True)
    if p.returncode != 0 or not out_wav.exists():
        raise RuntimeError(f"piper failed: {p.stderr.decode()[:300]}")
    return r.read_wav(out_wav)

def whisperize(audio):
    k = 24
    sm = np.convolve(audio, np.ones(k) / k, mode="same")
    return (audio * 0.25 + sm * 0.75) * 0.62

def main():
    board = json.loads((ROOT / "storyboard_v2.json").read_text())
    cast = json.loads((ROOT / "storyboard.json").read_text())["cast"]
    segs = board["segments"]
    words = sum(len(s["text"].split()) for s in segs)
    work = ROOT / "work_v2"; work.mkdir(exist_ok=True)
    (ROOT / "output").mkdir(exist_ok=True)
    PAUSE = 0.07

    scale = 0.699
    for attempt in range(3):
        audios = [synth(s["text"], work / f"seg_{i}.wav", scale) for i, s in enumerate(segs)]
        total = sum(len(a) for a in audios) / SR + PAUSE * len(segs) + 0.6
        print(f"attempt {attempt} scale={scale:.3f} total={total:.1f}s words={words}", flush=True)
        if 45 <= total <= 52:
            break
        scale *= 47.5 / (total - 0.6)
    audios[-1] = whisperize(audios[-1])

    cursor = 0.15
    for s, a in zip(segs, audios):
        s["start"], s["end"] = cursor, cursor + len(a) / SR
        cursor = s["end"] + PAUSE
    total = cursor + 0.45

    voice = np.zeros(int(total * SR) + SR)
    for s, a in zip(segs, audios):
        i = int(s["start"] * SR)
        voice[i:i + len(a)] += a
    red = [(s["start"], s["end"]) for s in segs if s["lights"] == "red"]
    music = r.music_track(total, red, [segs[9]["start"] + 0.25])
    n = min(len(voice), len(music))
    mixdown = np.tanh((voice[:n] * 0.98 + music[:n] * 0.34) * 2.0) * 0.94
    r.write_wav(work / "mix.wav", mixdown)

    cap_events = []
    for s in segs:
        chs = chunks_of(s["text"])
        weights = [sum(len(w) for w in c) + 2 for c in chs]
        span = s["end"] - s["start"]
        t0 = s["start"]
        for c, wt in zip(chs, weights):
            dur = span * wt / sum(weights)
            cap_events.append((t0, t0 + dur, c))
            t0 += dur

    out_mp4 = ROOT / "output" / "in-this-town-ep1-v2.mp4"
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-i", str(work / "mix.wav"),
         "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(out_mp4)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    n_frames = int(total * FPS)
    for fi in range(n_frames):
        t = fi / FPS
        seg = next((s for s in segs if s["start"] - PAUSE <= t < s["end"] + PAUSE), segs[-1])
        si = segs.index(seg)
        prog = r.clamp((t - seg["start"]) / max(0.1, seg["end"] - seg["start"]))
        dist = (10.6 / seg.get("zoom", 1.2)) * (1 - 0.09 * prog)
        cam = Cam(x=math.sin(si * 1.7) * 0.35 + (prog - 0.5) * 0.5, y=0.75,
                  dist=dist, yaw=math.sin(si * 2.3) * 0.055, pitch=0.045)
        img = sky_img(seg["sky"])
        sc = Scene3D(cam)
        build_set(sc, seg["location"], seg["sky"], seg["lights"])
        if seg.get("prop"):
            prop3d(sc, seg["prop"], t)
        for m in seg["cast"]:
            cx = (m["x"] - 0.5) * 7.6
            cz = 0.4 if m["id"] != "shadow" else 1.1
            avatar3d(sc, cast[m["id"]], cx, cz, m["scale"] * 0.66,
                     m.get("action", "idle"), m.get("expr", "normal"), t)
        sc.render(img)
        if seg["lights"] == "red":
            glow = Image.new("RGBA", (W, H), (255, 28, 28, 34))
            img = Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB")
        img = ImageEnhance.Color(img).enhance(1.32)
        img = ImageEnhance.Contrast(img).enhance(1.07)
        img = ImageEnhance.Sharpness(img).enhance(1.4)
        cap = next((c for a, b, c in cap_events if a <= t < b), None)
        if cap:
            draw_caption(img, cap)
        ff.stdin.write(np.asarray(img, dtype=np.uint8).tobytes())
        if fi % 240 == 0:
            print(f"frame {fi}/{n_frames}", flush=True)
    ff.stdin.close(); ff.wait()
    print(f"wrote {out_mp4} duration={total:.1f}s words={words}", flush=True)

if __name__ == "__main__":
    main()
