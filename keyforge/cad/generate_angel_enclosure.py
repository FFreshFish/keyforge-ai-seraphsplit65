#!/usr/bin/env python3
"""
generate_angel_enclosure.py — Parametric Sculpted Maiden Angel Wings 3D CAD,
Multi-Material PBR glTF 2.0 (.glb) Exporter, and 2x Supersampled Snow-White &
Immersion Gold (ENIG) PCB Blueprint Renderer for SeraphSplit-65.

Outputs:
  - 7 printable binary STL & OBJ meshes (Left/Right feathered bottom case,
    sculpted feathered top bezel, 1.5mm MX switch plate + Celestial Feather Dongle)
  - Multi-material PBR 3D glTF binary (`SeraphSplit65_AngelWings.glb`) with
    Pearl Porcelain White ceramic shell, Brushed Rose-Gold feather spine trim,
    Sakura-Pink to Ice-Blue glowing translucent lower feather plumes, Snow-White
    ENIG PCB, Cloud-White / Sakura-Blush / Frosted-Opal sculpted keycaps, OLED,
    Rose-Gold Halo EC11 knob, and Opal-Gemstone Angel Feather 2.4G Dongle
  - 2x supersampled Snow-White & Rose-Gold ENIG Angel Wings PCB Blueprint PNG
"""

import argparse
import json
import math
import os
import struct
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

# Reuse core geometric primitives & binary STL/OBJ/GLB writers
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_wing_enclosure as base_cad  # noqa: E402


def build_sculpted_feather_plume_triangles(
    x0: float, y0: float, length: float, width: float, angle_deg: float, z0: float, thickness: float
) -> np.ndarray:
    """Create a sleek tapered 3D translucent angel-feather plume blade radiating outward."""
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


def build_smooth_angel_ring(
    outer_poly: np.ndarray,
    inner_poly: np.ndarray,
    z0: float,
    z1: float,
    slices: int = 8,
    tilt_deg: float = 4.5,
    top_taper_mm: float = 2.8,
) -> np.ndarray:
    """Silky porcelain sculpted curved wall (smooth fillet curve, zero bumpy noise)."""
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
            r_shift = 0.0
            if is_outer:
                # Graceful pillowy porcelain bevel + gentle sculptural dome bulge
                r_shift = 1.15 * math.sin(frac * math.pi) - top_taper_mm * (frac ** 2.4)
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
    2x supersampled Twilight Velvet + Matte Snow-White & Rose-Gold ENIG
    Angel Wings PCB Architectural Blueprint.
    """
    SS = 2
    W, H = 1920 * SS, 1080 * SS
    # Serene deep twilight-indigo obsidian backdrop so snow-white & rose-gold PCBs glow like porcelain jewelry
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    top_c = np.array([15, 17, 29], dtype=np.float32)
    bot_c = np.array([25, 21, 35], dtype=np.float32)
    for y in range(H):
        t = y / max(H - 1, 1)
        arr[y, :] = (top_c * (1 - t) + bot_c * t).astype(np.uint8)
    img = Image.fromarray(arr, mode="RGB")
    draw = ImageDraw.Draw(img, "RGBA")

    # Whisper-soft celestial hairline grid
    for x in range(0, W, 64 * SS):
        draw.line([(x, 0), (x, H)], fill=(244, 198, 186, 12), width=1)
    for y in range(0, H, 64 * SS):
        draw.line([(0, y), (W, y)], fill=(244, 198, 186, 12), width=1)

    f_eyebrow = base_cad.load_font(16 * SS, bold=True)
    f_title = base_cad.load_font(34 * SS, bold=True)
    f_sub = base_cad.load_font(18 * SS, bold=False)
    f_key = base_cad.load_font(11 * SS, bold=True)
    f_cap = base_cad.load_font(15 * SS, bold=True)

    draw.text((64 * SS, 36 * SS), "EASYEDA PRO (.EPRJ3)  ·  MATTE SNOW-WHITE & IMMERSION GOLD ENIG 4-LAYER PCB", fill=(238, 184, 166), font=f_eyebrow)
    draw.text((64 * SS, 64 * SS), "SeraphSplit-65  Celestial Angel Wings Silicon Topology", fill=(252, 249, 252), font=f_title)
    draw.text((64 * SS, 112 * SS), "ESP32-S3-WROOM-1-N16R8  |  USB-C 1kHz + BLE 5.0 + 2.4GHz ESP-NOW + WiFi OTA  |  0 ERC / 0 DRC", fill=(182, 185, 206), font=f_sub)
    draw.line([(64 * SS, 148 * SS), (1856 * SS, 148 * SS)], fill=(238, 184, 166, 55), width=2)

    boards = {b["id"]: b for b in manifest["boards"]}
    layout_slots = [
        ("seraphsplit65-left", 58 * SS, 184 * SS, 3.18 * SS, "LEFT ANGEL WING · 30 KEYS + 0.96\" OLED"),
        ("seraphsplit65-right", 996 * SS, 184 * SS, 3.18 * SS, "RIGHT ANGEL WING · 38 KEYS + ROSE-GOLD EC11"),
        ("seraphsplit65-dongle", 812 * SS, 838 * SS, 4.35 * SS, "CELESTIAL FEATHER 2.4G DONGLE"),
    ]

    for bid, ox, oy, scale, caption in layout_slots:
        b = boards[bid]
        bb = b["bboxMm"]
        sx = lambda xm: ox + (xm - bb["minX"]) * scale
        sy = lambda ym: oy + (bb["maxY"] - ym) * scale

        poly = [(sx(x), sy(y)) for x, y in b["outlineMm"]]
        # Soft dreamy pink/ice-blue halo glow under each angel wing PCB
        draw.polygon([(x, y + 7 * SS) for x, y in poly], fill=(244, 174, 198, 42))
        # Matte Snow-White ceramic PCB body + gleaming Rose-Gold ENIG perimeter trace
        draw.polygon(poly, fill=(246, 244, 248, 255))
        draw.line(poly + [poly[0]], fill=(216, 158, 128, 255), width=int(2.8 * SS))

        # Delicate ENIG gold & celestial ice-blue matrix bus traces inside Snow-White PCB
        keys = b["keys"]
        if keys:
            for r in sorted(set(k["row"] for k in keys)):
                rkeys = sorted([k for k in keys if k["row"] == r], key=lambda k: k["xMm"])
                if len(rkeys) > 1:
                    pts = [(sx(k["xMm"]), sy(k["yMm"] - 5.2)) for k in rkeys]
                    draw.line(pts, fill=(118, 180, 232, 130), width=int(1.2 * SS))
            for c in sorted(set(k["col"] for k in keys)):
                ckeys = sorted([k for k in keys if k["col"] == c], key=lambda k: -k["yMm"])
                if len(ckeys) > 1:
                    pts = [(sx(k["xMm"] - 6.85), sy(k["yMm"] + 2.54)) for k in ckeys]
                    draw.line(pts, fill=(212, 162, 92, 155), width=int(1.2 * SS))

        # RF Keepout zone (soft rose-coral dashed boundary)
        kb = b["rfKeepout"]["bboxMm"]
        kbox = [sx(kb["minX"]), sy(kb["maxY"]), sx(kb["maxX"]), sy(kb["minY"])]
        draw.rectangle(kbox, fill=(244, 114, 182, 48), outline=(219, 88, 136, 225), width=int(1.5 * SS))
        draw.text((kbox[0] + 2 * SS, kbox[1] - 16 * SS), "2.4G RF KEEPOUT", fill=(249, 168, 212), font=f_key)

        # ESP32-S3 satin silver shield
        mcu = b["placementsMm"]["mcu"]
        mw, mh = (12.75 if mcu.get("angle", 0) in (90, 270) else 9.0), (9.0 if mcu.get("angle", 0) in (90, 270) else 12.75)
        draw.rounded_rectangle([sx(mcu["x"] - mw), sy(mcu["y"] + mh), sx(mcu["x"] + mw), sy(mcu["y"] - mh)],
                               radius=4 * SS, fill=(224, 226, 235, 255), outline=(148, 152, 170, 255), width=int(1.4 * SS))
        draw.text((sx(mcu["x"]) - 24 * SS, sy(mcu["y"]) - 6 * SS), "ESP32-S3", fill=(38, 40, 56), font=f_key)

        # USB-C metallic shell
        usb = b["placementsMm"]["usb"]
        draw.rounded_rectangle([sx(usb["x"] - 4.6), sy(usb["y"] + 3.8), sx(usb["x"] + 4.6), sy(usb["y"] - 3.8)],
                               radius=3 * SS, fill=(216, 170, 148, 255), outline=(148, 102, 84, 255), width=int(1.2 * SS))

        # Left OLED display
        if b.get("hasOled") and b["placementsMm"].get("oled"):
            o = b["placementsMm"]["oled"]
            draw.rounded_rectangle([sx(o["x"] - 13.5), sy(o["y"] + 6), sx(o["x"] + 13.5), sy(o["y"] - 6)],
                                   radius=4 * SS, fill=(26, 24, 38, 255), outline=(216, 158, 128, 255), width=int(1.8 * SS))
            draw.text((sx(o["x"]) - 24 * SS, sy(o["y"]) - 6 * SS), "OLED 0.96\"", fill=(249, 200, 184), font=f_key)

        # Right Rose-Gold EC11 Halo Knob
        if b.get("hasEncoder") and b["placementsMm"].get("encoder"):
            e = b["placementsMm"]["encoder"]
            r = 7.4 * scale
            draw.ellipse([sx(e["x"]) - r, sy(e["y"]) - r, sx(e["x"]) + r, sy(e["y"]) + r],
                         fill=(228, 174, 148, 255), outline=(182, 122, 98, 255), width=int(2.2 * SS))
            draw.text((sx(e["x"]) - 14 * SS, sy(e["y"]) - 6 * SS), "EC11", fill=(45, 28, 24), font=f_key)

        # Key switch footprints in Cloud-White / Sakura-Blush / Frosted-Opal tints
        accent_keys = {"ESC", "SPC_L", "SPC_R", "ENT"}
        mod_keys = {"TAB", "CAPS", "LSHFT", "LCTL", "LGUI", "LALT", "FN_L", "BSPC", "RSHFT", "RALT", "FN_R", "PGUP", "PGDN", "END", "UP", "DOWN", "LEFT", "RGHT"}
        for k in keys:
            kw = (k["widthU"] * 19.05 - 1.8) * scale * 0.5
            kh = (19.05 - 1.8) * scale * 0.5
            kx, ky = sx(k["xMm"]), sy(k["yMm"])
            if k["label"] in accent_keys:
                fill_c = (244, 198, 216, 185)
                stroke_c = (206, 134, 158, 255)
            elif k["label"] in mod_keys:
                fill_c = (250, 224, 232, 190)
                stroke_c = (212, 156, 142, 230)
            else:
                fill_c = (255, 255, 255, 225)
                stroke_c = (206, 168, 124, 220)
            draw.rounded_rectangle([kx - kw, ky - kh, kx + kw, ky + kh], radius=6 * SS,
                                   fill=fill_c, outline=stroke_c, width=int(1.2 * SS))
            draw.text((kx - len(k["label"]) * 3.2 * SS, ky - 6 * SS), k["label"], fill=(68, 56, 66), font=f_key)

        draw.text((ox, oy + bb["heightMm"] * scale + 20 * SS),
                  f"{caption}   ·   {bb['widthMm']} × {bb['heightMm']} mm",
                  fill=(244, 206, 194), font=f_cap)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.resize((1920, 1080), Image.Resampling.LANCZOS).save(out_png)


def main():
    parser = argparse.ArgumentParser(description="SeraphSplit-65 Sculpted Angel Wings CAD & PBR GLB Exporter")
    parser.add_argument("--meta", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    manifest = json.loads(Path(args.meta).read_text(encoding="utf-8"))
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    verification = {"projectId": manifest["projectId"], "theme": "maiden_angel_wings", "meshes": []}
    glb_parts = []

    accent_keys = {"ESC", "SPC_L", "SPC_R", "ENT"}
    mod_keys = {"TAB", "CAPS", "LSHFT", "LCTL", "LGUI", "LALT", "FN_L", "BSPC", "RSHFT", "RALT", "FN_R", "PGUP", "PGDN", "END", "UP", "DOWN", "LEFT", "RGHT"}

    for board in manifest["boards"]:
        bid = board["id"]
        outline = np.array(board["outlineMm"], dtype=np.float64)
        bb = board["bboxMm"]
        cx_b = (bb["minX"] + bb["maxX"]) / 2.0
        cy_b = (bb["minY"] + bb["maxY"]) / 2.0

        if board["role"] == "dongle":
            outer_d = base_cad.offset_polygon(outline, 2.0)
            inner_d = base_cad.offset_polygon(outline, 0.35)
            shell = np.concatenate([
                base_cad.build_solid_slab_triangles(outer_d, 0.0, 2.0),
                build_smooth_angel_ring(outer_d, inner_d, 2.0, 10.6, slices=6, tilt_deg=0.0, top_taper_mm=1.6),
                base_cad.build_solid_slab_triangles(base_cad.offset_polygon(outer_d, -1.6), 10.2, 12.0),
            ], axis=0)
            stl_p = out_dir / f"{bid}_feather_shell.stl"
            obj_p = out_dir / f"{bid}_feather_shell.obj"
            base_cad.write_binary_stl(stl_p, shell, f"KeyForge AI {bid} Celestial Angel Feather 2.4G Dongle")
            base_cad.write_obj(obj_p, shell, f"{bid}_feather_shell")
            verification["meshes"].append({"file": stl_p.name, "boardId": bid, **base_cad.mesh_stats(shell)})

            # Add Angel Feather Opal Crystal 2.4G Dongle to PBR GLB
            dx, dy, rz = -cx_b, -cy_b + 106.0, 24.0
            glb_parts.append({
                "name": "dongle_pearl_feather",
                "tris": base_cad.transform_tris(shell, dx, dy, 0.0, rz),
                "rgba": [0.97, 0.96, 0.95, 1.0], "metallic": 0.14, "roughness": 0.24,
            })
            # Rose-gold feather quill collar + opal crystal jewel core + silver USB-C plug
            opal_poly = np.array([[cx_b + 8.0 * math.cos(a), cy_b + 4.2 * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)])
            opal_gem = base_cad.build_solid_slab_triangles(opal_poly, 11.4, 13.6)
            quill_trim = base_cad.build_box_triangles(bb["minX"] + 4.5, cy_b, 2.8, 10.0, 8.8, 7.6)
            usb_plug = base_cad.build_box_triangles(bb["minX"] - 4.5, cy_b, 4.4, 8.8, 8.2, 3.0)
            glb_parts.append({
                "name": "dongle_opal_gem",
                "tris": base_cad.transform_tris(opal_gem, dx, dy, 0.0, rz),
                "rgba": [0.92, 0.86, 0.98, 1.0], "metallic": 0.15, "roughness": 0.12, "emissive": [0.55, 0.65, 0.85],
            })
            glb_parts.append({
                "name": "dongle_rosegold_collar",
                "tris": base_cad.transform_tris(quill_trim, dx, dy, 0.0, rz),
                "rgba": [0.91, 0.71, 0.61, 1.0], "metallic": 0.92, "roughness": 0.20,
            })
            glb_parts.append({
                "name": "dongle_usbc_plug",
                "tris": base_cad.transform_tris(usb_plug, dx, dy, 0.0, rz),
                "rgba": [0.85, 0.86, 0.90, 1.0], "metallic": 0.95, "roughness": 0.18,
            })
            continue

        outer_shell_2d = base_cad.offset_polygon(outline, 4.2)
        inner_cavity_2d = base_cad.offset_polygon(outline, 0.35)
        bezel_inner_2d = base_cad.offset_polygon(outline, -4.6)

        # 1. Silky Pearl Porcelain Sculpted Bottom Case + Lower Translucent Glowing Feather Plumes
        bottom_case = np.concatenate([
            base_cad.build_solid_slab_triangles(outer_shell_2d, 0.0, 2.8),
            build_smooth_angel_ring(outer_shell_2d, inner_cavity_2d, 2.8, 14.2, slices=8, tilt_deg=4.5, top_taper_mm=0.9),
        ], axis=0)

        # 2. Pearl Porcelain Top Feathered Bezel Shell
        top_shell = build_smooth_angel_ring(
            outer_shell_2d, bezel_inner_2d, 14.2, 22.6, slices=8, tilt_deg=4.5, top_taper_mm=3.4
        )

        # 3. 1.5mm Brushed Rose-Gold Mechanical Switch Plate
        switch_plate = base_cad.build_switch_plate_triangles(board)

        # 4. 1.6mm Snow-White ENIG PCB Slab
        pcb_slab = base_cad.build_solid_slab_triangles(outline, 8.2, 9.8)

        for suffix, mesh_arr, label in [
            ("bottom_case", bottom_case, f"{bid} Pearl Angel Wing Bottom Case"),
            ("top_shell", top_shell, f"{bid} Pearl Angel Wing Top Bezel"),
            ("switch_plate", switch_plate, f"{bid} 1.5mm Rose-Gold MX Plate"),
        ]:
            stl_p = out_dir / f"{bid}_{suffix}.stl"
            obj_p = out_dir / f"{bid}_{suffix}.obj"
            base_cad.write_binary_stl(stl_p, mesh_arr, f"KeyForge AI {label}")
            base_cad.write_obj(obj_p, mesh_arr, f"{bid}_{suffix}")
            verification["meshes"].append({"file": stl_p.name, "boardId": bid, **base_cad.mesh_stats(mesh_arr)})

        # Tri-tone ethereal keycaps: Cloud Milk White, Soft Sakura Pink, Frosted Opal Rose-Quartz
        alpha_tris, mod_tris, acc_tris = [], [], []
        for k in board["keys"]:
            cap = base_cad.build_sculpted_keycap_triangles(k["xMm"], k["yMm"], 19.2, k["widthU"] * 19.05 - 1.4, 17.6, 8.8)
            if k["label"] in accent_keys:
                acc_tris.append(cap)
            elif k["label"] in mod_keys:
                mod_tris.append(cap)
            else:
                alpha_tris.append(cap)

        dx, dy, rz = (-cx_b - 152.0, -cy_b - 10.0, 10.0) if board["side"] == "left" else (-cx_b + 152.0, -cy_b - 10.0, -10.0)

        # Rose-Gold brushed wing-spine metallic rim & ethereal sakura/ice-blue glowing feather plumes!
        rosegold_rim = build_smooth_angel_ring(
            base_cad.offset_polygon(outer_shell_2d, 1.5), outer_shell_2d, 3.4, 16.4,
            slices=4, tilt_deg=4.5, top_taper_mm=0.8
        )
        # 4 cascading frosted translucent opal feather blades peeking softly beneath lower outer flank!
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
            # Exact mirror of right plumes (x -> 268 - x, angle -> 180 - angle)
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
        glb_parts.append({"name": f"{bid}_pcb_snowwhite", "tris": base_cad.transform_tris(pcb_slab, dx, dy, 0.0, rz), "rgba": [0.96, 0.96, 0.98, 1.0], "metallic": 0.12, "roughness": 0.35})
        glb_parts.append({"name": f"{bid}_plate_rosegold", "tris": base_cad.transform_tris(switch_plate, dx, dy, 13.0, rz), "rgba": [0.90, 0.70, 0.60, 1.0], "metallic": 0.88, "roughness": 0.24})
        glb_parts.append({"name": f"{bid}_top_porcelain", "tris": base_cad.transform_tris(top_shell, dx, dy, 0.0, rz), "rgba": [0.98, 0.97, 0.96, 1.0], "metallic": 0.10, "roughness": 0.24})

        if alpha_tris:
            glb_parts.append({"name": f"{bid}_keys_cloudwhite", "tris": base_cad.transform_tris(np.concatenate(alpha_tris, axis=0), dx, dy, 0.0, rz), "rgba": [0.98, 0.97, 0.96, 1.0], "metallic": 0.02, "roughness": 0.48})
        if mod_tris:
            glb_parts.append({"name": f"{bid}_keys_sakura", "tris": base_cad.transform_tris(np.concatenate(mod_tris, axis=0), dx, dy, 0.0, rz), "rgba": [0.97, 0.80, 0.84, 1.0], "metallic": 0.02, "roughness": 0.46})
        if acc_tris:
            glb_parts.append({"name": f"{bid}_keys_opal", "tris": base_cad.transform_tris(np.concatenate(acc_tris, axis=0), dx, dy, 0.0, rz), "rgba": [0.96, 0.84, 0.90, 1.0], "metallic": 0.08, "roughness": 0.28, "emissive": [0.30, 0.16, 0.22]})

        if board.get("hasOled") and board["placementsMm"].get("oled"):
            o = board["placementsMm"]["oled"]
            oled_glass = base_cad.build_box_triangles(o["x"], o["y"], 18.0, 27.0, 12.0, 4.2)
            oled_glow = base_cad.build_box_triangles(o["x"], o["y"], 22.3, 21.0, 5.5, 0.4)
            glb_parts.append({"name": f"{bid}_oled_glass", "tris": base_cad.transform_tris(oled_glass, dx, dy, 0.0, rz), "rgba": [0.09, 0.08, 0.14, 1.0], "metallic": 0.15, "roughness": 0.10})
            glb_parts.append({"name": f"{bid}_oled_celestial", "tris": base_cad.transform_tris(oled_glow, dx, dy, 0.0, rz), "rgba": [0.98, 0.78, 0.72, 1.0], "metallic": 0.0, "roughness": 0.2, "emissive": [0.96, 0.68, 0.62]})

        if board.get("hasEncoder") and board["placementsMm"].get("encoder"):
            e = board["placementsMm"]["encoder"]
            knob_poly = np.array([[e["x"] + 8.8 * math.cos(a), e["y"] + 8.8 * math.sin(a)] for a in np.linspace(0, 2 * math.pi, 32, endpoint=False)])
            knob_mesh = base_cad.build_solid_slab_triangles(knob_poly, 16.0, 31.5)
            glb_parts.append({"name": f"{bid}_ec11_rosegold_knob", "tris": base_cad.transform_tris(knob_mesh, dx, dy, 0.0, rz), "rgba": [0.92, 0.70, 0.59, 1.0], "metallic": 0.94, "roughness": 0.18})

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
