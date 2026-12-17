#!/usr/bin/env python3
"""
render_motion_video.py (V2 Editorial Edition) — Apple Keynote & Teenage Engineering
inspired 1920x1080 30fps H.264 + AAC Hardware Launch Film for KeyForge AI x WingSplit-65.

Features:
  - Seamless 18-frame crossfade dissolves between all 6 acts (zero harsh cuts)
  - Full-bleed CMF studio photography (Hero, Macro, Apple-style Exploded View)
  - 2x supersampled Obsidian-Black & Immersion-Gold ENIG .eprj3 PCB blueprint
  - Minimalist Linear-style dark-glass Case 3 ECO & self-healing scan animation
  - Warm ambient stereo lo-fi electronic synth soundtrack + subtle transition swells
"""

import argparse
import math
import os
import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

ROOT = Path(__file__).resolve().parents[1]
W, H = 1920, 1080
FPS = 30
TOTAL_SEC = 42
TOTAL_FRAMES = FPS * TOTAL_SEC  # 1260 frames
XFADE = 18  # 0.6s smooth crossfade dissolve between acts


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def ease_in_out_sine(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return -(math.cos(math.pi * t) - 1.0) / 2.0


def load_font(size: int, bold: bool = False):
    candidates = [
        "C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/consolab.ttf" if bold else "C:/Windows/Fonts/consola.ttf",
    ]
    for c in candidates:
        if os.path.exists(c):
            try:
                return ImageFont.truetype(c, size)
            except Exception:
                pass
    return ImageFont.load_default()


def load_fonts():
    return {
        "display": load_font(78, bold=True),
        "h1": load_font(44, bold=True),
        "h2": load_font(28, bold=True),
        "body": load_font(22, bold=False),
        "eyebrow": load_font(17, bold=True),
        "small": load_font(17, bold=False),
        "mono": load_font(18, bold=False),
        "mono_b": load_font(19, bold=True),
    }


def synthesize_audio_wav(out_wav: Path, duration_sec: float):
    """Warm stereo ambient electronic keynote score (cinematic pad + soft pulse + subtle swells)."""
    sr = 44100
    n = int(sr * duration_sec)
    t = np.linspace(0, duration_sec, n, endpoint=False, dtype=np.float64)

    # Warm rich Rhodes/ambient chord voicing (Fmaj9 -> Em7 -> Dm9 -> Cmaj9)
    chords = [
        [174.61, 220.00, 261.63, 329.63, 392.00],
        [164.81, 196.00, 246.94, 293.66, 392.00],
        [146.83, 174.61, 220.00, 261.63, 329.63],
        [130.81, 196.00, 246.94, 293.66, 329.63],
    ]
    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)
    chord_len = 7.0
    for idx in range(int(math.ceil(duration_sec / chord_len))):
        freqs = chords[idx % len(chords)]
        i0 = int(idx * chord_len * sr)
        i1 = min(n, int((idx + 1) * chord_len * sr))
        lt = t[i0:i1] - idx * chord_len
        env = np.minimum(1.0, lt / 0.8) * np.minimum(1.0, (chord_len - lt) / 1.0)
        l_sig = sum(np.sin(2 * math.pi * (f * 1.0012) * lt) * (0.20 / (k + 1) ** 0.5) for k, f in enumerate(freqs))
        r_sig = sum(np.sin(2 * math.pi * (f * 0.9988) * lt) * (0.20 / (k + 1) ** 0.5) for k, f in enumerate(freqs))
        left[i0:i1] += l_sig * env * 0.36
        right[i0:i1] += r_sig * env * 0.36

    # Gentle warm sub pulse at 96 BPM (1.6 beats/s)
    bp = (t * 1.6) % 1.0
    sub_pulse = np.sin(2 * math.pi * (52.0 + 48.0 * np.exp(-bp * 18.0)) * bp) * np.exp(-bp * 9.0) * 0.22
    # Delicate Rhodes glass bell plucks
    step = (t * 3.2).astype(int)
    melody = np.array([523.25, 659.25, 587.33, 440.00, 523.25, 783.99, 659.25, 587.33])
    mf = melody[step % len(melody)]
    menv = np.exp(-((t * 3.2) % 1.0) * 7.5) * 0.065
    bell_l = np.sin(2 * math.pi * mf * t) * menv
    bell_r = np.sin(2 * math.pi * mf * 1.002 * t + 0.4) * menv

    # Soft harmonic act-transition swells at 7s, 14s, 21s, 28s, 35s
    swell = np.zeros(n, dtype=np.float64)
    for ts in [0.15, 7.0, 14.0, 21.0, 28.0, 35.0]:
        i0 = int(ts * sr)
        i1 = min(n, int((ts + 1.4) * sr))
        if i1 > i0:
            lt = t[i0:i1] - ts
            swell[i0:i1] += (np.sin(2 * math.pi * 587.33 * lt) + 0.4 * np.sin(2 * math.pi * 880.0 * lt)) * np.exp(-lt * 4.0) * 0.09

    fade_in = np.minimum(1.0, t / 0.9)
    fade_out = np.minimum(1.0, np.maximum(0.0, (duration_sec - t) / 2.2))
    l_mix = np.clip((left + sub_pulse + bell_l + swell) * fade_in * fade_out, -0.92, 0.92)
    r_mix = np.clip((right + sub_pulse + bell_r + swell) * fade_in * fade_out, -0.92, 0.92)

    stereo = np.empty((n, 2), dtype=np.int16)
    stereo[:, 0] = (l_mix * 32767.0).astype(np.int16)
    stereo[:, 1] = (r_mix * 32767.0).astype(np.int16)

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(stereo.tobytes())


def fit_cover(img: Image.Image, tw: int, th: int) -> Image.Image:
    iw, ih = img.size
    scale = max(tw / iw, th / ih)
    nw, nh = int(round(iw * scale)), int(round(ih * scale))
    res = img.resize((nw, nh), Image.Resampling.LANCZOS)
    x0 = (nw - tw) // 2
    y0 = (nh - th) // 2
    return res.crop((x0, y0, x0 + tw, y0 + th))


def ken_burns(img: Image.Image, zoom: float, cx_norm: float = 0.5, cy_norm: float = 0.5) -> Image.Image:
    iw, ih = img.size
    cw = max(1, int(iw / zoom))
    ch = max(1, int(ih / zoom))
    x0 = max(0, min(iw - cw, int(iw * cx_norm - cw / 2)))
    y0 = max(0, min(ih - ch, int(ih * cy_norm - ch / 2)))
    return img.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.Resampling.BILINEAR)


def make_gradient_mask(height: int, top_alpha: int, bot_alpha: int) -> Image.Image:
    grad = np.zeros((height, 1, 4), dtype=np.uint8)
    for y in range(height):
        u = y / max(height - 1, 1)
        if u < 0.34:
            a = int(top_alpha * ((1.0 - u / 0.34) ** 1.6))
        elif u > 0.76:
            a = int(bot_alpha * (((u - 0.76) / 0.24) ** 1.4))
        else:
            a = 0
        grad[y, 0] = [9, 9, 11, a]
    return Image.fromarray(np.repeat(grad, W, axis=1), mode="RGBA")


def draw_editorial_footer(draw: ImageDraw.ImageDraw, frame_idx: int, chapter: str, fonts: dict, tag: str = ""):
    frac = frame_idx / max(TOTAL_FRAMES - 1, 1)
    # Ultra-thin 3px warm gold progress hairline
    draw.rectangle([0, H - 3, W, H], fill=(39, 39, 42, 200))
    draw.rectangle([0, H - 3, int(W * frac), H], fill=(229, 185, 92, 255))
    draw.text((56, H - 40), chapter, fill=(161, 161, 170), font=fonts["small"])
    if tag:
        draw.text((W - 430, H - 40), tag, fill=(217, 155, 42), font=fonts["small"])


def render_act1_hero(f: int, lf: int, hero_hd: Image.Image, vignette: Image.Image, fonts: dict) -> Image.Image:
    """0s - 7s: Apple Keynote Hero Reveal with slow push-in and whisper-clean editorial typography."""
    t = lf / 210.0
    zoom = 1.01 + 0.08 * ease_in_out_sine(t)
    frame = ken_burns(hero_hd, zoom=zoom, cx_norm=0.50, cy_norm=0.54)
    # Fade up from deep obsidian darkness in first 0.8s
    if lf < 24:
        frame = ImageEnhance.Brightness(frame).enhance(ease_out_cubic(lf / 24.0))
    frame = Image.alpha_composite(frame.convert("RGBA"), vignette).convert("RGB")
    draw = ImageDraw.Draw(frame, "RGBA")

    p1 = ease_out_cubic(max(0.0, (lf - 14) / 30.0))
    p2 = ease_out_cubic(max(0.0, (lf - 30) / 30.0))

    if lf > 12:
        dy = int((1.0 - p1) * 26)
        a1 = int(255 * p1)
        draw.text((72, 48 + dy), "KEYFORGE AI  ×  #嘉立创EDA AI生态热身赛", fill=(229, 185, 92, a1), font=fonts["eyebrow"])
        draw.text((72, 76 + dy), "WingSplit-65", fill=(250, 247, 242, a1), font=fonts["display"])
    if lf > 28:
        dy2 = int((1.0 - p2) * 18)
        a2 = int(235 * p2)
        draw.text((74, 174 + dy2), "酥脆双翼 · 65% 炸鸡翅分体四模无线机械键盘", fill=(228, 228, 231, a2), font=fonts["h2"])
        draw.text((74, 214 + dy2), "USB-C 1kHz   ·   Bluetooth 5.0   ·   2.4GHz ESP-NOW   ·   WiFi WebUI & OTA",
                  fill=(161, 161, 170, a2), font=fonts["small"])

    draw_editorial_footer(draw, f, "01 / 06   INDUSTRIAL DESIGN CMF CONCEPT", fonts, "KeyForge AI · AI Agent 赛道")
    return frame


def render_act2_macro_cli(f: int, lf: int, macro_hd: Image.Image, fonts: dict) -> Image.Image:
    """7s - 14s: Editorial Split-Screen — Left CMF Macro Craftsmanship, Right Live .eprj3 Silicon Synthesis."""
    t = lf / 210.0
    canvas = Image.new("RGB", (W, H), (9, 9, 11))

    # Left 920px: Smooth subtle pan across studio macro photography
    zoom = 1.06 + 0.07 * ease_in_out_sine(t)
    crop_m = ken_burns(macro_hd, zoom=zoom, cx_norm=0.45 + 0.10 * t, cy_norm=0.52).crop((220, 0, 1140, H))
    canvas.paste(crop_m, (0, 0))

    draw = ImageDraw.Draw(canvas, "RGBA")
    # Smooth gradient feather blending macro photo into obsidian panel
    for x in range(740, 920):
        a = int(255 * ((x - 740) / 180.0) ** 1.4)
        draw.line([(x, 0), (x, H)], fill=(9, 9, 11, a), width=1)
    draw.line([(920, 68), (920, H - 72)], fill=(39, 39, 42, 220), width=1)

    # Right editorial silicon synthesis panel
    rx = 975
    draw.text((rx, 72), "02  ·  FROM NATURAL LANGUAGE TO .EPRJ3 SILICON", fill=(217, 155, 42), font=fonts["eyebrow"])
    draw.text((rx, 104), "一句话直出可编辑嘉立创工程", fill=(250, 247, 242), font=fonts["h1"])
    draw.text((rx, 168), "原生写入 .eprj3 / .esch2 / .epcb2，同步通过嘉立创官方 validate.js 核验", fill=(161, 161, 170), font=fonts["small"])

    # Clean glass CLI box
    draw.rounded_rectangle([rx, 224, W - 64, 895], radius=16, fill=(16, 17, 21, 255), outline=(39, 39, 42, 255), width=1)
    draw.line([(rx, 272), (W - 64, 272)], fill=(39, 39, 42, 255), width=1)
    draw.ellipse([rx + 22, 242, rx + 34, 254], fill=(113, 113, 122))
    draw.ellipse([rx + 42, 242, rx + 54, 254], fill=(113, 113, 122))
    draw.ellipse([rx + 62, 242, rx + 74, 254], fill=(217, 155, 42))
    draw.text((rx + 96, 238), "keyforge-ai  —  node keyforge/cli.js generate-all", fill=(161, 161, 170), font=fonts["small"])

    lines = [
        (6,   "$ node keyforge/cli.js generate-all", (250, 204, 21)),
        (22,  "  [geometry]  Sculpting iconic chicken-wing & drumstick outlines", (161, 161, 170)),
        (36,  "              Left Wing  : 30 MX keys + OLED (184.6 x 160.7 mm)", (228, 228, 231)),
        (50,  "              Right Wing : 38 MX keys + EC11 (230.4 x 161.7 mm)", (228, 228, 231)),
        (64,  "              Dongle 2.4 : Mini Drumstick    (56.7 x 28.9 mm)", (228, 228, 231)),
        (82,  "  [architect] ESP32-S3-WROOM-1-N16R8 safe pin synthesis", (161, 161, 170)),
        (96,  "              Blocked Octal PSRAM IO35-37 & Strapping IO0/3/45/46", (125, 211, 252)),
        (110, "              4-Layer ENIG + 2.4GHz RF_ANT_KEEPOUT across L1/L2/L15/L16", (125, 211, 252)),
        (128, "  [eprj3]     Emitting 5 native EasyEDA Pro .eprj3 projects...", (161, 161, 170)),
        (144, "  [firmware]  Auto-synced keyforge_pins_*.h from .epcb2 PAD_NET", (250, 204, 21)),
        (160, "  [official]  EasyEDA easyeda-eprj3-skill/scripts/validate.js:", (228, 228, 231)),
        (170, "    PASS  wingsplit65-left.eprj3     OK (0 errors, 0 warnings)", (52, 211, 153)),
        (178, "    PASS  wingsplit65-right.eprj3    OK (0 errors, 0 warnings)", (52, 211, 153)),
        (186, "    PASS  wingsplit65-dongle.eprj3   OK (0 errors, 0 warnings)", (52, 211, 153)),
        (194, "    PASS  crispypad12.eprj3          OK (0 errors, 0 warnings)", (52, 211, 153)),
    ]
    ly = 296
    for sf, txt, col in lines:
        if lf >= sf:
            draw.text((rx + 24, ly), txt, fill=col, font=fonts["mono"])
            ly += 38

    draw.text((48, H - 90), "CMF Detail · Brushed Champagne-Gold EC11 + Bone-Tip 2.4G Dongle", fill=(228, 228, 231, 215), font=fonts["small"])
    draw_editorial_footer(draw, f, "02 / 06   REAL-TIME .EPRJ3 GENERATION & OFFICIAL VALIDATOR", fonts, "#嘉立创EDA AI生态热身赛")
    return canvas


def render_act3_pcb(f: int, lf: int, pcb_hd: Image.Image, fonts: dict) -> Image.Image:
    """14s - 21s: Smooth glide over Obsidian & ENIG Gold PCB Blueprint + subtle golden ESP-NOW wireless arcs."""
    t = lf / 210.0
    if t < 0.34:
        u = ease_in_out_sine(t / 0.34)
        frame = ken_burns(pcb_hd, zoom=1.22 - 0.08 * u, cx_norm=0.40 + 0.14 * u, cy_norm=0.50)
    elif t < 0.64:
        u = ease_in_out_sine((t - 0.34) / 0.30)
        frame = ken_burns(pcb_hd, zoom=1.14 - 0.14 * u, cx_norm=0.54 - 0.04 * u, cy_norm=0.50)
    else:
        frame = pcb_hd.copy()

    draw = ImageDraw.Draw(frame, "RGBA")
    if t > 0.65:
        alpha = int(225 * min(1.0, (t - 0.65) / 0.20))
        pulse = (lf % 36) / 36.0
        for (px, py) in [(265, 295), (1415, 295), (960, 895)]:
            r = int(16 + pulse * 68)
            draw.ellipse([px - r, py - r, px + r, py + r], outline=(229, 185, 92, int(alpha * (1 - pulse))), width=2)
        draw.line([(265, 295), (1415, 295)], fill=(229, 185, 92, int(alpha * 0.72)), width=2)
        draw.line([(265, 295), (960, 895)], fill=(234, 88, 12, int(alpha * 0.78)), width=2)
        draw.rounded_rectangle([655, 272, 1185, 318], radius=23, fill=(14, 15, 19, 238), outline=(229, 185, 92, alpha), width=1)
        draw.text((692, 283), "ESP-NOW 2.4GHz 3-NODE MESH  ·  1–3ms", fill=(250, 247, 242, alpha), font=fonts["mono_b"])

    draw_editorial_footer(draw, f, "03 / 06   VERIFIED .EPRJ3 MATTE OBSIDIAN & ENIG GOLD PCB", fonts, "3 Boards · 294 Parts · 0 DRC")
    return frame


def render_act4_drc(f: int, lf: int, drc_hd: Image.Image, fonts: dict) -> Image.Image:
    """21s - 28s: Case 3 Editorial Obsidian Glass Fault Injection -> Golden Laser Self-Healing Sweep."""
    frame = drc_hd.copy()
    draw = ImageDraw.Draw(frame, "RGBA")

    if lf < 66:
        draw.rounded_rectangle([990, 158, 1856, 990], radius=18, fill=(11, 11, 14, 248), outline=(39, 39, 42, 255), width=1)
        pct = int((lf / 66.0) * 100)
        draw.text((1235, 515), "AI SELF-HEALING SOLVER", fill=(229, 185, 92), font=fonts["h2"])
        draw.rounded_rectangle([1170, 572, 1680, 582], radius=5, fill=(39, 39, 42, 255))
        draw.rounded_rectangle([1170, 572, 1170 + int(510 * lf / 66.0), 582], radius=5, fill=(229, 185, 92, 255))
        draw.text((1265, 600), f"ANALYZING 7 ERC / DRC FAULTS  ·  {pct}%", fill=(161, 161, 170), font=fonts["small"])
    elif lf < 142:
        u = ease_in_out_sine((lf - 66) / 76.0)
        sy = int(162 + u * 826)
        draw.rectangle([992, sy, 1854, 990], fill=(11, 11, 14, 245))
        draw.line([(992, sy), (1854, sy)], fill=(229, 185, 92, 255), width=4)
        draw.rectangle([992, max(162, sy - 42), 1854, sy], fill=(229, 185, 92, 34))

    draw_editorial_footer(draw, f, "04 / 06   CASE 3 · INCREMENTAL ECO & CLOSED-LOOP SELF-HEALING", fonts, "7 Faults -> 0 Errors Verified")
    return frame


def render_act5_exploded(f: int, lf: int, exp_hd: Image.Image, fonts: dict) -> Image.Image:
    """28s - 35s: Apple Keynote Exploded Render with clean minimalist 1px hairline engineering callouts."""
    t = lf / 210.0
    zoom = 1.07 - 0.06 * ease_in_out_sine(t)
    frame = ken_burns(exp_hd, zoom=zoom, cx_norm=0.47, cy_norm=0.50)
    draw = ImageDraw.Draw(frame, "RGBA")

    draw.text((1170, 62), "05  ·  CO-DESIGNED MECHANICAL STACKUP", fill=(217, 155, 42), font=fonts["eyebrow"])
    draw.text((1170, 92), "板壳 3D 结构协同", fill=(250, 247, 242), font=fonts["h1"])
    draw.text((1170, 152), "7 份可打印 STL + 多材质 PBR GLB 同源生成", fill=(161, 161, 170), font=fonts["small"])

    callouts = [
        (1170, 224, "01", "Artisanal Tri-Tone Keycaps & CNC Knob", "Brioche Ivory · Smoked Espresso · Paprika Accents"),
        (1170, 336, "02", "Sculpted Honey-Amber Crispy Bezel", "Parametric organic wing shell · 3D Printable STL"),
        (1170, 448, "03", "1.5mm Brushed Champagne-Gold Plate", "Exact 14.0mm Cherry MX cutouts locked to .epcb2"),
        (1170, 560, "04", "4-Layer Matte Obsidian ENIG PCB", "ESP32-S3-WROOM-1 · Kailh Hot-Swap · RF Keepout"),
        (1170, 672, "05", "3000mAh LiPo + Auto Power-Path", "TP4056 + SI2301 + AP2112K 600mA + RGB Sleep Cut"),
        (1170, 784, "06", "4.5° Ergonomic Crispy Bottom Case", "Recessed battery pocket + M2.5 gasket standoffs"),
    ]
    for i, (cx, cy, num, title, sub) in enumerate(callouts):
        p = ease_out_cubic(max(0.0, (lf - (16 + i * 14)) / 24.0))
        if lf < 16 + i * 14:
            continue
        dx = int((1.0 - p) * 36)
        a = int(255 * p)
        draw.line([(cx + dx, cy + 8), (cx + 680 + dx, cy + 8)], fill=(63, 63, 70, int(180 * p)), width=1)
        draw.text((cx + dx, cy + 20), num, fill=(217, 155, 42, a), font=fonts["mono_b"])
        draw.text((cx + 46 + dx, cy + 16), title, fill=(250, 247, 242, a), font=fonts["h2"])
        draw.text((cx + 46 + dx, cy + 54), sub, fill=(161, 161, 170, int(230 * p)), font=fonts["small"])

    draw_editorial_footer(draw, f, "05 / 06   CMF EXPLODED VIEW & PARAMETRIC 3D CAD", fonts, "28,928 Valid STL Triangles · PBR GLB")
    return frame


def render_act6_finale(f: int, lf: int, hero_hd: Image.Image, fonts: dict) -> Image.Image:
    """35s - 42s: Luxury Frosted-Glass Quad-Mode Finale & Competition Closing Signature."""
    t = lf / 210.0
    bg = ken_burns(hero_hd, zoom=1.06 - 0.05 * ease_in_out_sine(t), cx_norm=0.50, cy_norm=0.52)
    bg = ImageEnhance.Brightness(bg).enhance(0.55)
    draw = ImageDraw.Draw(bg, "RGBA")

    # Top refined headline
    p = ease_out_cubic(min(1.0, lf / 28.0))
    dy = int((1.0 - p) * 20)
    draw.text((76, 62 + dy), "READY FOR JLCPCB PCB / SMT / 3D PRINT  ·  OPEN-SOURCE ON GITHUB", fill=(229, 185, 92), font=fonts["eyebrow"])
    draw.text((76, 94 + dy), "KeyForge AI × WingSplit-65", fill=(250, 247, 242), font=fonts["display"])

    # Frosted obsidian dock with 4 connectivity modes + verified deliverables
    dock_y = 668
    draw.rounded_rectangle([72, dock_y, W - 72, 956], radius=22, fill=(12, 13, 16, 224), outline=(63, 63, 70, 220), width=1)
    modes = [
        ("USB-C 1000Hz", "原生 OTG NKRO · USBLC6 ESD"),
        ("Bluetooth 5.0", "NimBLE 多主机三通道无缝切换"),
        ("2.4GHz ESP-NOW", "1–3ms 分体同步 + 小鸡腿接收器"),
        ("WiFi Studio", "按需唤醒浏览器改键 & 无线 OTA"),
    ]
    col_w = (W - 144) // 4
    for i, (m_t, m_s) in enumerate(modes):
        mx = 104 + i * col_w
        if i > 0:
            draw.line([(72 + i * col_w, dock_y + 28), (72 + i * col_w, dock_y + 150)], fill=(39, 39, 42, 220), width=1)
        draw.ellipse([mx, dock_y + 38, mx + 10, dock_y + 48], fill=(229, 185, 92, 255))
        draw.text((mx + 22, dock_y + 26), m_t, fill=(250, 247, 242), font=fonts["h2"])
        draw.text((mx, dock_y + 78), m_s, fill=(161, 161, 170), font=fonts["small"])

    draw.line([(104, dock_y + 178), (W - 104, dock_y + 178)], fill=(39, 39, 42, 220), width=1)
    draw.text((104, dock_y + 206),
              "5× Verified .eprj3   ·   7× Printable STL + PBR .GLB   ·   JLCPCB BOM & CPL   ·   ESP32-S3 Quad-Mode Firmware   ·   3 Reproducible Cases",
              fill=(212, 212, 216), font=fonts["mono_b"])
    draw.text((104, dock_y + 244),
              "#嘉立创EDA AI生态热身赛   ·   AI Agent 赛道全栈开源工程交付",
              fill=(229, 185, 92), font=fonts["small"])

    # Gentle cinematic fade to black on final 1.0s
    if lf > 180:
        fade = 1.0 - (lf - 180) / 30.0
        bg = ImageEnhance.Brightness(bg).enhance(max(0.0, fade))
        draw = ImageDraw.Draw(bg, "RGBA")

    draw_editorial_footer(draw, f, "06 / 06   KEYFORGE AI × WINGSPLIT-65", fonts, "#嘉立创EDA AI生态热身赛")
    return bg


def main():
    parser = argparse.ArgumentParser(description="Render V2 Editorial 1080p 30fps Showcase Film")
    parser.add_argument("--out", default=str(ROOT / "video" / "out" / "KeyForge_WingSplit65_Showcase.mp4"))
    parser.add_argument("--ffmpeg", default="F:/ffmpeg/ffmpeg.exe")
    args = parser.parse_args()

    out_mp4 = Path(args.out)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    tmp_wav = out_mp4.with_suffix(".audio.wav")
    ffmpeg_log = out_mp4.with_suffix(".ffmpeg.log")

    print("[1/4] Synthesizing stereo ambient keynote score...", flush=True)
    synthesize_audio_wav(tmp_wav, TOTAL_SEC)

    print("[2/4] Loading studio CMF renders & Obsidian-Gold engineering assets...", flush=True)
    cad_dir = ROOT / "outputs" / "case1-wingsplit65" / "cad"
    hero_hd = fit_cover(Image.open(cad_dir / "studio_cmf_hero.jpg").convert("RGB"), W, H)
    macro_hd = fit_cover(Image.open(cad_dir / "studio_cmf_macro.jpg").convert("RGB"), W, H)
    exp_hd = fit_cover(Image.open(cad_dir / "studio_cmf_exploded.jpg").convert("RGB"), W, H)
    pcb_hd = fit_cover(Image.open(ROOT / "outputs" / "case1-wingsplit65" / "previews" / "pcb_dual_wings_hd.png").convert("RGB"), W, H)
    drc_hd = fit_cover(Image.open(ROOT / "outputs" / "case3-eco-fault-heal" / "render_drc_before_after.png").convert("RGB"), W, H)
    vignette = make_gradient_mask(H, top_alpha=210, bot_alpha=175)
    fonts = load_fonts()

    def render_act(act_id: int, global_f: int, local_f: int) -> Image.Image:
        if act_id == 0:
            return render_act1_hero(global_f, local_f, hero_hd, vignette, fonts)
        if act_id == 1:
            return render_act2_macro_cli(global_f, local_f, macro_hd, fonts)
        if act_id == 2:
            return render_act3_pcb(global_f, local_f, pcb_hd, fonts)
        if act_id == 3:
            return render_act4_drc(global_f, local_f, drc_hd, fonts)
        if act_id == 4:
            return render_act5_exploded(global_f, local_f, exp_hd, fonts)
        return render_act6_finale(global_f, local_f, hero_hd, fonts)

    print(f"[3/4] Encoding {TOTAL_FRAMES} frames (1920x1080 @ {FPS}fps) with smooth crossfades...", flush=True)
    ffmpeg_cmd = [
        args.ffmpeg, "-y", "-loglevel", "warning",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-",
        "-i", str(tmp_wav),
        "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
        str(out_mp4),
    ]
    log_fp = open(ffmpeg_log, "w", encoding="utf-8")
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stderr=log_fp)

    act_len = 210  # 7 seconds per act x 6 acts = 42 seconds
    try:
        for f in range(TOTAL_FRAMES):
            act = min(5, f // act_len)
            lf = f - act * act_len
            img = render_act(act, f, lf)

            # Smooth 18-frame crossfade dissolve at start of Acts 2..6
            if act > 0 and lf < XFADE:
                prev_img = render_act(act - 1, f, act_len - 1)
                alpha = ease_in_out_sine(lf / float(XFADE))
                img = Image.blend(prev_img, img, alpha)

            proc.stdin.write(img.tobytes())
            if f % 126 == 0:
                print(f"   encoded {f}/{TOTAL_FRAMES} ({int(f * 100 / TOTAL_FRAMES)}%)", flush=True)
        proc.stdin.close()
        ret = proc.wait()
        log_fp.close()
        if ret != 0:
            err_txt = ffmpeg_log.read_text(encoding="utf-8", errors="ignore")
            raise RuntimeError(f"FFmpeg failed ({ret}):\n{err_txt[-1500:]}")
    finally:
        if not log_fp.closed:
            log_fp.close()
        if tmp_wav.exists():
            tmp_wav.unlink()
        if ffmpeg_log.exists():
            ffmpeg_log.unlink()

    size_mb = out_mp4.stat().st_size / (1024 * 1024)
    print(f"[4/4] DONE: {out_mp4} ({size_mb:.2f} MB, {W}x{H} @ {FPS}fps, {TOTAL_SEC}s)", flush=True)


if __name__ == "__main__":
    main()
