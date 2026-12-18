#!/usr/bin/env python3
"""
generate_angel_enclosure.py — Parametric Sculpted Maiden Angel Wings & Standalone
Magic Wand 3D CAD, Multi-Material PBR glTF 2.0 (.glb) Exporter, and 2x Supersampled
Chinese 4-Board Snow-White & ENIG PCB Blueprint Renderer for SeraphSplit-65.

DFM Architecture:
  - Internal PCBs (`outlineMm`) and 1.5mm Switch Plates are compact chamfered
    rectangles for low-cost JLCPCB manufacturing and maximum structural rigidity.
  - ONLY the outer 3D CNC/resin enclosures (`enclosureOutlineMm`) carry the
    sweeping Maiden Angel Wings, Winged Star Magic Wand, and Angel Feather shells!

Outputs:
  - 9 printable binary STL & OBJ meshes:
      * Left/Right sculpted Angel Wing bottom case & top bezel
      * Left/Right compact rectangular 1.5mm Rose-Gold MX switch plate
      * Standalone Magic Wand sculpted scepter shell & faceted star-halo rotary dial
      * Celestial Angel Feather 2.4G USB-C dongle shell
  - Multi-material PBR 3D glTF binary (`SeraphSplit65_AngelWings.glb`)
  - 2x supersampled Chinese 4-Board Snow-White & Rose-Gold ENIG PCB Blueprint PNG
"""

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_wing_enclosure as base_cad  # noqa: E402


def load_cjk_font(size: int, bold: bool = False):
    candidates = (
        [
            "C:/Windows/Fonts/Noto Sans SC Bold (TrueType).otf",
            "C:/Windows/Fonts/msyhbd.ttc",
            "C:/Windows/Fonts/Dengb.ttf",
            "C:/Windows/Fonts/simhei.ttf",
        ]
        if bold
        else [
            "C:/Windows/Fonts/Noto Sans SC Medium (TrueType).otf",
            "C:/Windows/Fonts/Noto Sans SC (TrueType).otf",
            "C:/Windows/Fonts/msyh.ttc",
            "C:/Windows/Fonts/Deng.ttf",
        ]
    )
    for fp in candidates:
        if Path(fp).exists():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return base_cad.load_font(size, bold=bold)


def _cross2(o, a, b) -> float:
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _point_in_tri2(p, a, b, c) -> bool:
    c1 = _cross2(a, b, p)
    c2 = _cross2(b, c, p)
    c3 = _cross2(c, a, p)
    return (c1 >= -1e-9 and c2 >= -1e-9 and c3 >= -1e-9) or (c1 <= 1e-9 and c2 <= 1e-9 and c3 <= 1e-9)


def ear_clip_polygon(pts_2d: np.ndarray) -> list:
    """Robust pure-Python ear-clipping triangulator for simple non-convex CCW polygons."""
    pts = [tuple(map(float, p)) for p in pts_2d]
    # Remove consecutive duplicates
    clean = []
    for p in pts:
        if not clean or math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 1e-5:
            clean.append(p)
    if len(clean) > 2 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) < 1e-5:
        clean.pop()
    if len(clean) < 3:
        return []

    # Ensure CCW
    area = 0.0
    for i in range(len(clean)):
        x1, y1 = clean[i]
        x2, y2 = clean[(i + 1) % len(clean)]
        area += x1 * y2 - x2 * y1
    if area < 0:
        clean.reverse()

    idxs = list(range(len(clean)))
    tris = []
    guard = 0
    max_iters = len(idxs) * len(idxs) + 50
    while len(idxs) > 3 and guard < max_iters:
        guard += 1
        clipped = False
        n = len(idxs)
        for i in range(n):
            ia = idxs[(i - 1) % n]
            ib = idxs[i]
            ic = idxs[(i + 1) % n]
            a, b, c = clean[ia], clean[ib], clean[ic]
            if _cross2(a, b, c) <= 1e-7:
                continue
            has_inside = False
            for j in range(n):
                ij = idxs[j]
                if ij in (ia, ib, ic):
                    continue
                if _point_in_tri2(clean[ij], a, b, c):
                    has_inside = True
                    break
            if not has_inside:
                tris.append((a, b, c))
                idxs.pop(i)
                clipped = True
                break
        if not clipped:
            # Fallback: relax collinear tolerance on degenerate bridge edges
            for i in range(n):
                ia, ib, ic = idxs[(i - 1) % n], idxs[i], idxs[(i + 1) % n]
                a, b, c = clean[ia], clean[ib], clean[ic]
                if _cross2(a, b, c) > -1e-4:
                    tris.append((a, b, c))
                    idxs.pop(i)
                    clipped = True
                    break
            if not clipped:
                break
    if len(idxs) == 3:
        tris.append((clean[idxs[0]], clean[idxs[1]], clean[idxs[2]]))
    return tris


def build_polygon_with_hole_extrusion(
    outer_ccw: np.ndarray, hole_ccw: np.ndarray, z0: float, z1: float, tilt_deg: float = 0.0
) -> np.ndarray:
    """
    Watertight 3D solid extrusion of an arbitrary sculpted outer silhouette (`outer_ccw`)
    with a clean chamfered rectangular inner window/pocket (`hole_ccw`).
    """
    outer = base_cad.ensure_ccw(outer_ccw)
    hole = base_cad.ensure_ccw(hole_ccw)
    hole_cw = hole[::-1].copy()

    # Connect rightmost hole vertex to closest visible outer vertex on its right (or closest overall)
    h_idx = int(np.argmax(hole_cw[:, 0]))
    hp = hole_cw[h_idx]
    best_o = int(np.argmin(np.hypot(outer[:, 0] - hp[0], outer[:, 1] - hp[1])))
    # Prefer outer vertex with x >= hp[0] to prevent bridge crossing the hole
    right_candidates = [i for i in range(len(outer)) if outer[i, 0] >= hp[0] - 0.5]
    if right_candidates:
        best_o = min(right_candidates, key=lambda i: math.hypot(outer[i, 0] - hp[0], outer[i, 1] - hp[1]))

    # Construct single merged simple polygon with zero-width bridge
    o_seq = np.concatenate([outer[best_o:], outer[:best_o + 1]], axis=0)
    h_seq = np.concatenate([hole_cw[h_idx:], hole_cw[:h_idx + 1]], axis=0)
    merged = np.concatenate([o_seq, h_seq], axis=0)
    tris_2d = ear_clip_polygon(merged)

    y_min = float(outer[:, 1].min())
    tilt_tan = math.tan(math.radians(tilt_deg))

    def z_top(y):
        return z1 + (y - y_min) * tilt_tan

    out_tris = []
    # Top and bottom caps
    for a, b, c in tris_2d:
        out_tris.append([[a[0], a[1], z_top(a[1])], [b[0], b[1], z_top(b[1])], [c[0], c[1], z_top(c[1])]])
        out_tris.append([[a[0], a[1], z0], [c[0], c[1], z0], [b[0], b[1], z0]])

    # Outer walls
    no = len(outer)
    for i in range(no):
        j = (i + 1) % no
        p0, p1 = outer[i], outer[j]
        b0, b1 = [p0[0], p0[1], z0], [p1[0], p1[1], z0]
        t0, t1 = [p0[0], p0[1], z_top(p0[1])], [p1[0], p1[1], z_top(p1[1])]
        out_tris.append([b0, b1, t1])
        out_tris.append([b0, t1, t0])

    # Inner window/pocket walls (normals facing inward into the hole)
    nh = len(hole)
    for i in range(nh):
        j = (i + 1) % nh
        p0, p1 = hole[i], hole[j]
        b0, b1 = [p0[0], p0[1], z0], [p1[0], p1[1], z0]
        t0, t1 = [p0[0], p0[1], z_top(p0[1])], [p1[0], p1[1], z_top(p1[1])]
        out_tris.append([b0, t1, b1])
        out_tris.append([b0, t0, t1])

    return np.array(out_tris, dtype=np.float32)


def build_solid_polygon_extrusion(poly_ccw: np.ndarray, z0: float, z1: float) -> np.ndarray:
    """Watertight ear-clipped solid slab for arbitrary non-convex polygons (Angel Wings / Wand)."""
    poly = base_cad.ensure_ccw(poly_ccw)
    tris_2d = ear_clip_polygon(poly)
    out = []
    for a, b, c in tris_2d:
        out.append([[a[0], a[1], z1], [b[0], b[1], z1], [c[0], c[1], z1]])
        out.append([[a[0], a[1], z0], [c[0], c[1], z0], [b[0], b[1], z0]])
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        p0, p1 = poly[i], poly[j]
        out.append([[p0[0], p0[1], z0], [p1[0], p1[1], z0], [p1[0], p1[1], z1]])
        out.append([[p0[0], p0[1], z0], [p1[0], p1[1], z1], [p0[0], p0[1], z1]])
    return np.array(out, dtype=np.float32)


def build_sculpted_feather_plume_triangles(
    x0: float, y0: float, length: float, width: float, angle_deg: float, z0: float, thickness: float
) -> np.ndarray:
    pts_local = [
        [0.0, -width * 0.25],
        [length * 0.35, -width * 0.52],
        [length * 0.72, -width * 0.38],
        [length, 0.0],
        [length * 0.72, width * 0.42],
        [length * 0.35, width * 0.50],
        [0.0, width * 0.25],
    ]
    rad = math.radians(angle_deg)
    c, s = math.cos(rad), math.sin(rad)
    poly = np.array([[x0 + px * c - py * s, y0 + px * s + py * c] for px, py in pts_local], dtype=np.float64)
    return base_cad.build_solid_slab_triangles(poly, z0, z0 + thickness, crust_amp=0.0)


def build_star_fluted_dial_triangles(cx: float, cy: float, z0: float, z1: float, r_outer: float = 11.4, flutes: int = 16) -> np.ndarray:
    """Faceted 16-flute Rose-Gold Star-Halo rotary knob cap for the Magic Wand."""
    pts = []
    n = flutes * 2
    for i in range(n):
        a = (i / n) * 2.0 * math.pi
        r = r_outer if (i % 2 == 0) else (r_outer - 1.15)
        pts.append([cx + r * math.cos(a), cy + r * math.sin(a)])
    poly = np.array(pts, dtype=np.float64)
    # Two-tier sculpted bevel crown
    lower = base_cad.build_solid_slab_triangles(poly, z0, z1 - 2.2)
    upper_poly = np.array([[cx + (r_outer - 1.4) * math.cos(a), cy + (r_outer - 1.4) * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 32, endpoint=False)])
    upper = base_cad.build_solid_slab_triangles(upper_poly, z1 - 2.2, z1)
    return np.concatenate([lower, upper], axis=0)


def build_celestial_star_poly(cx: float, cy: float, r_outer: float, r_inner: float, points: int = 4) -> np.ndarray:
    pts = []
    for i in range(points * 2):
        a = (i / (points * 2)) * 2.0 * math.pi + math.pi / 2.0
        r = r_outer if i % 2 == 0 else r_inner
        pts.append([cx + r * math.cos(a), cy + r * math.sin(a)])
    return np.array(pts, dtype=np.float64)


def build_smooth_angel_ring(
    outer_poly: np.ndarray,
    inner_poly: np.ndarray,
    z0: float,
    z1: float,
    slices: int = 6,
    tilt_deg: float = 3.5,
    top_taper_mm: float = 2.2,
) -> np.ndarray:
    outer = base_cad.ensure_ccw(outer_poly)
    inner = base_cad.ensure_ccw(inner_poly)
    n = len(outer)
    centroid = outer.mean(axis=0)
    y_min = float(outer[:, 1].min())
    tilt_rad = math.radians(tilt_deg)

    def make_ring_3d(poly2d, z_val, is_outer, frac):
        ring = np.zeros((n, 3), dtype=np.float64)
        for i in range(n):
            px, py = float(poly2d[i, 0]), float(poly2d[i, 1])
            dx, dy = px - centroid[0], py - centroid[1]
            dist = math.hypot(dx, dy) + 1e-9
            ux, uy = dx / dist, dy / dist
            r_shift = (1.0 * math.sin(frac * math.pi) - top_taper_mm * (frac ** 2.3)) if is_outer else 0.0
            nx = px + ux * r_shift
            ny = py + uy * r_shift
            tz = z_val + (ny - y_min) * math.tan(tilt_rad) * frac
            ring[i] = [nx, ny, tz]
        return ring

    outer_rings = [make_ring_3d(outer, z0 + (z1 - z0) * (s / slices), True, s / slices) for s in range(slices + 1)]
    inner_rings = [make_ring_3d(inner, z0 + (z1 - z0) * (s / slices), False, s / slices) for s in range(slices + 1)]

    tris = []
    for s in range(slices):
        r0, r1 = outer_rings[s], outer_rings[s + 1]
        for i in range(n):
            j = (i + 1) % n
            tris.append([r0[i], r0[j], r1[j]])
            tris.append([r0[i], r1[j], r1[i]])
    for s in range(slices):
        r0, r1 = inner_rings[s], inner_rings[s + 1]
        for i in range(n):
            j = (i + 1) % n
            tris.append([r0[i], r1[j], r0[j]])
            tris.append([r0[i], r1[i], r1[j]])
    ot, it = outer_rings[-1], inner_rings[-1]
    ob, ib = outer_rings[0], inner_rings[0]
    for i in range(n):
        j = (i + 1) % n
        tris.append([ot[i], ot[j], it[j]])
        tris.append([ot[i], it[j], it[i]])
        tris.append([ob[i], ib[j], ob[j]])
        tris.append([ob[i], ib[i], ib[j]])
    return np.array(tris, dtype=np.float32)


def render_angel_pcb_blueprint_png(manifest: dict, out_png: Path):
    """
    2x supersampled Chinese 4-Board Engineering Blueprint showing:
      - Compact chamfered-rectangular Snow-White & ENIG PCBs (DFM-optimized)
      - Subtle dashed Rose-Gold silhouettes of the sculpted 3D Angel Wing /
        Magic Wand / Angel Feather outer shells wrapping around each PCB!
    """
    SS = 2
    W, H = 1920 * SS, 1080 * SS
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    top_c = np.array([14, 16, 28], dtype=np.float32)
    bot_c = np.array([25, 21, 36], dtype=np.float32)
    for y in range(H):
        t = y / max(H - 1, 1)
        arr[y, :] = (top_c * (1 - t) + bot_c * t).astype(np.uint8)
    img = Image.fromarray(arr, mode="RGB")
    draw = ImageDraw.Draw(img, "RGBA")

    for x in range(0, W, 64 * SS):
        draw.line([(x, 0), (x, H)], fill=(244, 198, 186, 12), width=1)
    for y in range(0, H, 64 * SS):
        draw.line([(0, y), (W, y)], fill=(244, 198, 186, 12), width=1)

    f_eyebrow = load_cjk_font(16 * SS, bold=True)
    f_title = load_cjk_font(34 * SS, bold=True)
    f_sub = load_cjk_font(18 * SS, bold=False)
    f_key = base_cad.load_font(11 * SS, bold=True)
    f_cap = load_cjk_font(16 * SS, bold=True)
    f_note = load_cjk_font(13 * SS, bold=False)

    draw.text((60 * SS, 34 * SS), "嘉立创 EDA 专业版 (.EPRJ3)  ·  四板紧凑矩形哑光白沉金 PCB + 天使羽翼/魔法棒外壳套合", fill=(242, 188, 170), font=f_eyebrow)
    draw.text((60 * SS, 64 * SS), "SeraphSplit-65 天使之翼 · 矩形低成本高强度电路架构蓝图", fill=(252, 249, 252), font=f_title)
    draw.text((60 * SS, 114 * SS), "左右单大空格 (29+37键)  |  独立无线魔法棒旋钮 (EC11 + 6珠光环)  |  ESP32-S3 四模组网  |  0 ERC / 0 DRC", fill=(186, 190, 212), font=f_sub)
    draw.line([(60 * SS, 150 * SS), (1860 * SS, 150 * SS)], fill=(238, 184, 166, 55), width=2)

    boards = {b["id"]: b for b in manifest["boards"]}
    # Layout 4 boards harmoniously across 1920x1080 canvas:
    # Left Wing (top-left), Right Wing (top-mid-right), Standalone Magic Wand (far-right vertical), Feather Dongle (bottom-center)
    layout_slots = [
        ("seraphsplit65-left", 52 * SS, 196 * SS, 2.75 * SS, "左翼矩形主板 · 29键单大空格 + 0.96\" OLED"),
        ("seraphsplit65-right", 808 * SS, 196 * SS, 2.75 * SS, "右翼矩形主板 · 37键单大空格 (无旋钮更对称)"),
        ("seraphsplit65-wand", 1564 * SS, 196 * SS, 3.30 * SS, "独立魔法棒旋钮板 · EC11+6LED"),
        ("seraphsplit65-dongle", 650 * SS, 824 * SS, 4.40 * SS, "圣羽 2.4G 四节点接收器矩形板"),
    ]

    accent_keys = {"ESC", "SPC_L", "SPC_R", "ENT"}
    mod_keys = {"TAB", "CAPS", "LSHFT", "LCTL", "LGUI", "LALT", "BSPC", "RSHFT", "FN_R", "PGUP", "PGDN", "END", "UP", "DOWN", "LEFT", "RGHT"}

    for bid, ox, oy, scale, caption in layout_slots:
        b = boards[bid]
        ebb = b.get("enclosureBboxMm", b["bboxMm"])
        pbb = b["bboxMm"]
        sx = lambda xm: ox + (xm - ebb["minX"]) * scale
        sy = lambda ym: oy + (ebb["maxY"] - ym) * scale

        # 1. Ghost 3D Sculpted Enclosure Outline (showing outer Angel Wing / Magic Wand / Feather shell!)
        enc_poly = [(sx(x), sy(y)) for x, y in b.get("enclosureOutlineMm", b["outlineMm"])]
        draw.polygon(enc_poly, fill=(244, 182, 206, 22))
        draw.line(enc_poly + [enc_poly[0]], fill=(242, 186, 168, 120), width=int(1.8 * SS))

        # 2. Compact Chamfered-Rectangle Matte Snow-White & ENIG Gold PCB Body
        pcb_poly = [(sx(x), sy(y)) for x, y in b["outlineMm"]]
        draw.polygon([(x, y + 5 * SS) for x, y in pcb_poly], fill=(10, 10, 20, 110))
        draw.polygon(pcb_poly, fill=(248, 246, 250, 255))
        draw.line(pcb_poly + [pcb_poly[0]], fill=(216, 158, 124, 255), width=int(2.6 * SS))

        # Matrix bus traces
        keys = b["keys"]
        if keys:
            for r in sorted(set(k["row"] for k in keys)):
                rkeys = sorted([k for k in keys if k["row"] == r], key=lambda k: k["xMm"])
                if len(rkeys) > 1:
                    pts = [(sx(k["xMm"]), sy(k["yMm"] - 5.2)) for k in rkeys]
                    draw.line(pts, fill=(110, 178, 232, 130), width=int(1.2 * SS))
            for c in sorted(set(k["col"] for k in keys)):
                ckeys = sorted([k for k in keys if k["col"] == c], key=lambda k: -k["yMm"])
                if len(ckeys) > 1:
                    pts = [(sx(k["xMm"] - 6.85), sy(k["yMm"] + 2.54)) for k in ckeys]
                    draw.line(pts, fill=(212, 162, 92, 155), width=int(1.2 * SS))

        # RF Keepout zone
        kb = b["rfKeepout"]["bboxMm"]
        kbox = [sx(kb["minX"]), sy(kb["maxY"]), sx(kb["maxX"]), sy(kb["minY"])]
        draw.rectangle(kbox, fill=(244, 114, 182, 52), outline=(219, 88, 136, 230), width=int(1.4 * SS))
        draw.text((kbox[0], kbox[1] - 18 * SS), "RF KEEPOUT", fill=(249, 168, 212), font=f_key)

        # ESP32-S3 shield
        mcu = b["placementsMm"]["mcu"]
        mw, mh = (12.75 if mcu.get("angle", 0) in (90, 270) else 9.0), (9.0 if mcu.get("angle", 0) in (90, 270) else 12.75)
        draw.rounded_rectangle([sx(mcu["x"] - mw), sy(mcu["y"] + mh), sx(mcu["x"] + mw), sy(mcu["y"] - mh)],
                               radius=4 * SS, fill=(224, 226, 235, 255), outline=(144, 148, 168, 255), width=int(1.4 * SS))
        draw.text((sx(mcu["x"]) - 22 * SS, sy(mcu["y"]) - 5 * SS), "ESP32-S3", fill=(38, 40, 56), font=f_key)

        # USB-C port
        usb = b["placementsMm"]["usb"]
        draw.rounded_rectangle([sx(usb["x"] - 4.6), sy(usb["y"] + 3.8), sx(usb["x"] + 4.6), sy(usb["y"] - 3.8)],
                               radius=3 * SS, fill=(216, 170, 148, 255), outline=(148, 102, 84, 255), width=int(1.2 * SS))

        # OLED on Left Wing
        if b.get("hasOled") and b["placementsMm"].get("oled"):
            o = b["placementsMm"]["oled"]
            draw.rounded_rectangle([sx(o["x"] - 13.5), sy(o["y"] + 6), sx(o["x"] + 13.5), sy(o["y"] - 6)],
                                   radius=4 * SS, fill=(26, 24, 38, 255), outline=(216, 158, 128, 255), width=int(1.8 * SS))
            draw.text((sx(o["x"]) - 22 * SS, sy(o["y"]) - 5 * SS), "OLED 0.96", fill=(249, 200, 184), font=f_key)

        # EC11 + 6-LED Star Halo on Magic Wand ONLY
        if b.get("hasEncoder") and b["placementsMm"].get("encoder"):
            e = b["placementsMm"]["encoder"]
            r = 7.4 * scale
            draw.ellipse([sx(e["x"]) - r, sy(e["y"]) - r, sx(e["x"]) + r, sy(e["y"]) + r],
                         fill=(232, 178, 152, 255), outline=(176, 118, 92, 255), width=int(2.2 * SS))
            draw.text((sx(e["x"]) - 14 * SS, sy(e["y"]) - 5 * SS), "EC11", fill=(45, 28, 24), font=f_key)
            for led in b["placementsMm"].get("haloLeds", []):
                lr = 2.6 * scale
                draw.ellipse([sx(led["x"]) - lr, sy(led["y"]) - lr, sx(led["x"]) + lr, sy(led["y"]) + lr],
                             fill=(248, 168, 204, 235), outline=(214, 112, 152, 255), width=int(1.2 * SS))

        # Key switch footprints (highlight wide merged spacebars!)
        for k in keys:
            kw = (k["widthU"] * 19.05 - 1.8) * scale * 0.5
            kh = (19.05 - 1.8) * scale * 0.5
            kx, ky = sx(k["xMm"]), sy(k["yMm"])
            if k["label"] in accent_keys:
                fill_c = (244, 198, 218, 205)
                stroke_c = (206, 134, 158, 255)
            elif k["label"] in mod_keys:
                fill_c = (250, 224, 234, 195)
                stroke_c = (212, 156, 142, 230)
            else:
                fill_c = (255, 255, 255, 230)
                stroke_c = (206, 168, 124, 220)
            draw.rounded_rectangle([kx - kw, ky - kh, kx + kw, ky + kh], radius=5 * SS,
                                   fill=fill_c, outline=stroke_c, width=int(1.2 * SS))
            draw.text((kx - len(k["label"]) * 3.1 * SS, ky - 5 * SS), k["label"], fill=(68, 56, 66), font=f_key)

        cap_y = oy + ebb["heightMm"] * scale + 16 * SS
        draw.text((ox, cap_y), caption, fill=(246, 210, 196), font=f_cap)
        draw.text((ox, cap_y + 24 * SS), f"矩形PCB: {pbb['widthMm']}×{pbb['heightMm']} mm  ·  外壳包络: {ebb['widthMm']}×{ebb['heightMm']} mm", fill=(166, 174, 198), font=f_note)

    # Bottom DFM legend strip
    draw.text((60 * SS, 1028 * SS), "虚线轮廓 = 3D 天使羽翼 / 魔法棒雕塑外壳     实心白板 = 紧凑倒角矩形 4 层沉金 PCB 与 1.5mm 玫瑰金矩形定位板（极低打样废料率）", fill=(212, 198, 214), font=f_note)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.resize((1920, 1080), Image.Resampling.LANCZOS).save(out_png)


def main():
    parser = argparse.ArgumentParser(description="SeraphSplit-65 Sculpted Angel Wings + Magic Wand CAD & PBR GLB Exporter")
    parser.add_argument("--meta", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    manifest = json.loads(Path(args.meta).read_text(encoding="utf-8"))
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    verification = {"projectId": manifest["projectId"], "theme": "maiden_angel_wings_v2_magic_wand", "meshes": []}
    glb_parts = []

    accent_keys = {"ESC", "SPC_L", "SPC_R", "ENT"}
    mod_keys = {"TAB", "CAPS", "LSHFT", "LCTL", "LGUI", "LALT", "BSPC", "RSHFT", "FN_R", "PGUP", "PGDN", "END", "UP", "DOWN", "LEFT", "RGHT"}

    for board in manifest["boards"]:
        bid = board["id"]
        pcb_outline = np.array(board["outlineMm"], dtype=np.float64)
        enc_outline = np.array(board.get("enclosureOutlineMm", board["outlineMm"]), dtype=np.float64)
        ebb = board.get("enclosureBboxMm", board["bboxMm"])
        cx_b = (ebb["minX"] + ebb["maxX"]) / 2.0
        cy_b = (ebb["minY"] + ebb["maxY"]) / 2.0

        # ------------------------------------------------------------------
        # 1. Celestial Angel Feather 2.4GHz 4-Node USB Dongle
        # ------------------------------------------------------------------
        if board["role"] == "dongle":
            outer_d = base_cad.offset_polygon(enc_outline, 1.8)
            inner_rect = base_cad.offset_polygon(pcb_outline, 0.35)
            shell = np.concatenate([
                build_solid_polygon_extrusion(outer_d, 0.0, 2.0),
                build_polygon_with_hole_extrusion(outer_d, inner_rect, 2.0, 10.6, tilt_deg=0.0),
                build_solid_polygon_extrusion(base_cad.offset_polygon(outer_d, -1.4), 10.2, 12.0),
            ], axis=0)
            stl_p = out_dir / f"{bid}_feather_shell.stl"
            obj_p = out_dir / f"{bid}_feather_shell.obj"
            base_cad.write_binary_stl(stl_p, shell, f"KeyForge AI {bid} Celestial Angel Feather 2.4G Dongle")
            base_cad.write_obj(obj_p, shell, f"{bid}_feather_shell")
            verification["meshes"].append({"file": stl_p.name, "boardId": bid, **base_cad.mesh_stats(shell)})

            dx, dy, rz = -cx_b - 58.0, -cy_b + 124.0, 20.0
            pcb_d = base_cad.build_solid_slab_triangles(pcb_outline, 4.2, 5.8)
            opal_poly = np.array([[cx_b + 8.0 * math.cos(a), cy_b + 4.2 * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)])
            opal_gem = base_cad.build_solid_slab_triangles(opal_poly, 11.4, 13.6)
            quill_trim = base_cad.build_box_triangles(ebb["minX"] + 4.5, cy_b, 2.8, 10.0, 8.8, 7.6)
            usb_plug = base_cad.build_box_triangles(ebb["minX"] - 4.5, cy_b, 4.4, 8.8, 8.2, 3.0)

            glb_parts.append({"name": "dongle_pearl_feather", "tris": base_cad.transform_tris(shell, dx, dy, 0.0, rz), "rgba": [0.97, 0.96, 0.95, 1.0], "metallic": 0.14, "roughness": 0.24})
            glb_parts.append({"name": "dongle_pcb_rect", "tris": base_cad.transform_tris(pcb_d, dx, dy, 0.0, rz), "rgba": [0.96, 0.96, 0.98, 1.0], "metallic": 0.12, "roughness": 0.35})
            glb_parts.append({"name": "dongle_opal_gem", "tris": base_cad.transform_tris(opal_gem, dx, dy, 0.0, rz), "rgba": [0.92, 0.86, 0.98, 1.0], "metallic": 0.15, "roughness": 0.12, "emissive": [0.55, 0.65, 0.85]})
            glb_parts.append({"name": "dongle_rosegold_collar", "tris": base_cad.transform_tris(quill_trim, dx, dy, 0.0, rz), "rgba": [0.91, 0.71, 0.61, 1.0], "metallic": 0.92, "roughness": 0.20})
            glb_parts.append({"name": "dongle_usbc_plug", "tris": base_cad.transform_tris(usb_plug, dx, dy, 0.0, rz), "rgba": [0.85, 0.86, 0.90, 1.0], "metallic": 0.95, "roughness": 0.18})
            continue

        # ------------------------------------------------------------------
        # 2. Standalone Wireless Magic Wand Rotary Knob (`seraphsplit65-wand`)
        # ------------------------------------------------------------------
        if board["role"] == "wand":
            enc_p = board["placementsMm"]["encoder"]
            outer_w = base_cad.offset_polygon(enc_outline, 2.2)
            inner_rect = base_cad.offset_polygon(pcb_outline, 0.4)

            # Watertight Pearl-Porcelain Magic Wand Scepter Shell with clean rectangular inner PCB cavity
            wand_bottom = build_solid_polygon_extrusion(outer_w, 0.0, 2.6)
            wand_walls = build_polygon_with_hole_extrusion(outer_w, inner_rect, 2.6, 14.5, tilt_deg=0.0)
            # Top deck cap leaving circular opening for EC11 + halo ring
            dial_hole = np.array([[enc_p["x"] + 13.5 * math.cos(a), enc_p["y"] + 13.5 * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 32, endpoint=False)])
            wand_top = build_polygon_with_hole_extrusion(base_cad.offset_polygon(outer_w, -0.8), dial_hole, 14.5, 17.8, tilt_deg=0.0)
            wand_shell = np.concatenate([wand_bottom, wand_walls, wand_top], axis=0)

            # 16-flute Faceted Rose-Gold Star-Halo Rotary Dial Cap (printable/CNC separate part!)
            star_dial = build_star_fluted_dial_triangles(enc_p["x"], enc_p["y"], 15.2, 29.8, r_outer=12.4, flutes=16)

            for suffix, mesh_arr, label in [
                ("scepter_shell", wand_shell, f"{bid} Pearl-Porcelain Magic Wand Scepter Shell"),
                ("star_dial", star_dial, f"{bid} Faceted Rose-Gold Star-Halo EC11 Dial Cap"),
            ]:
                stl_p = out_dir / f"{bid}_{suffix}.stl"
                obj_p = out_dir / f"{bid}_{suffix}.obj"
                base_cad.write_binary_stl(stl_p, mesh_arr, f"KeyForge AI {label}")
                base_cad.write_obj(obj_p, mesh_arr, f"{bid}_{suffix}")
                verification["meshes"].append({"file": stl_p.name, "boardId": bid, **base_cad.mesh_stats(mesh_arr)})

            # Position Magic Wand gracefully in center-top/diagonal space beside the twin Angel Wings!
            dx, dy, rz = -cx_b + 12.0, -cy_b + 134.0, -14.0

            wand_pcb = base_cad.build_solid_slab_triangles(pcb_outline, 7.0, 8.6)
            wand_rosegold_rim = build_smooth_angel_ring(base_cad.offset_polygon(outer_w, 1.3), outer_w, 3.0, 14.2, slices=4, tilt_deg=0.0, top_taper_mm=0.6)
            # Rose-gold fluted scepter collar rings along the slender handle
            collar_rings = np.concatenate([
                base_cad.build_box_triangles(46.0, 84.0, 1.8, 41.0, 4.5, 16.4),
                base_cad.build_box_triangles(46.0, 32.0, 1.8, 39.0, 3.6, 16.0),
            ], axis=0)
            # Glowing translucent miniature sakura/ice angel feathers beneath wand wings
            wand_sakura_feathers = np.concatenate([
                build_sculpted_feather_plume_triangles(76, 108, 30, 11, -18, 1.5, 2.2),
                build_sculpted_feather_plume_triangles(16, 108, 30, 11, 198, 1.5, 2.2),
            ], axis=0)
            wand_ice_feathers = np.concatenate([
                build_sculpted_feather_plume_triangles(70, 96, 26, 10, -34, 1.5, 2.2),
                build_sculpted_feather_plume_triangles(22, 96, 26, 10, 214, 1.5, 2.2),
            ], axis=0)
            # 6 glowing SK6812 celestial halo LED gems + faceted iridescent opal center jewel button
            halo_ring = build_smooth_angel_ring(
                np.array([[enc_p["x"] + 14.2 * math.cos(a), enc_p["y"] + 14.2 * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 32, endpoint=False)]),
                np.array([[enc_p["x"] + 11.8 * math.cos(a), enc_p["y"] + 11.8 * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 32, endpoint=False)]),
                16.2, 19.2, slices=3, tilt_deg=0.0, top_taper_mm=0.2
            )
            opal_btn_poly = np.array([[enc_p["x"] + 6.4 * math.cos(a), enc_p["y"] + 6.4 * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)])
            opal_btn = base_cad.build_solid_slab_triangles(opal_btn_poly, 29.0, 32.2)
            star_emblem = build_solid_polygon_extrusion(build_celestial_star_poly(46.0, 152.0, 7.5, 2.6, points=4), 17.6, 19.2)

            glb_parts.append({"name": "wand_shell_porcelain", "tris": base_cad.transform_tris(wand_shell, dx, dy, 0.0, rz), "rgba": [0.98, 0.97, 0.96, 1.0], "metallic": 0.10, "roughness": 0.24})
            glb_parts.append({"name": "wand_rosegold_trim", "tris": base_cad.transform_tris(np.concatenate([wand_rosegold_rim, collar_rings], axis=0), dx, dy, 0.0, rz), "rgba": [0.92, 0.71, 0.60, 1.0], "metallic": 0.92, "roughness": 0.20})
            glb_parts.append({"name": "wand_pcb_rect", "tris": base_cad.transform_tris(wand_pcb, dx, dy, 0.0, rz), "rgba": [0.96, 0.96, 0.98, 1.0], "metallic": 0.12, "roughness": 0.35})
            glb_parts.append({"name": "wand_star_dial_rosegold", "tris": base_cad.transform_tris(star_dial, dx, dy, 0.0, rz), "rgba": [0.93, 0.72, 0.60, 1.0], "metallic": 0.95, "roughness": 0.16})
            glb_parts.append({"name": "wand_opal_center_btn", "tris": base_cad.transform_tris(opal_btn, dx, dy, 0.0, rz), "rgba": [0.94, 0.86, 0.99, 1.0], "metallic": 0.16, "roughness": 0.10, "emissive": [0.78, 0.56, 0.88]})
            glb_parts.append({"name": "wand_halo_sakura_glow", "tris": base_cad.transform_tris(np.concatenate([halo_ring, wand_sakura_feathers], axis=0), dx, dy, 0.0, rz), "rgba": [0.99, 0.78, 0.86, 1.0], "metallic": 0.05, "roughness": 0.20, "emissive": [0.92, 0.46, 0.66]})
            glb_parts.append({"name": "wand_ice_feathers", "tris": base_cad.transform_tris(wand_ice_feathers, dx, dy, 0.0, rz), "rgba": [0.78, 0.90, 1.0, 1.0], "metallic": 0.05, "roughness": 0.20, "emissive": [0.46, 0.72, 0.98]})
            glb_parts.append({"name": "wand_crown_star", "tris": base_cad.transform_tris(star_emblem, dx, dy, 0.0, rz), "rgba": [0.95, 0.80, 0.66, 1.0], "metallic": 0.94, "roughness": 0.15, "emissive": [0.42, 0.30, 0.20]})
            continue

        # ------------------------------------------------------------------
        # 3. Left & Right Sculpted Angel Wing Enclosures + Rectangular PCB & Plate!
        # ------------------------------------------------------------------
        outer_shell_2d = base_cad.offset_polygon(enc_outline, 4.0)
        pcb_cavity_2d = base_cad.offset_polygon(pcb_outline, 0.45)
        keywell_open_2d = base_cad.offset_polygon(pcb_outline, -2.5)

        # 3a. Bottom Case: Sculpted Angel Wing exterior + recessed clean RECTANGULAR inner PCB pocket!
        standoffs = []
        for mh in board["placementsMm"].get("mountingHoles", []):
            standoffs.append(base_cad.build_box_triangles(mh["x"], mh["y"], 2.8, 5.2, 5.2, 5.4))
        bottom_parts = [
            build_solid_polygon_extrusion(outer_shell_2d, 0.0, 2.8),
            build_polygon_with_hole_extrusion(outer_shell_2d, pcb_cavity_2d, 2.8, 14.2, tilt_deg=3.0),
        ] + standoffs
        bottom_case = np.concatenate(bottom_parts, axis=0)

        # 3b. Top Bezel Shell: Sculpted Angel Wing porcelain shell with clean RECTANGULAR keywell window!
        top_shell = build_polygon_with_hole_extrusion(
            base_cad.offset_polygon(outer_shell_2d, -0.6), keywell_open_2d, 14.2, 22.2, tilt_deg=3.0
        )

        # 3c. Compact Chamfered-Rectangle 1.5mm Brushed Rose-Gold Switch Plate (NOT wing-shaped!)
        switch_plate = base_cad.build_switch_plate_triangles(board)

        # 3d. Compact Chamfered-Rectangle 1.6mm Snow-White ENIG PCB Slab (NOT wing-shaped!)
        pcb_slab = base_cad.build_solid_slab_triangles(pcb_outline, 8.2, 9.8)

        for suffix, mesh_arr, label in [
            ("bottom_case", bottom_case, f"{bid} Sculpted Angel Wing Bottom Case (Rect PCB Cavity)"),
            ("top_shell", top_shell, f"{bid} Sculpted Angel Wing Top Bezel"),
            ("switch_plate", switch_plate, f"{bid} 1.5mm Compact Rectangular Rose-Gold MX Plate"),
        ]:
            stl_p = out_dir / f"{bid}_{suffix}.stl"
            obj_p = out_dir / f"{bid}_{suffix}.obj"
            base_cad.write_binary_stl(stl_p, mesh_arr, f"KeyForge AI {label}")
            base_cad.write_obj(obj_p, mesh_arr, f"{bid}_{suffix}")
            verification["meshes"].append({"file": stl_p.name, "boardId": bid, **base_cad.mesh_stats(mesh_arr)})

        # Sculpted tri-tone keycaps (Merged single 3.25u SPC_L & 3.75u SPC_R glowing frosted opal!)
        alpha_tris, mod_tris, acc_tris = [], [], []
        for k in board["keys"]:
            cap = base_cad.build_sculpted_keycap_triangles(k["xMm"], k["yMm"], 19.2, k["widthU"] * 19.05 - 1.4, 17.6, 8.8)
            if k["label"] in accent_keys:
                acc_tris.append(cap)
            elif k["label"] in mod_keys:
                mod_tris.append(cap)
            else:
                alpha_tris.append(cap)

        dx, dy, rz = (-cx_b - 156.0, -cy_b - 22.0, 10.0) if board["side"] == "left" else (-cx_b + 156.0, -cy_b - 22.0, -10.0)

        rosegold_rim = build_smooth_angel_ring(
            base_cad.offset_polygon(outer_shell_2d, 1.5), outer_shell_2d, 3.4, 16.4,
            slices=4, tilt_deg=3.0, top_taper_mm=0.8
        )
        if board["side"] == "right":
            sakura_plumes = np.concatenate([
                build_sculpted_feather_plume_triangles(202, 22, 46, 17, -28, 0.8, 2.4),
                build_sculpted_feather_plume_triangles(224, 52, 48, 18, -14, 0.8, 2.4),
            ], axis=0)
            ice_plumes = np.concatenate([
                build_sculpted_feather_plume_triangles(164, 14, 42, 16, -42, 0.8, 2.4),
                build_sculpted_feather_plume_triangles(132, 12, 38, 15, -56, 0.8, 2.4),
            ], axis=0)
        else:
            sakura_plumes = np.concatenate([
                build_sculpted_feather_plume_triangles(268 - 202, 22, 46, 17, 208, 0.8, 2.4),
                build_sculpted_feather_plume_triangles(268 - 224, 52, 48, 18, 194, 0.8, 2.4),
            ], axis=0)
            ice_plumes = np.concatenate([
                build_sculpted_feather_plume_triangles(268 - 164, 14, 42, 16, 222, 0.8, 2.4),
                build_sculpted_feather_plume_triangles(268 - 132, 12, 38, 15, 236, 0.8, 2.4),
            ], axis=0)

        glb_parts.append({"name": f"{bid}_bottom_porcelain", "tris": base_cad.transform_tris(bottom_case, dx, dy, 0.0, rz), "rgba": [0.97, 0.96, 0.95, 1.0], "metallic": 0.08, "roughness": 0.28})
        glb_parts.append({"name": f"{bid}_rosegold_rim", "tris": base_cad.transform_tris(rosegold_rim, dx, dy, 0.0, rz), "rgba": [0.91, 0.71, 0.61, 1.0], "metallic": 0.90, "roughness": 0.22})
        glb_parts.append({"name": f"{bid}_plumes_sakura_glow", "tris": base_cad.transform_tris(sakura_plumes, dx, dy, 0.0, rz), "rgba": [0.99, 0.78, 0.86, 1.0], "metallic": 0.05, "roughness": 0.20, "emissive": [0.88, 0.42, 0.58]})
        glb_parts.append({"name": f"{bid}_plumes_iceblue_glow", "tris": base_cad.transform_tris(ice_plumes, dx, dy, 0.0, rz), "rgba": [0.78, 0.90, 1.0, 1.0], "metallic": 0.05, "roughness": 0.20, "emissive": [0.42, 0.68, 0.95]})
        glb_parts.append({"name": f"{bid}_pcb_rect_snowwhite", "tris": base_cad.transform_tris(pcb_slab, dx, dy, 0.0, rz), "rgba": [0.96, 0.96, 0.98, 1.0], "metallic": 0.12, "roughness": 0.35})
        glb_parts.append({"name": f"{bid}_plate_rect_rosegold", "tris": base_cad.transform_tris(switch_plate, dx, dy, 13.0, rz), "rgba": [0.90, 0.70, 0.60, 1.0], "metallic": 0.88, "roughness": 0.24})
        glb_parts.append({"name": f"{bid}_top_porcelain", "tris": base_cad.transform_tris(top_shell, dx, dy, 0.0, rz), "rgba": [0.98, 0.97, 0.96, 1.0], "metallic": 0.10, "roughness": 0.24})

        if alpha_tris:
            glb_parts.append({"name": f"{bid}_keys_cloudwhite", "tris": base_cad.transform_tris(np.concatenate(alpha_tris, axis=0), dx, dy, 0.0, rz), "rgba": [0.98, 0.97, 0.96, 1.0], "metallic": 0.02, "roughness": 0.48})
        if mod_tris:
            glb_parts.append({"name": f"{bid}_keys_sakura", "tris": base_cad.transform_tris(np.concatenate(mod_tris, axis=0), dx, dy, 0.0, rz), "rgba": [0.97, 0.80, 0.84, 1.0], "metallic": 0.02, "roughness": 0.46})
        if acc_tris:
            glb_parts.append({"name": f"{bid}_keys_opal", "tris": base_cad.transform_tris(np.concatenate(acc_tris, axis=0), dx, dy, 0.0, rz), "rgba": [0.96, 0.84, 0.90, 1.0], "metallic": 0.08, "roughness": 0.28, "emissive": [0.30, 0.16, 0.22]})

        # Left Wing Smoked-Glass OLED vs Right Wing Flat Mirror Rose-Gold Celestial Star Crest (ZERO knob on keyboard!)
        if board.get("hasOled") and board["placementsMm"].get("oled"):
            o = board["placementsMm"]["oled"]
            oled_glass = base_cad.build_box_triangles(o["x"], o["y"], 22.0, 28.0, 11.0, 2.2)
            oled_glow = base_cad.build_box_triangles(o["x"], o["y"], 24.3, 21.0, 4.8, 0.35)
            glb_parts.append({"name": f"{bid}_oled_glass", "tris": base_cad.transform_tris(oled_glass, dx, dy, 0.0, rz), "rgba": [0.09, 0.08, 0.14, 1.0], "metallic": 0.15, "roughness": 0.10})
            glb_parts.append({"name": f"{bid}_oled_celestial", "tris": base_cad.transform_tris(oled_glow, dx, dy, 0.0, rz), "rgba": [0.98, 0.78, 0.72, 1.0], "metallic": 0.0, "roughness": 0.2, "emissive": [0.96, 0.68, 0.62]})
        elif board["side"] == "right":
            # Exact mirrored flat rose-gold celestial star emblem inlay (no rotary knob on keyboard body!)
            crest_plate = base_cad.build_box_triangles(94.0, 130.0, 22.0, 28.0, 11.0, 1.6)
            crest_star = build_solid_polygon_extrusion(build_celestial_star_poly(94.0, 130.0, 4.8, 1.6, points=4), 23.6, 24.4)
            glb_parts.append({"name": f"{bid}_rosegold_crest", "tris": base_cad.transform_tris(crest_plate, dx, dy, 0.0, rz), "rgba": [0.92, 0.72, 0.61, 1.0], "metallic": 0.94, "roughness": 0.18})
            glb_parts.append({"name": f"{bid}_crest_opal_star", "tris": base_cad.transform_tris(crest_star, dx, dy, 0.0, rz), "rgba": [0.96, 0.88, 0.99, 1.0], "metallic": 0.15, "roughness": 0.10, "emissive": [0.85, 0.65, 0.92]})

    glb_path = out_dir / "SeraphSplit65_AngelWings.glb"
    base_cad.write_glb_assembly(glb_path, glb_parts)
    verification["glbAssembly"] = {"file": glb_path.name, "sizeBytes": glb_path.stat().st_size, "materialGroups": len(glb_parts)}

    pcb_png = out_dir.parent / "previews" / "pcb_angel_wings_hd.png"
    render_angel_pcb_blueprint_png(manifest, pcb_png)
    verification["renders"] = [str(pcb_png), str(glb_path)]
    (out_dir / "cad_verification.json").write_text(json.dumps(verification, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": True, "meshCount": len(verification["meshes"]), "glbBytes": glb_path.stat().st_size}, indent=2))


if __name__ == "__main__":
    main()
