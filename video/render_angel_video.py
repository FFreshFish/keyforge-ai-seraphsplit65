#!/usr/bin/env python3
"""
render_angel_video.py — Ethereal Luxury Hardware Launch Film (1920x1080 @ 30fps,
42s, H.264 + Stereo AAC) for SeraphSplit-65 天使之翼 (Maiden Angel Wings Split 65%
Quad-Mode Mechanical Keyboard + Celestial Feather 2.4GHz Dongle).

Features:
  - Light-on-alabaster Dior/Apple editorial intro + twilight-velvet engineering acts
  - Smooth 18-frame crossfade dissolves across all 6 acts
  - Custom synthesized stereo Celestial Harp + Dreamy Major-9th Pad score
  - Real Snow-White ENIG .eprj3 PCB blueprint, Case 3 self-healing scan, and
    Apple Keynote 6-layer Angel Wing exploded view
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
XFADE = 18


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


def synthesize_celestial_audio_wav(out_wav: Path, duration_sec: float):
    """Ethereal stereo Celestial Harp / Music-Box + Dreamy Major-9th Shimmer Pad WAV."""
    sr = 44100
    n = int(sr * duration_sec)
    t = np.linspace(0, duration_sec, n, endpoint=False, dtype=np.float64)

    # Dreamy Lydian/Major-9th angelic progression (Cmaj9 -> Gmaj9 -> Am11 -> Fmaj9#11)
    chords = [
        [261.63, 329.63, 392.00, 493.88, 587.33],
        [196.00, 246.94, 293.66, 369.99, 440.00],
        [220.00, 261.63, 329.63, 392.00, 523.25],
        [174.61, 220.00, 261.63, 329.63, 392.00],
    ]
    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)
    chord_len = 7.0
    for idx in range(int(math.ceil(duration_sec / chord_len))):
        freqs = chords[idx % len(chords)]
        i0 = int(idx * chord_len * sr)
        i1 = min(n, int((idx + 1) * chord_len * sr))
        lt = t[i0:i1] - idx * chord_len
        env = np.minimum(1.0, lt / 0.9) * np.minimum(1.0, (chord_len - lt) / 1.1)
        l_sig = sum(np.sin(2 * math.pi * (f * 1.0014) * lt) * (0.17 / (k + 1) ** 0.55) for k, f in enumerate(freqs))
        r_sig = sum(np.sin(2 * math.pi * (f * 0.9986) * lt) * (0.17 / (k + 1) ** 0.55) for k, f in enumerate(freqs))
        left[i0:i1] += l_sig * env * 0.34
        right[i0:i1] += r_sig * env * 0.34

    # Sparkling delicate celestial harp arpeggio (pentatonic high crystalline plucks)
    harp_rate = 3.5
    step = (t * harp_rate).astype(int)
    harp_notes = np.array([523.25, 659.25, 783.99, 987.77, 1174.66, 987.77, 783.99, 659.25,
                           587.33, 739.99, 880.00, 1174.66, 1318.51, 1174.66, 880.00, 739.99])
    hf = harp_notes[step % len(harp_notes)]
    phase_note = (t * harp_rate) % 1.0
    harp_env = np.exp(-phase_note * 6.5) * np.minimum(1.0, phase_note / 0.015) * 0.095
    # Gentle ping-pong stereo pan across harp notes
    pan_l = 0.65 + 0.35 * np.sin(step * 0.9)
    pan_r = 0.65 - 0.35 * np.sin(step * 0.9)
    harp_wave = np.sin(2 * math.pi * hf * t) + 0.25 * np.sin(2 * math.pi * hf * 2.0 * t)
    left += harp_wave * harp_env * pan_l
    right += harp_wave * harp_env * pan_r

    # Soft heart-warm sub breath
    bp = (t * 1.4) % 1.0
    breath = np.sin(2 * math.pi * 65.41 * t) * (0.5 + 0.5 * np.sin(math.pi * bp)) * 0.14
    left += breath
    right += breath

    # Shimmer wind-chime glissando on act transitions
    for ts in [0.1, 7.0, 14.0, 21.0, 28.0, 35.0]:
        for k, cf in enumerate([1046.5, 1318.5, 1568.0, 2093.0]):
            t_start = ts + k * 0.09
            i0 = int(t_start * sr)
            i1 = min(n, int((t_start + 1.2) * sr))
            if i1 > i0:
                lt = t[i0:i1] - t_start
                ch = np.sin(2 * math.pi * cf * lt) * np.exp(-lt * 4.2) * 0.042
                left[i0:i1] += ch * (1.0 - 0.2 * (k % 2))
                right[i0:i1] += ch * (0.8 + 0.2 * (k % 2))

    fade_in = np.minimum(1.0, t / 0.9)
    fade_out = np.minimum(1.0, np.maximum(0.0, (duration_sec - t) / 2.2))
    l_mix = np.clip(left * fade_in * fade_out, -0.92, 0.92)
    r_mix = np.clip(right * fade_in * fade_out, -0.92, 0.92)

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


def draw_editorial_footer(draw: ImageDraw.ImageDraw, frame_idx: int, chapter: str, fonts: dict, tag: str = "", light_bg: bool = False):
    frac = frame_idx / max(TOTAL_FRAMES - 1, 1)
    bar_bg = (210, 202, 208, 190) if light_bg else (46, 44, 62, 200)
    bar_fg = (206, 126, 134, 255) if light_bg else (238, 184, 166, 255)
    txt_l = (92, 82, 98) if light_bg else (178, 180, 204)
    txt_r = (176, 102, 108) if light_bg else (238, 184, 166)
    draw.rectangle([0, H - 3, W, H], fill=bar_bg)
    draw.rectangle([0, H - 3, int(W * frac), H], fill=bar_fg)
    draw.text((56, H - 40), chapter, fill=txt_l, font=fonts["small"])
    if tag:
        draw.text((W - 430, H - 40), tag, fill=txt_r, font=fonts["small"])


def render_act1_hero(f: int, lf: int, hero_hd: Image.Image, fonts: dict) -> Image.Image:
    """0s - 7s: Bright Serene Alabaster Dior/Apple Editorial Reveal — deep ink typography on pearl stone."""
    t = lf / 210.0
    zoom = 1.01 + 0.075 * ease_in_out_sine(t)
    frame = ken_burns(hero_hd, zoom=zoom, cx_norm=0.50, cy_norm=0.53)
    if lf < 22:
        frame = ImageEnhance.Brightness(frame).enhance(0.15 + 0.85 * ease_out_cubic(lf / 22.0))
    draw = ImageDraw.Draw(frame, "RGBA")

    p1 = ease_out_cubic(max(0.0, (lf - 14) / 28.0))
    p2 = ease_out_cubic(max(0.0, (lf - 30) / 28.0))

    if lf > 12:
        dy = int((1.0 - p1) * 24)
        a1 = int(255 * p1)
        draw.text((74, 48 + dy), "KEYFORGE AI  ×  #嘉立创EDA AI生态热身赛", fill=(176, 104, 106, a1), font=fonts["eyebrow"])
        draw.text((72, 76 + dy), "SeraphSplit-65", fill=(36, 32, 48, a1), font=fonts["display"])
    if lf > 28:
        dy2 = int((1.0 - p2) * 18)
        a2 = int(240 * p2)
        draw.text((74, 174 + dy2), "天使之翼 · 少女感对称分体 65% 四模机械键盘", fill=(74, 66, 86, a2), font=fonts["h2"])
        draw.text((74, 214 + dy2), "USB-C 1kHz   ·   Bluetooth 5.0   ·   2.4GHz ESP-NOW   ·   WiFi WebUI & OTA",
                  fill=(124, 114, 134, a2), font=fonts["small"])

    draw_editorial_footer(draw, f, "01 / 06   MAIDEN ANGEL WINGS CMF CONCEPT", fonts, "KeyForge AI · AI Agent 赛道", light_bg=True)
    return frame


def render_act2_macro_cli(f: int, lf: int, macro_hd: Image.Image, fonts: dict) -> Image.Image:
    """7s - 14s: Left 85mm Pearl/Rose-Gold Feather & Opal Dongle Macro, Right Twilight Velvet .eprj3 Synthesis."""
    t = lf / 210.0
    canvas = Image.new("RGB", (W, H), (14, 16, 26))

    zoom = 1.05 + 0.07 * ease_in_out_sine(t)
    crop_m = ken_burns(macro_hd, zoom=zoom, cx_norm=0.47 + 0.08 * t, cy_norm=0.50).crop((180, 0, 1100, H))
    canvas.paste(crop_m, (0, 0))

    draw = ImageDraw.Draw(canvas, "RGBA")
    for x in range(730, 920):
        a = int(255 * ((x - 730) / 190.0) ** 1.35)
        draw.line([(x, 0), (x, H)], fill=(14, 16, 26, a), width=1)
    draw.line([(920, 68), (920, H - 72)], fill=(238, 184, 166, 55), width=1)

    rx = 972
    draw.text((rx, 72), "02  ·  FROM PROMPT TO SNOW-WHITE ENIG .EPRJ3", fill=(238, 184, 166), font=fonts["eyebrow"])
    draw.text((rx, 104), "一句话直出天使之翼嘉立创工程", fill=(252, 249, 252), font=fonts["h1"])
    draw.text((rx, 168), "原生写入多层羽翼 .eprj3 / .esch2 / .epcb2，同步通过官方 validate.js 零错校验", fill=(178, 180, 204), font=fonts["small"])

    draw.rounded_rectangle([rx, 224, W - 64, 895], radius=16, fill=(20, 22, 36, 255), outline=(238, 184, 166, 65), width=1)
    draw.line([(rx, 272), (W - 64, 272)], fill=(238, 184, 166, 45), width=1)
    draw.ellipse([rx + 22, 242, rx + 34, 254], fill=(244, 164, 192))
    draw.ellipse([rx + 42, 242, rx + 54, 254], fill=(238, 184, 166))
    draw.ellipse([rx + 62, 242, rx + 74, 254], fill=(147, 197, 253))
    draw.text((rx + 96, 238), "keyforge-ai  —  node keyforge/cli.js generate-all", fill=(178, 180, 204), font=fonts["small"])

    lines = [
        (6,   "$ node keyforge/cli.js generate-all", (249, 200, 184)),
        (22,  "  [geometry]  Sculpting 4-plume bilateral Angel Wings & Feather", (178, 180, 204)),
        (36,  "              Left Wing  : 30 MX keys + OLED  (259.0 x 164.0 mm)", (244, 242, 250)),
        (50,  "              Right Wing : 38 MX keys + EC11  (259.0 x 164.0 mm)", (244, 242, 250)),
        (64,  "              Feather RX : Opal 2.4G Dongle   ( 64.0 x  25.0 mm)", (244, 242, 250)),
        (82,  "  [architect] ESP32-S3-WROOM-1-N16R8 safe pin synthesis", (178, 180, 204)),
        (96,  "              Blocked Octal PSRAM IO35-37 & Strapping IO0/3/45/46", (147, 197, 253)),
        (110, "              4-Layer Snow-White ENIG + 2.4GHz RF_ANT_KEEPOUT", (249, 168, 212)),
        (128, "  [eprj3]     Emitting 5 native EasyEDA Pro .eprj3 projects...", (178, 180, 204)),
        (144, "  [firmware]  Auto-synced keyforge_pins_*.h from .epcb2 PAD_NET", (249, 200, 184)),
        (160, "  [official]  EasyEDA easyeda-eprj3-skill/scripts/validate.js:", (244, 242, 250)),
        (170, "    PASS  seraphsplit65-left.eprj3    OK (0 errors, 0 warnings)", (110, 231, 183)),
        (178, "    PASS  seraphsplit65-right.eprj3   OK (0 errors, 0 warnings)", (110, 231, 183)),
        (186, "    PASS  seraphsplit65-dongle.eprj3  OK (0 errors, 0 warnings)", (110, 231, 183)),
        (194, "    PASS  crispypad12.eprj3           OK (0 errors, 0 warnings)", (110, 231, 183)),
    ]
    ly = 296
    for sf, txt, col in lines:
        if lf >= sf:
            draw.text((rx + 24, ly), txt, fill=col, font=fonts["mono"])
            ly += 38

    draw.text((48, H - 86), "CMF Craft · Pearl Porcelain + Rose-Gold Inlay + Opal Feather Dongle", fill=(58, 52, 68, 230), font=fonts["small"])
    draw_editorial_footer(draw, f, "02 / 06   REAL-TIME .EPRJ3 GENERATION & OFFICIAL VALIDATOR", fonts, "#嘉立创EDA AI生态热身赛")
    return canvas


def render_act3_pcb(f: int, lf: int, pcb_hd: Image.Image, fonts: dict) -> Image.Image:
    """14s - 21s: Snow-White & Rose-Gold ENIG Angel Wings PCB Blueprint + Celestial ESP-NOW Wireless Arcs."""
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
        alpha = int(230 * min(1.0, (t - 0.65) / 0.20))
        pulse = (lf % 36) / 36.0
        for (px, py) in [(364, 302), (1546, 302), (974, 886)]:
            r = int(16 + pulse * 68)
            draw.ellipse([px - r, py - r, px + r, py + r], outline=(244, 174, 198, int(alpha * (1 - pulse))), width=2)
        draw.line([(364, 302), (1546, 302)], fill=(238, 184, 166, int(alpha * 0.78)), width=2)
        draw.line([(364, 302), (974, 886)], fill=(147, 197, 253, int(alpha * 0.82)), width=2)
        draw.rounded_rectangle([685, 279, 1225, 325], radius=23, fill=(18, 20, 34, 240), outline=(238, 184, 166, alpha), width=1)
        draw.text((726, 290), "ESP-NOW 2.4GHz 3-NODE MESH  ·  1–3ms", fill=(252, 249, 252, alpha), font=fonts["mono_b"])

    draw_editorial_footer(draw, f, "03 / 06   SNOW-WHITE & IMMERSION GOLD ENIG .EPRJ3 PCB", fonts, "3 Boards · 294 Parts · 0 DRC")
    return frame


def render_act4_drc(f: int, lf: int, drc_hd: Image.Image, fonts: dict) -> Image.Image:
    """21s - 28s: Case 3 Incremental ECO & Hardware Self-Healing Rose-Gold Laser Sweep."""
    frame = drc_hd.copy()
    draw = ImageDraw.Draw(frame, "RGBA")

    if lf < 66:
        draw.rounded_rectangle([990, 158, 1856, 990], radius=18, fill=(14, 16, 26, 248), outline=(238, 184, 166, 80), width=1)
        pct = int((lf / 66.0) * 100)
        draw.text((1235, 515), "AI SELF-HEALING SOLVER", fill=(238, 184, 166), font=fonts["h2"])
        draw.rounded_rectangle([1170, 572, 1680, 582], radius=5, fill=(44, 42, 62, 255))
        draw.rounded_rectangle([1170, 572, 1170 + int(510 * lf / 66.0), 582], radius=5, fill=(244, 164, 192, 255))
        draw.text((1265, 600), f"ANALYZING 7 ERC / DRC FAULTS  ·  {pct}%", fill=(178, 180, 204), font=fonts["small"])
    elif lf < 142:
        u = ease_in_out_sine((lf - 66) / 76.0)
        sy = int(162 + u * 826)
        draw.rectangle([992, sy, 1854, 990], fill=(14, 16, 26, 245))
        draw.line([(992, sy), (1854, sy)], fill=(244, 174, 198, 255), width=4)
        draw.rectangle([992, max(162, sy - 42), 1854, sy], fill=(244, 174, 198, 36))

    draw_editorial_footer(draw, f, "04 / 06   CASE 3 · INCREMENTAL ECO & CLOSED-LOOP SELF-HEALING", fonts, "7 Faults -> 0 Errors Verified")
    return frame


def render_act5_exploded(f: int, lf: int, exp_hd: Image.Image, fonts: dict) -> Image.Image:
    """28s - 35s: Apple Keynote 6-Layer Angel Wing Exploded Stackup + Minimalist Rose-Gold Callouts."""
    t = lf / 210.0
    zoom = 1.07 - 0.06 * ease_in_out_sine(t)
    frame = ken_burns(exp_hd, zoom=zoom, cx_norm=0.47, cy_norm=0.50)
    draw = ImageDraw.Draw(frame, "RGBA")

    draw.text((1170, 60), "05  ·  CO-DESIGNED MECHANICAL STACKUP", fill=(238, 184, 166), font=fonts["eyebrow"])
    draw.text((1170, 90), "天使之翼 · 板壳 3D 协同", fill=(252, 249, 252), font=fonts["h1"])
    draw.text((1170, 150), "7 份可打印 STL + 珠光玫瑰金 PBR GLB 同源生成", fill=(178, 180, 204), font=fonts["small"])

    callouts = [
        (1170, 224, "01", "Cloud-White & Sakura Keycaps + Halo Knob", "Sculpted PBT · Frosted Opal · CNC Rose-Gold EC11"),
        (1170, 336, "02", "Pearl Porcelain Feathered Top Bezel", "4-Plume Angel Silhouette · Rose-Gold Inner Trim"),
        (1170, 448, "03", "1.5mm Brushed Rose-Gold Switch Plate", "Exact 14.0mm Cherry MX Cutouts Locked to .epcb2"),
        (1170, 560, "04", "4-Layer Snow-White ENIG Gold PCB", "ESP32-S3-WROOM-1 · Kailh Hot-Swap · RF Keepout"),
        (1170, 672, "05", "3000mAh LiPo + Auto Power-Path", "TP4056 + SI2301 + AP2112K 600mA + RGB Sleep Cut"),
        (1170, 784, "06", "Frosted Opal Feather Light-Guide Base", "Dreamy Sakura-Pink to Ice-Blue Celestial Underglow"),
    ]
    for i, (cx, cy, num, title, sub) in enumerate(callouts):
        p = ease_out_cubic(max(0.0, (lf - (16 + i * 14)) / 24.0))
        if lf < 16 + i * 14:
            continue
        dx = int((1.0 - p) * 36)
        a = int(255 * p)
        draw.line([(cx + dx, cy + 8), (cx + 680 + dx, cy + 8)], fill=(238, 184, 166, int(75 * p)), width=1)
        draw.text((cx + dx, cy + 20), num, fill=(244, 164, 192, a), font=fonts["mono_b"])
        draw.text((cx + 46 + dx, cy + 16), title, fill=(252, 249, 252, a), font=fonts["h2"])
        draw.text((cx + 46 + dx, cy + 54), sub, fill=(178, 180, 204, int(235 * p)), font=fonts["small"])

    draw_editorial_footer(draw, f, "05 / 06   ANGEL WINGS EXPLODED VIEW & PARAMETRIC 3D CAD", fonts, "7 Printable STL · PBR GLB")
    return frame


def render_act6_finale(f: int, lf: int, hero_hd: Image.Image, fonts: dict) -> Image.Image:
    """35s - 42s: Serene Frosted-Pearl Glass Dock over Angel Wings Hero + Competition Closing Signature."""
    t = lf / 210.0
    bg = ken_burns(hero_hd, zoom=1.06 - 0.05 * ease_in_out_sine(t), cx_norm=0.50, cy_norm=0.50)
    bg = ImageEnhance.Brightness(bg).enhance(0.92)
    draw = ImageDraw.Draw(bg, "RGBA")

    p = ease_out_cubic(min(1.0, lf / 28.0))
    dy = int((1.0 - p) * 18)
    draw.text((76, 54 + dy), "READY FOR JLCPCB WHITE-ENIG PCB / SMT / 3D PRINT  ·  OPEN-SOURCE ON GITHUB", fill=(176, 104, 106), font=fonts["eyebrow"])
    draw.text((74, 84 + dy), "KeyForge AI × SeraphSplit-65", fill=(36, 32, 48), font=fonts["display"])

    # Elegant frosted twilight-glass dock floating cleanly over the lower edge
    dock_y = 696
    draw.rounded_rectangle([72, dock_y, W - 72, 964], radius=22, fill=(18, 20, 32, 224), outline=(238, 184, 166, 150), width=1)
    modes = [
        ("USB-C 1000Hz", "原生 OTG NKRO · USBLC6 ESD"),
        ("Bluetooth 5.0", "NimBLE 多主机三通道无缝切换"),
        ("2.4GHz ESP-NOW", "1–3ms 分体同步 + 圣羽水晶接收器"),
        ("WiFi Studio", "按需唤醒浏览器改键 & 无线 OTA"),
    ]
    col_w = (W - 144) // 4
    for i, (m_t, m_s) in enumerate(modes):
        mx = 104 + i * col_w
        if i > 0:
            draw.line([(72 + i * col_w, dock_y + 26), (72 + i * col_w, dock_y + 144)], fill=(238, 184, 166, 65), width=1)
        dot_c = (244, 164, 192, 255) if i % 2 == 0 else (147, 197, 253, 255)
        draw.ellipse([mx, dock_y + 38, mx + 10, dock_y + 48], fill=dot_c)
        draw.text((mx + 22, dock_y + 26), m_t, fill=(252, 249, 252), font=fonts["h2"])
        draw.text((mx, dock_y + 76), m_s, fill=(188, 190, 214), font=fonts["small"])

    draw.line([(104, dock_y + 168), (W - 104, dock_y + 168)], fill=(238, 184, 166, 60), width=1)
    draw.text((104, dock_y + 190),
              "5× Verified .eprj3   ·   7× Printable STL + PBR .GLB   ·   JLCPCB White-ENIG BOM & CPL   ·   ESP32-S3 Quad-Mode Firmware",
              fill=(244, 242, 250), font=fonts["mono_b"])
    draw.text((104, dock_y + 226),
              "#嘉立创EDA AI生态热身赛   ·   AI Agent 赛道全栈开源工程交付  (炸鸡翅旧版已完整备份)",
              fill=(244, 174, 198), font=fonts["small"])

    if lf > 180:
        fade = 1.0 - (lf - 180) / 30.0
        bg = ImageEnhance.Brightness(bg).enhance(max(0.0, fade))
        draw = ImageDraw.Draw(bg, "RGBA")

    draw_editorial_footer(draw, f, "06 / 06   KEYFORGE AI × SERAPHSPLIT-65 ANGEL WINGS", fonts, "#嘉立创EDA AI生态热身赛", light_bg=True)
    return bg


def main():
    parser = argparse.ArgumentParser(description="Render SeraphSplit-65 Angel Wings 42s 1080p Showcase Film")
    parser.add_argument("--out", default=str(ROOT / "video" / "out" / "KeyForge_SeraphSplit65_AngelWings.mp4"))
    parser.add_argument("--ffmpeg", default="F:/ffmpeg/ffmpeg.exe")
    args = parser.parse_args()

    out_mp4 = Path(args.out)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    tmp_wav = out_mp4.with_suffix(".audio.wav")
    ffmpeg_log = out_mp4.with_suffix(".ffmpeg.log")

    print("[1/4] Synthesizing stereo Celestial Harp + Angelic Major-9th score...", flush=True)
    synthesize_celestial_audio_wav(tmp_wav, TOTAL_SEC)

    print("[2/4] Loading Angel Wings CMF renders & Snow-White ENIG PCB assets...", flush=True)
    cad_dir = ROOT / "outputs" / "case1-seraphsplit65" / "cad"
    hero_hd = fit_cover(Image.open(cad_dir / "studio_angel_hero.jpg").convert("RGB"), W, H)
    macro_hd = fit_cover(Image.open(cad_dir / "studio_angel_macro.jpg").convert("RGB"), W, H)
    exp_hd = fit_cover(Image.open(cad_dir / "studio_angel_exploded.jpg").convert("RGB"), W, H)
    pcb_hd = fit_cover(Image.open(ROOT / "outputs" / "case1-seraphsplit65" / "previews" / "pcb_angel_wings_hd.png").convert("RGB"), W, H)
    drc_hd = fit_cover(Image.open(ROOT / "outputs" / "case3-eco-fault-heal" / "render_drc_before_after.png").convert("RGB"), W, H)
    fonts = load_fonts()

    def render_act(act_id: int, global_f: int, local_f: int) -> Image.Image:
        if act_id == 0:
            return render_act1_hero(global_f, local_f, hero_hd, fonts)
        if act_id == 1:
            return render_act2_macro_cli(global_f, local_f, macro_hd, fonts)
        if act_id == 2:
            return render_act3_pcb(global_f, local_f, pcb_hd, fonts)
        if act_id == 3:
            return render_act4_drc(global_f, local_f, drc_hd, fonts)
        if act_id == 4:
            return render_act5_exploded(global_f, local_f, exp_hd, fonts)
        return render_act6_finale(global_f, local_f, hero_hd, fonts)

    print(f"[3/4] Encoding {TOTAL_FRAMES} frames (1920x1080 @ {FPS}fps) with smooth dissolves...", flush=True)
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

    act_len = 210
    try:
        for f in range(TOTAL_FRAMES):
            act = min(5, f // act_len)
            lf = f - act * act_len
            img = render_act(act, f, lf)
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
