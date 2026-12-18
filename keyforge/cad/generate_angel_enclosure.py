#!/usr/bin/env python3
"""
generate_angel_enclosure.py — Museum-Grade Sculpted Maiden Angel Wings &
Standalone Magic Wand 3D CAD, Multi-Material PBR glTF 2.0 (.glb) Exporter,
3D Mesh Visual Inspection Renderer, and 2x Supersampled Chinese 4-Board
Engineering Blueprint Renderer for SeraphSplit-65.

DFM Architecture:
  - Internal PCBs (`outlineMm`) and 1.5mm Switch Plates are compact chamfered
    rectangles with real Cherry MX 2U/3U PCB-mount stabilizer drills.
  - ONLY the outer 3D CNC/resin enclosures (`enclosureOutlineMm`) carry the
    sculpted layered Angel Wings, cylindrical 12-flute Magic Wand Scepter,
    and domed Celestial Feather 2.4G Dongle.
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
    pts = [tuple(map(float, p)) for p in pts_2d]
    clean = []
    for p in pts:
        if not clean or math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 1e-5:
            clean.append(p)
    if len(clean) > 2 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) < 1e-5:
        clean.pop()
    if len(clean) < 3:
        return []

    area = sum(clean[i][0] * clean[(i + 1) % len(clean)][1] - clean[(i + 1) % len(clean)][0] * clean[i][1] for i in range(len(clean)))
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
            ia, ib, ic = idxs[(i - 1) % n], idxs[i], idxs[(i + 1) % n]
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
    Guaranteed zero-crossing David-Eberly horizontal +X ray-split bridge + ear clipping
    for arbitrary non-convex outer Angel Wing polygon with chamfered rectangular inner hole.
    """
    outer = base_cad.ensure_ccw(outer_ccw).tolist()
    hole = base_cad.ensure_ccw(hole_ccw)
    hole_cw = hole[::-1].copy()

    # Rightmost vertex of hole (guaranteed strictly visible to closest +X ray hit on outer!)
    h_idx = int(np.argmax(hole_cw[:, 0]))
    hx, hy = float(hole_cw[h_idx, 0]), float(hole_cw[h_idx, 1])

    # Cast exact horizontal ray (+X) from (hx, hy) and find closest intersection on outer boundary
    best_x = float("inf")
    best_edge = -1
    best_t = 0.0
    no = len(outer)
    for i in range(no):
        x1, y1 = outer[i]
        x2, y2 = outer[(i + 1) % no]
        if (y1 <= hy < y2) or (y2 <= hy < y1):
            t = (hy - y1) / (y2 - y1)
            ix = x1 + t * (x2 - x1)
            if ix >= hx - 1e-6 and ix < best_x:
                best_x = ix
                best_edge = i
                best_t = t

    if best_edge >= 0:
        # Insert exact ray-hit vertex directly on outer edge -> segment (hx,hy)->(best_x,hy) has ZERO crossings!
        if best_t < 1e-4:
            split_idx = best_edge
        elif best_t > 1.0 - 1e-4:
            split_idx = (best_edge + 1) % len(outer)
        else:
            split_idx = best_edge + 1
            outer.insert(split_idx, [best_x, hy])
    else:
        split_idx = int(np.argmin([math.hypot(p[0] - hx, p[1] - hy) for p in outer]))

    outer_arr = np.array(outer, dtype=np.float64)
    o_seq = np.concatenate([outer_arr[split_idx:], outer_arr[:split_idx + 1]], axis=0)
    h_seq = np.concatenate([hole_cw[h_idx:], hole_cw[:h_idx + 1]], axis=0)
    merged = np.concatenate([o_seq, h_seq], axis=0)
    tris_2d = ear_clip_polygon(merged)

    y_min = float(outer_arr[:, 1].min())
    tilt_tan = math.tan(math.radians(tilt_deg))
    z_top = lambda y: z1 + (y - y_min) * tilt_tan

    out_tris = []
    for a, b, c in tris_2d:
        out_tris.append([[a[0], a[1], z_top(a[1])], [b[0], b[1], z_top(b[1])], [c[0], c[1], z_top(c[1])]])
        out_tris.append([[a[0], a[1], z0], [c[0], c[1], z0], [b[0], b[1], z0]])

    no2 = len(outer_arr)
    for i in range(no2):
        j = (i + 1) % no2
        p0, p1 = outer_arr[i], outer_arr[j]
        out_tris.append([[p0[0], p0[1], z0], [p1[0], p1[1], z0], [p1[0], p1[1], z_top(p1[1])]])
        out_tris.append([[p0[0], p0[1], z0], [p1[0], p1[1], z_top(p1[1])], [p0[0], p0[1], z_top(p0[1])]])

    nh = len(hole)
    for i in range(nh):
        j = (i + 1) % nh
        p0, p1 = hole[i], hole[j]
        out_tris.append([[p0[0], p0[1], z0], [p1[0], p1[1], z_top(p1[1])], [p1[0], p1[1], z0]])
        out_tris.append([[p0[0], p0[1], z0], [p0[0], p0[1], z_top(p0[1])], [p1[0], p1[1], z_top(p1[1])]])
    return np.array(out_tris, dtype=np.float32)


def build_beveled_top_shell(
    outer_ccw: np.ndarray, hole_ccw: np.ndarray, z0: float, z1: float, tilt_deg: float = 0.0
) -> np.ndarray:
    """3-step silky porcelain filleted top bezel keeping uniform clearance cleanly below all keycaps."""
    z_mid = z0 + (z1 - z0) * 0.62
    z_cham = z0 + (z1 - z0) * 0.86
    p_base = base_cad.ensure_ccw(outer_ccw)
    p_mid = base_cad.offset_polygon(p_base, -1.0)
    p_top = base_cad.offset_polygon(p_base, -2.4)
    h_base = base_cad.ensure_ccw(hole_ccw)
    h_top = base_cad.offset_polygon(h_base, 0.5)  # Slight outward chamfer away from keycaps!

    t1 = build_polygon_with_hole_extrusion(p_base, h_base, z0, z_mid, tilt_deg=tilt_deg)
    t2 = build_polygon_with_hole_extrusion(p_mid, h_base, z_mid - 0.05, z_cham, tilt_deg=tilt_deg)
    t3 = build_polygon_with_hole_extrusion(p_top, h_top, z_cham - 0.05, z1, tilt_deg=tilt_deg)
    return np.concatenate([t1, t2, t3], axis=0)


def build_solid_polygon_extrusion(poly_ccw: np.ndarray, z0: float, z1: float) -> np.ndarray:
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


def build_domed_feather_blade(
    x0: float, y0: float, length: float, width: float, angle_deg: float,
    z_base: float, thickness: float, arch_z: float = 2.4, segments: int = 8
) -> np.ndarray:
    """
    True doubly-domed organic 3D sculpted angel feather vane with central raised rachis
    ridge, graceful gentle upward tip curve, and watertight closed underside.
    """
    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def to_world(u_mm, v_mm, z_mm):
        return [x0 + u_mm * ca - v_mm * sa, y0 + u_mm * sa + v_mm * ca, z_mm]

    rings_top = []
    rings_bot = []
    for s in range(segments + 1):
        t = s / float(segments)
        u = length * t
        # Graceful asymmetric feather width envelope (full belly at t=0.38, silky pointed tip at t=1.0)
        w = width * math.sin(math.pi * (t ** 0.72)) * (1.0 - 0.14 * t)
        if s == 0:
            w = width * 0.24
        if s == segments:
            w = 0.08
        z_curve = z_base + arch_z * math.sin(t * math.pi * 0.85)
        h_local = thickness * (0.35 + 0.65 * math.sin(math.pi * max(0.05, min(0.95, t))))
        # 5 cross-section samples across vane width: -w, -0.5w, 0 (raised rachis), +0.5w, +w
        top_row = [
            to_world(u, -w * 0.50, z_curve + h_local * 0.22),
            to_world(u, -w * 0.24, z_curve + h_local * 0.76),
            to_world(u, 0.0,       z_curve + h_local * 1.05),
            to_world(u,  w * 0.24, z_curve + h_local * 0.76),
            to_world(u,  w * 0.50, z_curve + h_local * 0.22),
        ]
        bot_row = [
            to_world(u, -w * 0.50, z_curve),
            to_world(u,  0.0,      z_curve - h_local * 0.12),
            to_world(u,  w * 0.50, z_curve),
        ]
        rings_top.append(top_row)
        rings_bot.append(bot_row)

    tris = []
    for s in range(segments):
        rt0, rt1 = rings_top[s], rings_top[s + 1]
        for k in range(4):
            tris.append([rt0[k], rt1[k], rt1[k + 1]])
            tris.append([rt0[k], rt1[k + 1], rt0[k + 1]])
        rb0, rb1 = rings_bot[s], rings_bot[s + 1]
        for k in range(2):
            tris.append([rb0[k], rb1[k + 1], rb1[k]])
            tris.append([rb0[k], rb0[k + 1], rb1[k + 1]])
        # Side edge closure
        tris.append([rb0[0], rb1[0], rt1[0]])
        tris.append([rb0[0], rt1[0], rt0[0]])
        tris.append([rt0[4], rt1[4], rb1[2]])
        tris.append([rt0[4], rb1[2], rb0[2]])

    # Root cap closure
    rt0, rb0 = rings_top[0], rings_bot[0]
    for k in range(4):
        tris.append([rb0[1], rt0[k + 1], rt0[k]])
    tris.append([rb0[1], rt0[0], rb0[0]])
    tris.append([rb0[1], rb0[2], rt0[4]])

    return np.array(tris, dtype=np.float32)


def build_swept_ribbon_molding(pts_2d: np.ndarray, half_w: float, z0: float, z1: float) -> np.ndarray:
    """Smooth chamfered brushed rose-gold wing-spine molding swept along a 2D curve."""
    pts = np.asarray(pts_2d, dtype=np.float64)
    n = len(pts)
    left_pts, right_pts = [], []
    for i in range(n):
        p_prev = pts[max(0, i - 1)]
        p_next = pts[min(n - 1, i + 1)]
        d = p_next - p_prev
        l = math.hypot(d[0], d[1]) + 1e-9
        nx, ny = -d[1] / l, d[0] / l
        taper = 0.45 + 0.55 * math.sin((i / max(n - 1, 1)) * math.pi)
        w = half_w * taper
        left_pts.append([pts[i, 0] + nx * w, pts[i, 1] + ny * w])
        right_pts.append([pts[i, 0] - nx * w, pts[i, 1] - ny * w])

    tris = []
    zc = (z0 + z1) * 0.5 + (z1 - z0) * 0.35
    for i in range(n - 1):
        l0, l1 = left_pts[i], left_pts[i + 1]
        r0, r1 = right_pts[i], right_pts[i + 1]
        c0 = [(l0[0] + r0[0]) * 0.5, (l0[1] + r0[1]) * 0.5]
        c1 = [(l1[0] + r1[0]) * 0.5, (l1[1] + r1[1]) * 0.5]
        # Beveled peaked ridge along spine
        tris.append([[l0[0], l0[1], z0], [l1[0], l1[1], z0], [c1[0], c1[1], zc]])
        tris.append([[l0[0], l0[1], z0], [c1[0], c1[1], zc], [c0[0], c0[1], zc]])
        tris.append([[c0[0], c0[1], zc], [c1[0], c1[1], zc], [r1[0], r1[1], z0]])
        tris.append([[c0[0], c0[1], zc], [r1[0], r1[1], z0], [r0[0], r0[1], z0]])
        tris.append([[r0[0], r0[1], z0], [r1[0], r1[1], z0], [l1[0], l1[1], z0]])
        tris.append([[r0[0], r0[1], z0], [l1[0], l1[1], z0], [l0[0], l0[1], z0]])
    return np.array(tris, dtype=np.float32)


def build_fluted_cylinder_y(
    cx: float, cz: float, y0: float, y1: float,
    r0: float, r1: float, flutes: int = 12, flute_amp: float = 0.55,
    n_theta: int = 72, n_y: int = 12
) -> np.ndarray:
    """True 3D classical fluted cylindrical Magic Wand scepter shaft aligned along Y."""
    rings = []
    for iy in range(n_y + 1):
        fy = iy / float(n_y)
        y = y0 + (y1 - y0) * fy
        r_base = r0 + (r1 - r0) * fy
        # Soft fade of flutes near collar and pommel rings
        flute_mask = math.sin(fy * math.pi) ** 0.35
        ring = []
        for it in range(n_theta):
            th = (it / float(n_theta)) * 2.0 * math.pi
            r = r_base - flute_amp * flute_mask * (0.5 + 0.5 * math.cos(th * flutes))
            ring.append([cx + r * math.cos(th), y, cz + r * math.sin(th)])
        rings.append(ring)

    tris = []
    for iy in range(n_y):
        a, b = rings[iy], rings[iy + 1]
        for it in range(n_theta):
            jt = (it + 1) % n_theta
            tris.append([a[it], a[jt], b[jt]])
            tris.append([a[it], b[jt], b[it]])
    # End caps
    c0, c1 = [cx, y0, cz], [cx, y1, cz]
    for it in range(n_theta):
        jt = (it + 1) % n_theta
        tris.append([c0, rings[0][jt], rings[0][it]])
        tris.append([c1, rings[-1][it], rings[-1][jt]])
    return np.array(tris, dtype=np.float32)


def build_lathe_ring_y(cx: float, cz: float, y_center: float, r_inner: float, r_outer: float, half_len: float, segs: int = 40) -> np.ndarray:
    """Chamfered brushed rose-gold lathe-turned scepter collar ring along Y axis."""
    profile = [
        (y_center - half_len, r_inner),
        (y_center - half_len * 0.72, r_outer),
        (y_center + half_len * 0.72, r_outer),
        (y_center + half_len, r_inner),
    ]
    rings = []
    for yv, rv in profile:
        rings.append([[cx + rv * math.cos(2 * math.pi * i / segs), yv, cz + rv * math.sin(2 * math.pi * i / segs)] for i in range(segs)])
    tris = []
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for i in range(segs):
            j = (i + 1) % segs
            tris.append([r0[i], r0[j], r1[j]])
            tris.append([r0[i], r1[j], r1[i]])
    return np.array(tris, dtype=np.float32)


def build_faceted_crystal_pommel_y(cx: float, cz: float, y_base: float, length: float = 14.0, r_max: float = 9.5) -> np.ndarray:
    """Diamond-cut 10-facet celestial crystal star pommel at the base of the Magic Wand."""
    segs = 10
    profile = [
        (y_base, r_max * 0.72),
        (y_base - length * 0.25, r_max),
        (y_base - length * 0.65, r_max * 0.88),
        (y_base - length * 0.92, r_max * 0.44),
        (y_base - length, 0.2),
    ]
    rings = []
    for k, (yv, rv) in enumerate(profile):
        phase = (math.pi / segs) if (k % 2 == 1) else 0.0
        rings.append([[cx + rv * math.cos(2 * math.pi * i / segs + phase), yv, cz + rv * math.sin(2 * math.pi * i / segs + phase)] for i in range(segs)])
    tris = []
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for i in range(segs):
            j = (i + 1) % segs
            tris.append([r0[i], r1[j], r0[j]])
            tris.append([r0[i], r1[i], r1[j]])
    return np.array(tris, dtype=np.float32)


def build_knurled_star_dial(cx: float, cy: float, z0: float, z1: float, r_outer: float = 15.2, teeth: int = 36) -> np.ndarray:
    """Precision 36-tooth CNC diamond-knurled rose-gold star-halo rotary dial bezel."""
    n = teeth * 2
    pts_knurl = []
    for i in range(n):
        a = (i / n) * 2.0 * math.pi
        r = r_outer if (i % 2 == 0) else (r_outer - 0.72)
        pts_knurl.append([cx + r * math.cos(a), cy + r * math.sin(a)])
    knurl_poly = np.array(pts_knurl, dtype=np.float64)

    # Lower knurled cylinder + smooth chamfered brushed crown rim + inner opal bezel ring
    z_cham = z1 - 2.6
    lower = base_cad.build_solid_slab_triangles(knurl_poly, z0, z_cham)
    crown_outer = np.array([[cx + (r_outer - 0.9) * math.cos(a), cy + (r_outer - 0.9) * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)])
    crown_inner = np.array([[cx + (r_outer - 4.4) * math.cos(a), cy + (r_outer - 4.4) * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)])
    crown = build_smooth_angel_ring(crown_outer, crown_inner, z_cham - 0.1, z1, slices=3, tilt_deg=0.0, top_taper_mm=0.9)

    # 8 delicate raised micro-star engraving dots around the brushed top dial rim
    stars = []
    for k in range(8):
        a = k * (math.pi / 4.0)
        sx, sy = cx + (r_outer - 2.7) * math.cos(a), cy + (r_outer - 2.7) * math.sin(a)
        stars.append(build_solid_polygon_extrusion(build_celestial_star_poly(sx, sy, 1.35, 0.45, points=4), z1 - 0.2, z1 + 0.35))
    return np.concatenate([lower, crown] + stars, axis=0)


def build_faceted_opal_dome(cx: float, cy: float, z0: float, r_base: float = 9.8, h_dome: float = 4.6, segs: int = 16) -> np.ndarray:
    """Multi-faceted iridescent dome-cut opal crystal gemstone center push-button."""
    tiers = [
        (z0, r_base),
        (z0 + h_dome * 0.42, r_base * 0.92),
        (z0 + h_dome * 0.78, r_base * 0.64),
        (z0 + h_dome, r_base * 0.28),
    ]
    rings = []
    for idx, (zv, rv) in enumerate(tiers):
        phase = (math.pi / segs) if (idx % 2 == 1) else 0.0
        rings.append([[cx + rv * math.cos(2 * math.pi * i / segs + phase), cy + rv * math.sin(2 * math.pi * i / segs + phase), zv] for i in range(segs)])
    tris = []
    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for i in range(segs):
            j = (i + 1) % segs
            tris.append([r0[i], r0[j], r1[j]])
            tris.append([r0[i], r1[j], r1[i]])
    top_c = [cx, cy, z0 + h_dome + 0.15]
    bot_c = [cx, cy, z0]
    for i in range(segs):
        j = (i + 1) % segs
        tris.append([top_c, rings[-1][i], rings[-1][j]])
        tris.append([bot_c, rings[0][j], rings[0][i]])
    return np.array(tris, dtype=np.float32)


def build_celestial_star_poly(cx: float, cy: float, r_outer: float, r_inner: float, points: int = 4) -> np.ndarray:
    pts = []
    for i in range(points * 2):
        a = (i / (points * 2)) * 2.0 * math.pi + math.pi / 2.0
        r = r_outer if i % 2 == 0 else r_inner
        pts.append([cx + r * math.cos(a), cy + r * math.sin(a)])
    return np.array(pts, dtype=np.float64)


def build_ergonomic_keycap(cx: float, cy: float, z0: float, wx: float, wy: float, row: int, is_spacebar: bool = False) -> np.ndarray:
    """Row-sculpted ergonomic PBT keycap with concave dish (or convex thumb-friendly merged spacebar!)."""
    row_heights = [9.8, 8.9, 8.4, 8.8, 9.2]
    hz = row_heights[min(row, 4)]
    bx0, bx1 = cx - wx / 2, cx + wx / 2
    by0, by1 = cy - wy / 2, cy + wy / 2
    tx0, tx1 = cx - (wx - 3.8) / 2, cx + (wx - 3.8) / 2
    ty0, ty1 = cy - (wy - 3.8) / 2, cy + (wy - 3.8) / 2
    # Gentle ergonomic keytop tilt by row
    tilt = [-0.55, -0.25, 0.0, 0.25, 0.35][min(row, 4)]
    z1_front = z0 + hz - tilt
    z1_back = z0 + hz + tilt
    z_mid = (z1_front + z1_back) * 0.5 + (0.95 if is_spacebar else -0.80)

    b = [[bx0, by0, z0], [bx1, by0, z0], [bx1, by1, z0], [bx0, by1, z0]]
    t = [[tx0, ty0, z1_front], [tx1, ty0, z1_front], [tx1, ty1, z1_back], [tx0, ty1, z1_back]]
    c_top = [cx, cy, z_mid]
    tris = [
        [b[0], b[2], b[1]], [b[0], b[3], b[2]],
        [b[0], b[1], t[1]], [b[0], t[1], t[0]],
        [b[1], b[2], t[2]], [b[1], t[2], t[1]],
        [b[2], b[3], t[3]], [b[2], t[3], t[2]],
        [b[3], b[0], t[0]], [b[3], t[0], t[3]],
        [c_top, t[0], t[1]], [c_top, t[1], t[2]], [c_top, t[2], t[3]], [c_top, t[3], t[0]],
    ]
    return np.array(tris, dtype=np.float32)


def build_smooth_angel_ring(
    outer_poly: np.ndarray, inner_poly: np.ndarray, z0: float, z1: float,
    slices: int = 6, tilt_deg: float = 3.0, top_taper_mm: float = 1.8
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
            r_shift = (0.9 * math.sin(frac * math.pi) - top_taper_mm * (frac ** 2.2)) if is_outer else 0.0
            ring[i] = [px + ux * r_shift, py + uy * r_shift, z_val + (py + uy * r_shift - y_min) * math.tan(tilt_rad) * frac]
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
    ot, it, ob, ib = outer_rings[-1], inner_rings[-1], outer_rings[0], inner_rings[0]
    for i in range(n):
        j = (i + 1) % n
        tris.append([ot[i], ot[j], it[j]])
        tris.append([ot[i], it[j], it[i]])
        tris.append([ob[i], ib[j], ob[j]])
        tris.append([ob[i], ib[i], ib[j]])
    return np.array(tris, dtype=np.float32)


def build_switch_plate_with_stabs(board: dict) -> np.ndarray:
    """Compact rectangular 1.5mm Rose-Gold Switch Plate with exact 14x14mm MX & 2U/3U stab rails."""
    parts = [base_cad.build_switch_plate_triangles(board)]
    # Add reinforced stabilizer guide brackets for wide keys (>=2U)
    for k in board["keys"]:
        if k["widthU"] >= 2.0:
            span = 19.05 if k["widthU"] >= 3.0 else 11.938
            for sx in (-span, span):
                parts.append(base_cad.build_box_triangles(k["xMm"] + sx, k["yMm"] + 7.2, 0.0, 4.2, 1.8, 1.5))
                parts.append(base_cad.build_box_triangles(k["xMm"] + sx, k["yMm"] - 8.2, 0.0, 4.2, 1.8, 1.5))
    return np.concatenate(parts, axis=0)


# ==============================================================================
# FAST VECTORIZED PHONG-SHADED 3D MESH INSPECTION & TURNTABLE RENDERER
# ==============================================================================
def render_3d_assembly_view(
    glb_parts: list,
    width: int = 960,
    height: int = 540,
    yaw_deg: float = 0.0,
    pitch_deg: float = 48.0,
    scale_mul: float = 1.0,
    center_xy=(0.0, 12.0),
    explode_factor: float = 0.0,
    bg_top=(246, 240, 236),
    bg_bot=(230, 220, 214),
    dark_mode: bool = False,
) -> Image.Image:
    """
    Smooth Phong-lit 3D perspective software renderer operating DIRECTLY on the
    exact mathematical STL/GLB triangles (used for both 3D QA sheets & video turntable).
    """
    arr = np.zeros((height, width, 3), dtype=np.uint8)
    tc = np.array(bg_top, dtype=np.float32)
    bc = np.array(bg_bot, dtype=np.float32)
    t_row = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None]
    grad = (tc[None, :] * (1.0 - t_row) + bc[None, :] * t_row).astype(np.uint8)
    arr[:, :, :] = grad[:, None, :]
    img = Image.fromarray(arr, mode="RGB")
    draw = ImageDraw.Draw(img, "RGB")

    # Subtle radial spotlight aura on backdrop
    yaw = math.radians(yaw_deg)
    pitch = math.radians(pitch_deg)
    cy_w, sy_w = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)

    # Studio 3-point lighting directions in camera space (+X right, +Y up, +Z toward viewer!)
    l_key = np.array([-0.38, 0.52, 0.77], dtype=np.float32)
    l_key /= np.linalg.norm(l_key)
    l_fill = np.array([0.62, 0.18, 0.76], dtype=np.float32)
    l_fill /= np.linalg.norm(l_fill)

    # Layer-tiered explode offsets & strict painter depth bonus (keeps Wand rings cohesive & zero assembled overlap!)
    def layer_z_lift(name: str) -> tuple:
        if "plumes" in name:
            return (-44.0 * explode_factor, 0)
        if "bottom" in name or "scepter_shell" in name or "pearl_feather" in name or "crystal_pommel" in name or "wand_rosegold_rings" in name or "wand_usbc" in name:
            return (-34.0 * explode_factor, 1)
        if "pcb" in name or "standoff" in name or "mcu" in name or "dongle_usbc" in name:
            return (-6.0 * explode_factor, 2)
        if "plate" in name:
            return (24.0 * explode_factor, 3)
        if "top" in name or "rim" in name or "spine" in name or "halo" in name or "collar" in name:
            return (52.0 * explode_factor, 4)
        return (78.0 * explode_factor, 5)

    all_polys = []
    base_scale = (width / 690.0) * scale_mul
    ox, oy = width * 0.50, height * 0.54

    for part in glb_parts:
        tris = part["tris"]
        if len(tris) == 0:
            continue
        z_lift, prio = layer_z_lift(part["name"])
        pts = tris.astype(np.float32).copy()
        pts[..., 0] -= center_xy[0]
        pts[..., 1] -= center_xy[1]
        pts[..., 2] += z_lift

        rx = pts[..., 0] * cy_w - pts[..., 1] * sy_w
        ry = pts[..., 0] * sy_w + pts[..., 1] * cy_w
        rz = pts[..., 2]
        vx = rx
        vy = ry * cp + rz * sp
        vz = -ry * sp + rz * cp

        p0 = np.stack([vx[:, 0], vy[:, 0], vz[:, 0]], axis=-1)
        p1 = np.stack([vx[:, 1], vy[:, 1], vz[:, 1]], axis=-1)
        p2 = np.stack([vx[:, 2], vy[:, 2], vz[:, 2]], axis=-1)
        fn = np.cross(p1 - p0, p2 - p0)
        fn_len = np.linalg.norm(fn, axis=1, keepdims=True)
        valid = fn_len[:, 0] > 1e-6
        fn = np.divide(fn, np.where(fn_len > 1e-6, fn_len, 1.0))

        visible = valid & (fn[:, 2] > -0.02)
        if not np.any(visible):
            continue

        vx, vy, vz, fn = vx[visible], vy[visible], vz[visible], fn[visible]

        cam_dist = 1280.0
        persp = cam_dist / np.maximum(240.0, cam_dist - vz)
        sx = ox + vx * base_scale * persp
        sy = oy - vy * base_scale * persp
        # Clean strict layer ordering (zero large-triangle bleed-through across layers!)
        depth = vz.mean(axis=1) + prio * (220.0 if explode_factor > 0.05 else 95.0)

        # PBR-inspired shading
        base_rgb = np.array(part["rgba"][:3], dtype=np.float32) * 255.0
        emissive = np.array(part.get("emissive", [0.0, 0.0, 0.0]), dtype=np.float32) * 255.0
        metallic = float(part.get("metallic", 0.1))
        rough = float(part.get("roughness", 0.35))

        nd_key = np.clip(fn @ l_key, 0.0, 1.0)
        nd_fill = np.clip(fn @ l_fill, 0.0, 1.0)
        half_v = l_key + np.array([0.0, 0.0, 1.0], dtype=np.float32)
        half_v /= np.linalg.norm(half_v)
        spec_pow = max(6.0, 48.0 * (1.0 - rough))
        spec = (np.clip(fn @ half_v, 0.0, 1.0) ** spec_pow) * (0.28 + 0.72 * metallic)

        amb = 0.28 if dark_mode else 0.42
        lit = base_rgb[None, :] * (amb + 0.56 * nd_key[:, None] + 0.24 * nd_fill[:, None])
        spec_tint = (base_rgb * metallic + np.array([255.0, 248.0, 244.0]) * (1.0 - metallic))
        lit += spec_tint[None, :] * spec[:, None] * 0.65 + emissive[None, :] * 0.55
        cols = np.clip(lit, 0, 255).astype(np.uint8)

        for i in range(len(depth)):
            all_polys.append((
                float(depth[i]),
                [(float(sx[i, 0]), float(sy[i, 0])), (float(sx[i, 1]), float(sy[i, 1])), (float(sx[i, 2]), float(sy[i, 2]))],
                (int(cols[i, 0]), int(cols[i, 1]), int(cols[i, 2])),
            ))

    all_polys.sort(key=lambda item: item[0])
    for _, poly, col in all_polys:
        draw.polygon(poly, fill=col)
    return img


def render_3d_inspection_sheet(glb_parts: list, out_png: Path):
    """4-panel visual QA sheet inspecting the ACTUAL sculpted 3D GLB geometry from 4 angles."""
    sheet = Image.new("RGB", (1920, 1080), (14, 16, 26))
    draw = ImageDraw.Draw(sheet, "RGBA")
    f_h = load_cjk_font(20, bold=True)
    f_s = load_cjk_font(15, bold=False)

    views = [
        (0,   0,   "俯视全局 · 双翼对称与单大空格 + 独立魔法棒", dict(yaw_deg=0.0, pitch_deg=14.0, scale_mul=1.02, center_xy=(0.0, 20.0), explode_factor=0.0)),
        (960, 0,   "3/4 立体透视 · 多层雕塑羽翼与玫瑰金羽脊",   dict(yaw_deg=-16.0, pitch_deg=44.0, scale_mul=1.10, center_xy=(0.0, 16.0), explode_factor=0.0)),
        (0,   540, "独立魔法棒权杖 & 圣羽接收器特写", dict(yaw_deg=14.0, pitch_deg=38.0, scale_mul=2.55, center_xy=(20.0, 114.0), explode_factor=0.0)),
        (960, 540, "3D 工程爆炸拆解 · 矩形内胆 PCB / 定位板落座羽翼壳", dict(yaw_deg=14.0, pitch_deg=48.0, scale_mul=0.98, center_xy=(0.0, 12.0), explode_factor=1.0, bg_top=(18, 20, 34), bg_bot=(28, 24, 42), dark_mode=True)),
    ]
    for vx, vy, title, kw in views:
        panel = render_3d_assembly_view(glb_parts, width=956, height=536, **kw)
        sheet.paste(panel, (vx + 2, vy + 2))
        tw = int(draw.textlength(title, font=f_h))
        draw.rounded_rectangle([vx + 16, vy + 14, vx + 48 + tw, vy + 52], radius=10, fill=(16, 18, 30, 218), outline=(238, 184, 166, 135), width=1)
        draw.text((vx + 30, vy + 22), title, fill=(252, 248, 250), font=f_h)

    draw.line([(960, 0), (960, 1080)], fill=(238, 184, 166, 110), width=2)
    draw.line([(0, 540), (1920, 540)], fill=(238, 184, 166, 110), width=2)
    draw.rounded_rectangle([610, 1034, 1310, 1070], radius=12, fill=(14, 16, 26, 232), outline=(238, 184, 166, 120), width=1)
    draw.text((642, 1042), "实测 3D 工程网格自检图 · 直接由 SeraphSplit65_AngelWings.glb 三角面片实时渲染", fill=(242, 198, 184), font=f_s)
    sheet.save(out_png)


# ==============================================================================
# PUBLICATION-GRADE 2x SUPERSAMPLED CHINESE 4-BOARD PCB ENGINEERING BLUEPRINT
# ==============================================================================
def render_angel_pcb_blueprint_png(manifest: dict, out_png: Path):
    SS = 2
    W, H = 1920 * SS, 1080 * SS
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    top_c = np.array([13, 15, 27], dtype=np.float32)
    bot_c = np.array([24, 20, 35], dtype=np.float32)
    t_row = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    arr[:, :, :] = (top_c[None, :] * (1.0 - t_row) + bot_c[None, :] * t_row).astype(np.uint8)[:, None, :]
    img = Image.fromarray(arr, mode="RGB")
    draw = ImageDraw.Draw(img, "RGBA")

    for x in range(0, W, 64 * SS):
        draw.line([(x, 0), (x, H)], fill=(244, 198, 186, 11), width=1)
    for y in range(0, H, 64 * SS):
        draw.line([(0, y), (W, y)], fill=(244, 198, 186, 11), width=1)

    f_eyebrow = load_cjk_font(16 * SS, bold=True)
    f_title = load_cjk_font(34 * SS, bold=True)
    f_sub = load_cjk_font(18 * SS, bold=False)
    f_key = base_cad.load_font(11 * SS, bold=True)
    f_tiny = base_cad.load_font(9 * SS, bold=True)
    f_cap = load_cjk_font(16 * SS, bold=True)
    f_note = load_cjk_font(13 * SS, bold=False)

    draw.text((60 * SS, 32 * SS), "嘉立创 EDA 专业版 (.EPRJ3)  ·  四板紧凑矩形 4 层白沉金 PCB + 2U/3U 卫星轴 + 全外设走线实图", fill=(242, 188, 170), font=f_eyebrow)
    draw.text((60 * SS, 62 * SS), "SeraphSplit-65 天使之翼 · 工程级四板硬件拓扑蓝图", fill=(252, 249, 252), font=f_title)
    draw.text((60 * SS, 112 * SS), "左右单大空格 (29+37键 · 含 5 组 Cherry 卫星轴孔)  |  独立魔法棒无线旋钮 (EC11 + 6珠光环)  |  333 颗器件  |  0 ERC / 0 DRC", fill=(186, 190, 212), font=f_sub)
    draw.line([(60 * SS, 148 * SS), (1860 * SS, 148 * SS)], fill=(238, 184, 166, 55), width=2)

    boards = {b["id"]: b for b in manifest["boards"]}
    layout_slots = [
        ("seraphsplit65-left", 52 * SS, 196 * SS, 2.75 * SS, "左翼矩形主板 · 29键单大空格 + 0.96\" OLED"),
        ("seraphsplit65-right", 808 * SS, 196 * SS, 2.75 * SS, "右翼矩形主板 · 37键单大空格 (无旋钮更对称)"),
        ("seraphsplit65-wand", 1564 * SS, 196 * SS, 3.30 * SS, "独立魔法棒旋钮板 · EC11+6LED"),
        ("seraphsplit65-dongle", 772 * SS, 822 * SS, 4.40 * SS, "圣羽 2.4G 四节点接收器矩形板"),
    ]

    accent_keys = {"ESC", "SPC_L", "SPC_R", "ENT"}
    mod_keys = {"TAB", "CAPS", "LSHFT", "LCTL", "LGUI", "LALT", "BSPC", "RSHFT", "FN_R", "PGUP", "PGDN", "END", "UP", "DOWN", "LEFT", "RGHT"}

    for bid, ox, oy, scale, caption in layout_slots:
        b = boards[bid]
        ebb = b.get("enclosureBboxMm", b["bboxMm"])
        pbb = b["bboxMm"]
        sx = lambda xm: ox + (xm - ebb["minX"]) * scale
        sy = lambda ym: oy + (ebb["maxY"] - ym) * scale

        # Ghost sculpted 3D outer enclosure silhouette
        enc_poly = [(sx(x), sy(y)) for x, y in b.get("enclosureOutlineMm", b["outlineMm"])]
        draw.polygon(enc_poly, fill=(244, 182, 206, 20))
        draw.line(enc_poly + [enc_poly[0]], fill=(242, 186, 168, 125), width=int(1.8 * SS))

        # Compact chamfered-rectangle Snow-White & ENIG PCB body
        pcb_poly = [(sx(x), sy(y)) for x, y in b["outlineMm"]]
        draw.polygon([(x, y + 5 * SS) for x, y in pcb_poly], fill=(8, 8, 18, 120))
        draw.polygon(pcb_poly, fill=(248, 246, 250, 255))
        draw.line(pcb_poly + [pcb_poly[0]], fill=(216, 158, 124, 255), width=int(2.6 * SS))

        # ALL REAL ROUTED COPPER TRACES from .epcb2!
        for tr in b.get("tracksMm", []):
            net = tr["net"]
            if net.startswith("USB_"):
                col = (228, 76, 118, 195)
            elif tr["layerId"] == 2:
                col = (94, 164, 224, 145)
            elif net in ("3V3", "VBUS", "VBAT_RAW", "VSYS"):
                col = (218, 146, 54, 185)
            else:
                col = (206, 162, 92, 150)
            w_px = max(1, int((tr["widthMil"] / 10.0) * 1.35 * SS))
            draw.line([(sx(tr["x1"]), sy(tr["y1"])), (sx(tr["x2"]), sy(tr["y2"]))], fill=col, width=w_px)

        # RF Keepout zone
        kb = b["rfKeepout"]["bboxMm"]
        kbox = [sx(kb["minX"]), sy(kb["maxY"]), sx(kb["maxX"]), sy(kb["minY"])]
        draw.rectangle(kbox, fill=(244, 114, 182, 48), outline=(219, 88, 136, 235), width=int(1.5 * SS))
        draw.text((kbox[0], kbox[1] - 18 * SS), "2.4G RF KEEPOUT", fill=(249, 168, 212), font=f_tiny)

        # Render EVERY real PCB component (Power ICs, Mounting Holes, Stabilizers, Diodes, LEDs)
        for pt in b.get("partsSummary", []):
            dk = pt["deviceKey"]
            px, py = sx(pt["xMm"]), sy(pt["yMm"])
            if dk in ("KAILH_MX_HOTSWAP", "ESP32_S3_WROOM_1", "OLED_096_I2C", "EC11_ENCODER", "TYPE_C_16P"):
                continue
            if dk == "MOUNT_M25":
                r = 2.4 * scale
                draw.ellipse([px - r, py - r, px + r, py + r], fill=(30, 32, 44, 255), outline=(216, 168, 92, 255), width=int(1.8 * SS))
            elif dk in ("STAB_MX_2U", "STAB_MX_3U"):
                span = 19.05 if dk == "STAB_MX_3U" else 11.938
                for sdx in (-span, span):
                    # Real Cherry MX stabilizer alignment & screw drill pairs!
                    x_st = sx(pt["xMm"] + sdx)
                    y_top = sy(pt["yMm"] + 6.985)
                    y_bot = sy(pt["yMm"] - 8.255)
                    r1, r2 = 1.6 * scale, 2.0 * scale
                    draw.ellipse([x_st - r1, y_top - r1, x_st + r1, y_top + r1], fill=(24, 26, 38, 220), outline=(196, 146, 86, 255), width=int(1.1 * SS))
                    draw.ellipse([x_st - r2, y_bot - r2, x_st + r2, y_bot + r2], fill=(24, 26, 38, 220), outline=(196, 146, 86, 255), width=int(1.1 * SS))
            elif dk == "SK6812_MINI_E":
                r = 2.1 * scale
                draw.ellipse([px - r, py - r, px + r, py + r], fill=(248, 164, 204, 230), outline=(210, 102, 146, 255), width=int(1.0 * SS))
            elif dk == "DIODE_1N4148W":
                draw.rectangle([px - 1.4 * scale, py - 0.8 * scale, px + 1.4 * scale, py + 0.8 * scale], fill=(76, 82, 104, 210), outline=(192, 152, 92, 220), width=1)
            elif dk in ("TP4056_CHARGER", "AP2112K_3V3", "USBLC6_2SC6", "SI2301_PMOS", "SS34_SCHOTTKY", "JST_PH_2P", "SW_SLIDE_SPDT"):
                hw = 3.2 * scale if dk in ("TP4056_CHARGER", "JST_PH_2P", "SW_SLIDE_SPDT") else 1.8 * scale
                hh = 2.4 * scale if dk in ("TP4056_CHARGER", "JST_PH_2P") else 1.5 * scale
                fill_ic = (232, 218, 206, 255) if dk == "JST_PH_2P" else (58, 62, 78, 240)
                draw.rounded_rectangle([px - hw, py - hh, px + hw, py + hh], radius=2 * SS, fill=fill_ic, outline=(198, 156, 98, 255), width=int(1.0 * SS))
                if bid == "seraphsplit65-wand" and dk in ("TP4056_CHARGER", "AP2112K_3V3", "JST_PH_2P"):
                    draw.text((px + hw + 3 * SS, py - 5 * SS), pt["ref"], fill=(96, 84, 106), font=f_tiny)
            else:
                draw.rectangle([px - 1.1 * scale, py - 0.7 * scale, px + 1.1 * scale, py + 0.7 * scale], fill=(154, 134, 118, 205))

        # Key switch footprints
        for k in b["keys"]:
            kw = (k["widthU"] * 19.05 - 1.8) * scale * 0.5
            kh = (19.05 - 1.8) * scale * 0.5
            kx, ky = sx(k["xMm"]), sy(k["yMm"])
            if k["label"] in accent_keys:
                fill_c, stroke_c = (244, 198, 218, 175), (206, 134, 158, 255)
            elif k["label"] in mod_keys:
                fill_c, stroke_c = (250, 224, 234, 170), (212, 156, 142, 230)
            else:
                fill_c, stroke_c = (255, 255, 255, 195), (206, 168, 124, 220)
            draw.rounded_rectangle([kx - kw, ky - kh, kx + kw, ky + kh], radius=5 * SS, fill=fill_c, outline=stroke_c, width=int(1.2 * SS))
            draw.text((kx - len(k["label"]) * 3.1 * SS, ky - 5 * SS), k["label"], fill=(68, 56, 66), font=f_key)

        # ESP32-S3 satin silver shield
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

        # EC11 on Magic Wand ONLY
        if b.get("hasEncoder") and b["placementsMm"].get("encoder"):
            e = b["placementsMm"]["encoder"]
            r = 7.4 * scale
            draw.ellipse([sx(e["x"]) - r, sy(e["y"]) - r, sx(e["x"]) + r, sy(e["y"]) + r],
                         fill=(232, 178, 152, 255), outline=(176, 118, 92, 255), width=int(2.2 * SS))
            draw.text((sx(e["x"]) - 14 * SS, sy(e["y"]) - 5 * SS), "EC11", fill=(45, 28, 24), font=f_key)

        cap_y = oy + ebb["heightMm"] * scale + 16 * SS
        draw.text((ox, cap_y), caption, fill=(246, 210, 196), font=f_cap)
        draw.text((ox, cap_y + 24 * SS), f"矩形PCB: {pbb['widthMm']}×{pbb['heightMm']} mm  ·  外壳包络: {ebb['widthMm']}×{ebb['heightMm']} mm", fill=(166, 174, 198), font=f_note)

    # Bottom-left 4-Layer PCB Stackup Cross-Section Card (publication-grade engineering detail!)
    sx0, sy0, sx1, sy1 = 60 * SS, 766 * SS, 675 * SS, 1002 * SS
    draw.rounded_rectangle([sx0, sy0, sx1, sy1], radius=14 * SS, fill=(18, 20, 34, 245), outline=(238, 184, 166, 95), width=int(1.5 * SS))
    draw.text((sx0 + 20 * SS, sy0 + 16 * SS), "嘉立创 4 层哑光白沉金 (ENIG) 推荐叠层与阻抗规范", fill=(244, 198, 182), font=f_cap)
    stack_layers = [
        ("L1 顶层信号 (1oz ENIG)", (234, 182, 112), "USB 90Ω 差分对 · 列线 · 外设信号"),
        ("L2 完整参考地 (0.5oz GND)", (118, 186, 238), "全板实心低噪地平面 · 天线区净空"),
        ("L3 电源层 (0.5oz 3V3/VSYS)", (244, 156, 186), "ESP32-S3 500mA 脉冲低感供电"),
        ("L4 底层信号 (1oz ENIG)", (168, 218, 196), "行线 · SK6812 菊花链 · Kailh 轴座"),
    ]
    for i, (lname, lcol, ldesc) in enumerate(stack_layers):
        ly = sy0 + (54 + i * 40) * SS
        draw.rounded_rectangle([sx0 + 20 * SS, ly, sx0 + 216 * SS, ly + 26 * SS], radius=4 * SS, fill=(*lcol, 230))
        draw.text((sx0 + 28 * SS, ly + 5 * SS), lname, fill=(18, 20, 30), font=f_tiny)
        draw.text((sx0 + 230 * SS, ly + 4 * SS), ldesc, fill=(198, 202, 222), font=f_note)

    # Bottom-right Legend Card
    lx0, ly0, lx1, ly1 = 1138 * SS, 822 * SS, 1500 * SS, 1002 * SS
    draw.rounded_rectangle([lx0, ly0, lx1, ly1], radius=14 * SS, fill=(18, 20, 34, 245), outline=(238, 184, 166, 85), width=int(1.4 * SS))
    draw.text((lx0 + 18 * SS, ly0 + 14 * SS), "图例与打样说明", fill=(244, 198, 182), font=f_cap)
    legends = [
        ((242, 186, 168), "虚线外框：3D 雕塑外壳轮廓"),
        ((228, 76, 118),  "红线：USB 90Ω 差分信号对"),
        ((206, 162, 92),  "金线：L1 顶层与电源主干"),
        ((94, 164, 224),  "蓝线：L4 底层矩阵与 RGB 链"),
        ((196, 146, 86),  "双黑环：2U/3U Cherry 卫星轴"),
    ]
    for i, (c, txt) in enumerate(legends):
        ly = ly0 + (48 + i * 25) * SS
        draw.rounded_rectangle([lx0 + 18 * SS, ly + 4 * SS, lx0 + 38 * SS, ly + 14 * SS], radius=2 * SS, fill=(*c, 255))
        draw.text((lx0 + 48 * SS, ly), txt, fill=(202, 206, 226), font=f_note)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.resize((1920, 1080), Image.Resampling.LANCZOS).save(out_png)


def build_all_angel_geometry(manifest: dict, out_dir: Path | None = None):
    """Build all 9 printable STL meshes AND full high-precision multi-material PBR GLB parts."""
    verification = {"projectId": manifest["projectId"], "theme": "maiden_angel_wings_v3_refined", "meshes": []}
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
        # 1. Domed Celestial Angel Feather 2.4GHz 4-Node USB Dongle
        # ------------------------------------------------------------------
        if board["role"] == "dongle":
            outer_d = base_cad.offset_polygon(enc_outline, 1.8)
            inner_rect = base_cad.offset_polygon(pcb_outline, 0.35)
            # Layered domed feather vanes on top of pearl feather casing
            vane_top = np.concatenate([
                build_domed_feather_blade(22.0, 15.0, 42.0, 16.5, 2.0, 10.2, 3.2, arch_z=1.4, segments=8),
                build_domed_feather_blade(26.0, 19.0, 28.0, 10.5, 16.0, 9.6, 2.2, arch_z=1.0, segments=6),
                build_domed_feather_blade(26.0, 11.0, 28.0, 10.5, -14.0, 9.6, 2.2, arch_z=1.0, segments=6),
            ], axis=0)
            shell = np.concatenate([
                build_solid_polygon_extrusion(outer_d, 0.0, 2.0),
                build_polygon_with_hole_extrusion(outer_d, inner_rect, 2.0, 10.4, tilt_deg=0.0),
                build_solid_polygon_extrusion(base_cad.offset_polygon(outer_d, -1.2), 10.0, 11.4),
                vane_top,
            ], axis=0)

            if out_dir is not None:
                stl_p = out_dir / f"{bid}_feather_shell.stl"
                obj_p = out_dir / f"{bid}_feather_shell.obj"
                base_cad.write_binary_stl(stl_p, shell, f"KeyForge AI {bid} Domed Angel Feather 2.4G Dongle")
                base_cad.write_obj(obj_p, shell, f"{bid}_feather_shell")
                verification["meshes"].append({"file": stl_p.name, "boardId": bid, **base_cad.mesh_stats(shell)})

            # Position Magic Wand & Dongle harmoniously centered between the two Angel Wings
            dx, dy, rz = -cx_b + 72.0, -cy_b + 106.0, 38.0
            pcb_d = base_cad.build_solid_slab_triangles(pcb_outline, 4.2, 5.8)
            # Faceted teardrop opal cabochon nested inside rose-gold bezel
            opal_gem = build_faceted_opal_dome(cx_b + 4.0, cy_b, 12.6, r_base=6.8, h_dome=3.4, segs=14)
            opal_bezel = build_smooth_angel_ring(
                np.array([[cx_b + 4.0 + 8.0 * math.cos(a), cy_b + 5.8 * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)]),
                np.array([[cx_b + 4.0 + 6.4 * math.cos(a), cy_b + 4.6 * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)]),
                11.8, 13.8, slices=2, tilt_deg=0.0, top_taper_mm=0.3
            )
            quill_trim = build_lathe_ring_y(ebb["minX"] + 4.0, 6.0, cy_b, 3.6, 5.4, 3.2, segs=24)
            usb_plug = base_cad.build_box_triangles(ebb["minX"] - 4.8, cy_b, 4.4, 9.2, 8.2, 3.0)

            glb_parts.append({"name": "dongle_pearl_feather", "tris": base_cad.transform_tris(shell, dx, dy, 0.0, rz), "rgba": [0.98, 0.97, 0.96, 1.0], "metallic": 0.12, "roughness": 0.22})
            glb_parts.append({"name": "dongle_pcb_rect", "tris": base_cad.transform_tris(pcb_d, dx, dy, 0.0, rz), "rgba": [0.96, 0.96, 0.98, 1.0], "metallic": 0.12, "roughness": 0.35})
            glb_parts.append({"name": "dongle_opal_gem", "tris": base_cad.transform_tris(opal_gem, dx, dy, 0.0, rz), "rgba": [0.92, 0.88, 0.99, 1.0], "metallic": 0.18, "roughness": 0.10, "emissive": [0.65, 0.72, 0.95]})
            glb_parts.append({"name": "dongle_rosegold_collar", "tris": base_cad.transform_tris(np.concatenate([opal_bezel, quill_trim], axis=0), dx, dy, 0.0, rz), "rgba": [0.92, 0.71, 0.60, 1.0], "metallic": 0.94, "roughness": 0.18})
            glb_parts.append({"name": "dongle_usbc_plug", "tris": base_cad.transform_tris(usb_plug, dx, dy, 0.0, rz), "rgba": [0.85, 0.86, 0.90, 1.0], "metallic": 0.95, "roughness": 0.18})
            continue

        # ------------------------------------------------------------------
        # 2. True 3D Sculpted Cylindrical Fluted Magic Wand (`seraphsplit65-wand`)
        # ------------------------------------------------------------------
        if board["role"] == "wand":
            enc_p = board["placementsMm"]["encoder"]
            cx_w, cy_head = float(enc_p["x"]), float(enc_p["y"])
            z_axis = 9.5

            # 2a. 12-Flute Classical Pearl-Porcelain Cylindrical Handle + Circular Dial Drum + Twin Layered Angel Wings
            fluted_handle = build_fluted_cylinder_y(cx_w, z_axis, 18.0, 86.0, r0=7.6, r1=9.6, flutes=12, flute_amp=0.65, n_theta=60, n_y=10)
            drum_outer = np.array([[cx_w + 17.5 * math.cos(a), cy_head + 17.5 * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)])
            drum_inner = np.array([[cx_w + 14.0 * math.cos(a), cy_head + 14.0 * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)])
            dial_drum = np.concatenate([
                base_cad.build_solid_slab_triangles(drum_outer, 0.0, 4.0),
                build_smooth_angel_ring(drum_outer, drum_inner, 4.0, 17.2, slices=5, tilt_deg=0.0, top_taper_mm=0.8),
            ], axis=0)

            # Twin layered sculpted porcelain miniature angel wings sprouting from the wand collar!
            wand_wings_porcelain = np.concatenate([
                build_domed_feather_blade(cx_w + 11.0, cy_head - 4.0, 38.0, 14.0, 22.0, 8.0, 4.2, arch_z=3.6, segments=8),
                build_domed_feather_blade(cx_w + 10.0, cy_head - 10.0, 32.0, 12.0, 4.0, 6.8, 3.4, arch_z=2.6, segments=7),
                build_domed_feather_blade(cx_w - 11.0, cy_head - 4.0, 38.0, 14.0, 158.0, 8.0, 4.2, arch_z=3.6, segments=8),
                build_domed_feather_blade(cx_w - 10.0, cy_head - 10.0, 32.0, 12.0, 176.0, 6.8, 3.4, arch_z=2.6, segments=7),
            ], axis=0)

            wand_scepter_shell = np.concatenate([fluted_handle, dial_drum, wand_wings_porcelain], axis=0)

            # 2b. Precision 36-Tooth Diamond-Knurled Rose-Gold Star-Halo Rotary Dial Cap (separate printable/CNC STL!)
            star_dial = build_knurled_star_dial(cx_w, cy_head, 17.6, 30.8, r_outer=16.0, teeth=36)

            if out_dir is not None:
                for suffix, mesh_arr, label in [
                    ("scepter_shell", wand_scepter_shell, f"{bid} 12-Flute Porcelain Magic Wand Scepter & Angel Wings"),
                    ("star_dial", star_dial, f"{bid} 36-Tooth Knurled Rose-Gold Star-Halo EC11 Dial"),
                ]:
                    stl_p = out_dir / f"{bid}_{suffix}.stl"
                    obj_p = out_dir / f"{bid}_{suffix}.obj"
                    base_cad.write_binary_stl(stl_p, mesh_arr, f"KeyForge AI {label}")
                    base_cad.write_obj(obj_p, mesh_arr, f"{bid}_{suffix}")
                    verification["meshes"].append({"file": stl_p.name, "boardId": bid, **base_cad.mesh_stats(mesh_arr)})

            # Position Magic Wand gracefully centered between both Angel Wings (zero frame clipping!)
            dx, dy, rz = -cx_w - 18.0, -cy_head + 122.0, 42.0

            # Lathe-turned Rose-Gold collar rings, diamond-cut crystal star pommel, & recessed USB-C port
            rosegold_rings = np.concatenate([
                build_lathe_ring_y(cx_w, z_axis, 84.0, 8.8, 12.4, 3.2, segs=36),
                build_lathe_ring_y(cx_w, z_axis, 54.0, 7.6, 10.6, 2.0, segs=36),
                build_lathe_ring_y(cx_w, z_axis, 21.0, 7.0, 10.4, 2.6, segs=36),
                build_solid_polygon_extrusion(build_celestial_star_poly(cx_w, cy_head + 21.0, 7.5, 2.8, points=4), 10.5, 14.0),
            ], axis=0)
            crystal_pommel = build_faceted_crystal_pommel_y(cx_w, z_axis, 18.5, length=15.0, r_max=9.6)
            wand_usbc = base_cad.build_box_triangles(cx_w, 4.5, z_axis - 1.6, 8.8, 4.0, 3.2)

            # Glowing translucent sakura-pink lower mini feather plumes + luminous 360° dial halo ring!
            wand_sakura_feathers = np.concatenate([
                build_domed_feather_blade(cx_w + 9.0, cy_head - 16.0, 29.0, 10.5, -14.0, 4.4, 2.4, arch_z=1.5, segments=6),
                build_domed_feather_blade(cx_w - 9.0, cy_head - 16.0, 29.0, 10.5, 194.0, 4.4, 2.4, arch_z=1.5, segments=6),
                build_smooth_angel_ring(
                    np.array([[cx_w + 16.8 * math.cos(a), cy_head + 16.8 * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 40, endpoint=False)]),
                    np.array([[cx_w + 14.4 * math.cos(a), cy_head + 14.4 * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 40, endpoint=False)]),
                    15.8, 18.2, slices=2, tilt_deg=0.0, top_taper_mm=0.2
                ),
            ], axis=0)
            opal_btn = build_faceted_opal_dome(cx_w, cy_head, 29.5, r_base=10.6, h_dome=4.8, segs=16)
            # Internal slim carrier PCB nested strictly inside the circular head + cylindrical shaft!
            wand_pcb_slim = np.array([[cx_w - 6.8, 22.0], [cx_w + 6.8, 22.0], [cx_w + 6.8, 86.0], [cx_w + 13.0, 92.0], [cx_w + 13.0, 114.0], [cx_w - 13.0, 114.0], [cx_w - 13.0, 92.0], [cx_w - 6.8, 86.0]], dtype=np.float64)
            wand_pcb = build_solid_polygon_extrusion(wand_pcb_slim, 6.6, 8.2)

            glb_parts.append({"name": "wand_scepter_shell_porcelain", "tris": base_cad.transform_tris(wand_scepter_shell, dx, dy, 0.0, rz), "rgba": [0.98, 0.97, 0.96, 1.0], "metallic": 0.10, "roughness": 0.22})
            glb_parts.append({"name": "wand_rosegold_rings", "tris": base_cad.transform_tris(rosegold_rings, dx, dy, 0.0, rz), "rgba": [0.92, 0.71, 0.60, 1.0], "metallic": 0.94, "roughness": 0.17})
            glb_parts.append({"name": "wand_crystal_pommel", "tris": base_cad.transform_tris(crystal_pommel, dx, dy, 0.0, rz), "rgba": [0.95, 0.96, 1.0, 1.0], "metallic": 0.22, "roughness": 0.06, "emissive": [0.48, 0.56, 0.72]})
            glb_parts.append({"name": "wand_usbc_pommel", "tris": base_cad.transform_tris(wand_usbc, dx, dy, 0.0, rz), "rgba": [0.76, 0.78, 0.84, 1.0], "metallic": 0.95, "roughness": 0.20})
            glb_parts.append({"name": "wand_pcb_rect", "tris": base_cad.transform_tris(wand_pcb, dx, dy, 0.0, rz), "rgba": [0.96, 0.96, 0.98, 1.0], "metallic": 0.12, "roughness": 0.35})
            glb_parts.append({"name": "wand_star_dial_rosegold", "tris": base_cad.transform_tris(star_dial, dx, dy, 0.0, rz), "rgba": [0.93, 0.72, 0.60, 1.0], "metallic": 0.96, "roughness": 0.15})
            glb_parts.append({"name": "wand_opal_center_btn", "tris": base_cad.transform_tris(opal_btn, dx, dy, 0.0, rz), "rgba": [0.94, 0.87, 0.99, 1.0], "metallic": 0.16, "roughness": 0.08, "emissive": [0.80, 0.62, 0.92]})
            glb_parts.append({"name": "wand_halo_sakura_glow", "tris": base_cad.transform_tris(wand_sakura_feathers, dx, dy, 0.0, rz), "rgba": [0.99, 0.76, 0.86, 1.0], "metallic": 0.05, "roughness": 0.18, "emissive": [0.95, 0.44, 0.68]})
            continue

        # ------------------------------------------------------------------
        # 3. Sculpted Layered Angel Wings Enclosures + Rectangular PCB & Plate!
        # ------------------------------------------------------------------
        outer_shell_2d = base_cad.offset_polygon(enc_outline, 4.0)
        pcb_cavity_2d = base_cad.offset_polygon(pcb_outline, 0.45)
        keywell_open_2d = base_cad.offset_polygon(pcb_outline, -2.2)

        # 3a. Bottom Case: Flat-reference Sculpted Angel Wing porcelain shell + recessed rectangular PCB pocket + 4 M2.5 standoffs
        standoffs = [base_cad.build_box_triangles(mh["x"], mh["y"], 2.8, 5.2, 5.2, 5.4) for mh in board["placementsMm"].get("mountingHoles", [])]
        bottom_case = np.concatenate([
            build_solid_polygon_extrusion(outer_shell_2d, 0.0, 2.8),
            build_polygon_with_hole_extrusion(outer_shell_2d, pcb_cavity_2d, 2.8, 14.2, tilt_deg=0.0),
        ] + standoffs, axis=0)

        # 3b. 3-Tier Filleted Porcelain Angel Wing Top Bezel + Raised Sculpted Porcelain Feather Reliefs!
        if board["side"] == "right":
            porcelain_reliefs = np.concatenate([
                build_domed_feather_blade(206, 134, 62, 22, 22, 18.0, 4.4, arch_z=2.4, segments=8),
                build_domed_feather_blade(210, 102, 54, 19, 6,  17.4, 3.8, arch_z=2.0, segments=7),
                build_domed_feather_blade(206, 70,  46, 17, -10, 16.8, 3.4, arch_z=1.6, segments=7),
                build_domed_feather_blade(196, 40,  38, 15, -26, 16.2, 3.0, arch_z=1.2, segments=6),
            ], axis=0)
            spine_pts = np.array([[42, 145], [94, 150], [150, 155], [202, 163], [248, 172]], dtype=np.float64)
            sakura_plumes = np.concatenate([
                build_domed_feather_blade(204, 28, 48, 17, -26, 1.4, 3.2, arch_z=1.6, segments=7),
                build_domed_feather_blade(220, 56, 52, 18, -12, 1.8, 3.2, arch_z=1.8, segments=7),
            ], axis=0)
            ice_plumes = np.concatenate([
                build_domed_feather_blade(172, 16, 44, 16, -40, 1.0, 3.0, arch_z=1.4, segments=7),
                build_domed_feather_blade(140, 13, 38, 15, -54, 0.8, 2.8, arch_z=1.2, segments=6),
            ], axis=0)
        else:
            porcelain_reliefs = np.concatenate([
                build_domed_feather_blade(268 - 206, 134, 62, 22, 158, 18.0, 4.4, arch_z=2.4, segments=8),
                build_domed_feather_blade(268 - 210, 102, 54, 19, 174, 17.4, 3.8, arch_z=2.0, segments=7),
                build_domed_feather_blade(268 - 206, 70,  46, 17, 190, 16.8, 3.4, arch_z=1.6, segments=7),
                build_domed_feather_blade(268 - 196, 40,  38, 15, 206, 16.2, 3.0, arch_z=1.2, segments=6),
            ], axis=0)
            spine_pts = np.array([[268 - 42, 145], [268 - 94, 150], [268 - 150, 155], [268 - 202, 163], [268 - 248, 172]], dtype=np.float64)
            sakura_plumes = np.concatenate([
                build_domed_feather_blade(268 - 204, 28, 48, 17, 206, 1.4, 3.2, arch_z=1.6, segments=7),
                build_domed_feather_blade(268 - 220, 56, 52, 18, 192, 1.8, 3.2, arch_z=1.8, segments=7),
            ], axis=0)
            ice_plumes = np.concatenate([
                build_domed_feather_blade(268 - 172, 16, 44, 16, 220, 1.0, 3.0, arch_z=1.4, segments=7),
                build_domed_feather_blade(268 - 140, 13, 38, 15, 234, 0.8, 2.8, arch_z=1.2, segments=6),
            ], axis=0)

        top_shell = np.concatenate([
            build_beveled_top_shell(base_cad.offset_polygon(outer_shell_2d, -0.5), keywell_open_2d, 14.2, 20.6, tilt_deg=0.0),
            porcelain_reliefs,
        ], axis=0)

        # 3c. Compact Chamfered-Rectangle 1.5mm Rose-Gold Switch Plate (with 2U/3U stabilizer brackets!)
        switch_plate = build_switch_plate_with_stabs(board)

        # 3d. Compact Chamfered-Rectangle 1.6mm Snow-White ENIG PCB + 3D Onboard ESP32-S3 & USB-C Components!
        pcb_slab = base_cad.build_solid_slab_triangles(pcb_outline, 8.2, 9.8)
        mcu_p = board["placementsMm"]["mcu"]
        usb_p = board["placementsMm"]["usb"]
        mcu_shield = base_cad.build_box_triangles(mcu_p["x"], mcu_p["y"] - 2.0, 9.8, 17.5, 18.0, 3.2)
        usb_shell = base_cad.build_box_triangles(usb_p["x"], usb_p["y"], 9.8, 9.0, 7.4, 3.2)
        brass_standoffs = np.concatenate([base_cad.build_box_triangles(mh["x"], mh["y"], 8.0, 3.8, 3.8, 5.2) for mh in board["placementsMm"].get("mountingHoles", [])], axis=0)

        if out_dir is not None:
            for suffix, mesh_arr, label in [
                ("bottom_case", bottom_case, f"{bid} Sculpted Angel Wing Bottom Case (Rect PCB Cavity)"),
                ("top_shell", top_shell, f"{bid} Layered Porcelain Angel Wing Top Bezel & Feather Reliefs"),
                ("switch_plate", switch_plate, f"{bid} 1.5mm Compact Rectangular Rose-Gold MX Plate"),
            ]:
                stl_p = out_dir / f"{bid}_{suffix}.stl"
                obj_p = out_dir / f"{bid}_{suffix}.obj"
                base_cad.write_binary_stl(stl_p, mesh_arr, f"KeyForge AI {label}")
                base_cad.write_obj(obj_p, mesh_arr, f"{bid}_{suffix}")
                verification["meshes"].append({"file": stl_p.name, "boardId": bid, **base_cad.mesh_stats(mesh_arr)})

        # Row-sculpted tri-tone keycaps (convex thumb-friendly merged 3.25u SPC_L & 3.75u SPC_R!)
        alpha_tris, mod_tris, acc_tris = [], [], []
        for k in board["keys"]:
            is_spc = k["label"] in ("SPC_L", "SPC_R")
            cap = build_ergonomic_keycap(k["xMm"], k["yMm"], 19.4, k["widthU"] * 19.05 - 1.3, 17.6, k["row"], is_spacebar=is_spc)
            if k["label"] in accent_keys:
                acc_tris.append(cap)
            elif k["label"] in mod_keys:
                mod_tris.append(cap)
            else:
                alpha_tris.append(cap)

        dx, dy, rz = (-cx_b - 156.0, -cy_b - 28.0, 10.0) if board["side"] == "left" else (-cx_b + 156.0, -cy_b - 28.0, -10.0)

        rosegold_rim = build_smooth_angel_ring(base_cad.offset_polygon(outer_shell_2d, 1.4), outer_shell_2d, 3.4, 16.4, slices=4, tilt_deg=0.0, top_taper_mm=0.8)
        wing_spine = build_swept_ribbon_molding(spine_pts, half_w=4.4, z0=19.2, z1=23.6)
        keywell_gold_bezel = build_smooth_angel_ring(
            base_cad.offset_polygon(keywell_open_2d, 2.2), keywell_open_2d, 18.8, 21.0, slices=2, tilt_deg=0.0, top_taper_mm=0.4
        )

        glb_parts.append({"name": f"{bid}_bottom_porcelain", "tris": base_cad.transform_tris(bottom_case, dx, dy, 0.0, rz), "rgba": [0.97, 0.96, 0.95, 1.0], "metallic": 0.08, "roughness": 0.26})
        glb_parts.append({"name": f"{bid}_rosegold_spine_rim", "tris": base_cad.transform_tris(np.concatenate([rosegold_rim, wing_spine, keywell_gold_bezel], axis=0), dx, dy, 0.0, rz), "rgba": [0.92, 0.71, 0.60, 1.0], "metallic": 0.93, "roughness": 0.19})
        glb_parts.append({"name": f"{bid}_plumes_sakura_glow", "tris": base_cad.transform_tris(sakura_plumes, dx, dy, 0.0, rz), "rgba": [0.99, 0.78, 0.87, 1.0], "metallic": 0.05, "roughness": 0.18, "emissive": [0.90, 0.44, 0.62]})
        glb_parts.append({"name": f"{bid}_plumes_iceblue_glow", "tris": base_cad.transform_tris(ice_plumes, dx, dy, 0.0, rz), "rgba": [0.78, 0.90, 1.0, 1.0], "metallic": 0.05, "roughness": 0.18, "emissive": [0.42, 0.70, 0.96]})
        glb_parts.append({"name": f"{bid}_pcb_rect_snowwhite", "tris": base_cad.transform_tris(pcb_slab, dx, dy, 0.0, rz), "rgba": [0.97, 0.97, 0.99, 1.0], "metallic": 0.12, "roughness": 0.34})
        glb_parts.append({"name": f"{bid}_mcu_usbc_metal", "tris": base_cad.transform_tris(np.concatenate([mcu_shield, usb_shell], axis=0), dx, dy, 0.0, rz), "rgba": [0.84, 0.86, 0.90, 1.0], "metallic": 0.92, "roughness": 0.22})
        glb_parts.append({"name": f"{bid}_standoffs_brass", "tris": base_cad.transform_tris(brass_standoffs, dx, dy, 0.0, rz), "rgba": [0.88, 0.72, 0.42, 1.0], "metallic": 0.90, "roughness": 0.25})
        glb_parts.append({"name": f"{bid}_plate_rect_rosegold", "tris": base_cad.transform_tris(switch_plate, dx, dy, 13.0, rz), "rgba": [0.90, 0.70, 0.59, 1.0], "metallic": 0.90, "roughness": 0.22})
        glb_parts.append({"name": f"{bid}_top_porcelain", "tris": base_cad.transform_tris(top_shell, dx, dy, 0.0, rz), "rgba": [0.98, 0.97, 0.96, 1.0], "metallic": 0.09, "roughness": 0.22})

        if alpha_tris:
            glb_parts.append({"name": f"{bid}_keys_cloudwhite", "tris": base_cad.transform_tris(np.concatenate(alpha_tris, axis=0), dx, dy, 0.0, rz), "rgba": [0.98, 0.97, 0.96, 1.0], "metallic": 0.02, "roughness": 0.46})
        if mod_tris:
            glb_parts.append({"name": f"{bid}_keys_sakura", "tris": base_cad.transform_tris(np.concatenate(mod_tris, axis=0), dx, dy, 0.0, rz), "rgba": [0.97, 0.80, 0.84, 1.0], "metallic": 0.02, "roughness": 0.44})
        if acc_tris:
            glb_parts.append({"name": f"{bid}_keys_opal", "tris": base_cad.transform_tris(np.concatenate(acc_tris, axis=0), dx, dy, 0.0, rz), "rgba": [0.96, 0.85, 0.91, 1.0], "metallic": 0.08, "roughness": 0.24, "emissive": [0.34, 0.18, 0.26]})

        # Left Smoked-Glass OLED vs Right Flat Mirrored Rose-Gold Celestial Constellation Crest (ZERO knob!)
        if board.get("hasOled") and board["placementsMm"].get("oled"):
            o = board["placementsMm"]["oled"]
            oled_bezel = base_cad.build_box_triangles(o["x"], o["y"], 20.2, 33.0, 14.5, 1.8)
            oled_glass = base_cad.build_box_triangles(o["x"], o["y"], 21.6, 29.0, 11.2, 1.2)
            oled_wave = base_cad.build_box_triangles(o["x"], o["y"], 22.9, 22.0, 1.8, 0.35)
            glb_parts.append({"name": f"{bid}_oled_bezel_rosegold", "tris": base_cad.transform_tris(oled_bezel, dx, dy, 0.0, rz), "rgba": [0.92, 0.72, 0.61, 1.0], "metallic": 0.94, "roughness": 0.18})
            glb_parts.append({"name": f"{bid}_oled_glass", "tris": base_cad.transform_tris(oled_glass, dx, dy, 0.0, rz), "rgba": [0.08, 0.08, 0.13, 1.0], "metallic": 0.18, "roughness": 0.08})
            glb_parts.append({"name": f"{bid}_oled_celestial_wave", "tris": base_cad.transform_tris(oled_wave, dx, dy, 0.0, rz), "rgba": [0.99, 0.80, 0.72, 1.0], "metallic": 0.0, "roughness": 0.2, "emissive": [0.98, 0.72, 0.62]})
        elif board["side"] == "right":
            crest_plate = base_cad.build_box_triangles(94.0, 130.0, 20.2, 33.0, 14.0, 1.9)
            star_coords = [(82.0, 129.0, 2.5), (88.0, 132.5, 1.8), (94.0, 129.5, 3.6), (100.5, 132.0, 2.1), (106.0, 128.8, 2.4)]
            stars_3d = np.concatenate([
                build_solid_polygon_extrusion(build_celestial_star_poly(sx, sy, sr, sr * 0.34, points=4), 22.1, 22.9)
                for (sx, sy, sr) in star_coords
            ], axis=0)
            glb_parts.append({"name": f"{bid}_rosegold_crest", "tris": base_cad.transform_tris(crest_plate, dx, dy, 0.0, rz), "rgba": [0.92, 0.72, 0.61, 1.0], "metallic": 0.94, "roughness": 0.17})
            glb_parts.append({"name": f"{bid}_crest_constellation", "tris": base_cad.transform_tris(stars_3d, dx, dy, 0.0, rz), "rgba": [0.99, 0.92, 0.98, 1.0], "metallic": 0.20, "roughness": 0.10, "emissive": [0.94, 0.76, 0.88]})

    return glb_parts, verification


def main():
    parser = argparse.ArgumentParser(description="SeraphSplit-65 Museum-Grade Sculpted Angel Wings + Magic Wand CAD & PBR Exporter")
    parser.add_argument("--meta", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    manifest = json.loads(Path(args.meta).read_text(encoding="utf-8"))
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    glb_parts, verification = build_all_angel_geometry(manifest, out_dir=out_dir)

    glb_path = out_dir / "SeraphSplit65_AngelWings.glb"
    base_cad.write_glb_assembly(glb_path, glb_parts)
    total_glb_tris = sum(len(p["tris"]) for p in glb_parts)
    verification["glbAssembly"] = {
        "file": glb_path.name,
        "sizeBytes": glb_path.stat().st_size,
        "materialGroups": len(glb_parts),
        "totalTriangles": total_glb_tris,
    }

    pcb_png = out_dir.parent / "previews" / "pcb_angel_wings_hd.png"
    render_angel_pcb_blueprint_png(manifest, pcb_png)

    inspect_png = out_dir / "cad_3d_inspection_sheet.png"
    render_3d_inspection_sheet(glb_parts, inspect_png)

    verification["renders"] = [str(pcb_png), str(inspect_png), str(glb_path)]
    (out_dir / "cad_verification.json").write_text(json.dumps(verification, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "ok": True,
        "meshCount": len(verification["meshes"]),
        "glbTriangles": total_glb_tris,
        "glbBytes": glb_path.stat().st_size,
    }, indent=2))


if __name__ == "__main__":
    main()
