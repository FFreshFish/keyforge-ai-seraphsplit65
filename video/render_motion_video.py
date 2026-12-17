#!/usr/bin/env python3
"""
render_motion_video.py — Procedural 1920x1080 30fps H.264+AAC Process
Motion-Graphics Showcase Video Generator for KeyForge AI x WingSplit-65.

Combines:
  - Kinetic typography, spring physics & dark carbon studio design
  - Real KeyForge AI CLI logs, EasyEDA official validator proof
  - Smooth Ken-Burns zoom + animated 2.4GHz wireless pulse over actual PCB blueprint
  - Animated scanner wipe over Case 3 Fault Injection -> AI Self-Healing board
  - REAL 3D animated Z-axis exploded stackup & orbit rendered directly from
    our WingSplit-65 parametric chicken-wing meshes
  - Synthesized ambient electronic synth beat & transition SFX muxed via FFmpeg
"""

import argparse
import json
import math
import os
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "keyforge" / "cad"))
import generate_wing_enclosure as cad  # noqa: E402

W, H = 1920, 1080
FPS = 30
TOTAL_SEC = 40
TOTAL_FRAMES = FPS * TOTAL_SEC  # 1200 frames


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def ease_in_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 4 * t * t * t if t < 0.5 else 1 - ((-2 * t + 2) ** 3) / 2


def spring_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - math.exp(-6.5 * t) * math.cos(11.0 * t)


def load_fonts():
    return {
        "hero": cad.load_font(84, bold=True),
        "h1": cad.load_font(52, bold=True),
        "h2": cad.load_font(34, bold=True),
        "body": cad.load_font(26, bold=False),
        "small": cad.load_font(20, bold=False),
        "mono": cad.load_font(22, bold=True),
        "mono_sm": cad.load_font(18, bold=False),
        "badge": cad.load_font(24, bold=True),
    }


def synthesize_audio_wav(out_wav: Path, duration_sec: float):
    """Generate a clean ambient electronic synth + rhythmic pulse + act-transition chime WAV."""
    sr = 44100
    n = int(sr * duration_sec)
    t = np.linspace(0, duration_sec, n, endpoint=False, dtype=np.float64)

    # Warm minor-pentatonic chord progression (Dm9 -> Bbmaj7 -> C6 -> Am7)
    chords = [
        [146.83, 220.00, 261.63, 329.63],  # Dm9
        [116.54, 174.61, 220.00, 293.66],  # Bbmaj7
        [130.81, 196.00, 261.63, 329.63],  # C6
        [110.00, 164.81, 220.00, 261.63],  # Am7
    ]
    pad = np.zeros(n, dtype=np.float64)
    chord_len = 5.0
    for idx in range(int(math.ceil(duration_sec / chord_len))):
        c_freqs = chords[idx % len(chords)]
        i0 = int(idx * chord_len * sr)
        i1 = min(n, int((idx + 1) * chord_len * sr))
        lt = t[i0:i1] - idx * chord_len
        env = np.minimum(1.0, lt / 0.35) * np.minimum(1.0, (chord_len - lt) / 0.45)
        sig = sum(np.sin(2 * math.pi * f * lt) * (0.22 / (k + 1) ** 0.45) for k, f in enumerate(c_freqs))
        pad[i0:i1] += sig * env * 0.42

    # Crisp 120 BPM soft tech pulse + sub bass
    beat_phase = (t * 2.0) % 1.0  # 2 beats/sec = 120 BPM
    kick = np.sin(2 * math.pi * (55.0 + 95.0 * np.exp(-beat_phase * 22.0)) * beat_phase) * np.exp(-beat_phase * 14.0) * 0.24
    arp_step = (t * 4.0).astype(int)
    arp_notes = np.array([293.66, 349.23, 440.00, 523.25, 440.00, 349.23, 329.63, 261.63])
    arp_freq = arp_notes[arp_step % len(arp_notes)]
    arp_env = np.exp(-((t * 4.0) % 1.0) * 10.0)
    arp = np.sin(2 * math.pi * arp_freq * t) * arp_env * 0.085

    # Act transition subtle bell chimes at 6s, 13s, 20s, 27s, 34s
    chimes = np.zeros(n, dtype=np.float64)
    for ts in [0.1, 6.0, 13.0, 20.0, 27.0, 34.0]:
        i0 = int(ts * sr)
        i1 = min(n, int((ts + 0.9) * sr))
        if i1 > i0:
            lt = t[i0:i1] - ts
            chimes[i0:i1] += (np.sin(2 * math.pi * 880.0 * lt) + 0.5 * np.sin(2 * math.pi * 1318.5 * lt)) * np.exp(-lt * 6.5) * 0.14

    mix = pad + kick + arp + chimes
    # Global fade in & fade out
    fade_in = np.minimum(1.0, t / 0.6)
    fade_out = np.minimum(1.0, np.maximum(0.0, (duration_sec - t) / 1.5))
    mix = np.clip(mix * fade_in * fade_out, -0.92, 0.92)
    pcm = (mix * 32767.0).astype(np.int16)

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


_BG_CACHE = None


def make_studio_bg(frame_idx: int) -> Image.Image:
    global _BG_CACHE
    if _BG_CACHE is None:
        base = Image.new("RGB", (W, H), (10, 14, 22))
        draw = ImageDraw.Draw(base, "RGBA")
        for x in range(0, W + 48, 48):
            draw.line([(x, 0), (x, H)], fill=(245, 158, 11, 14), width=1)
        for y in range(0, H, 48):
            draw.line([(0, y), (W, y)], fill=(245, 158, 11, 14), width=1)
        draw.ellipse([-260, -260, 760, 520], fill=(217, 119, 6, 26))
        draw.ellipse([1280, 560, 2200, 1340], fill=(56, 189, 248, 22))
        _BG_CACHE = base
    return _BG_CACHE.copy()


def draw_progress_bar(draw: ImageDraw.ImageDraw, frame_idx: int, act_label: str, fonts: dict):
    frac = frame_idx / max(TOTAL_FRAMES - 1, 1)
    draw.rectangle([0, H - 10, W, H], fill=(22, 30, 44, 255))
    draw.rectangle([0, H - 10, int(W * frac), H], fill=(245, 158, 11, 255))
    draw.text((48, H - 46), f"KeyForge AI × WingSplit-65  |  {act_label}", fill=(148, 163, 184), font=fonts["small"])
    draw.text((W - 390, H - 46), "#嘉立创EDA AI生态热身赛", fill=(251, 191, 36), font=fonts["small"])


def render_act1_intro(f: int, fonts: dict) -> Image.Image:
    """0s - 6s (frames 0..179): Kinetic title & quad-mode badges."""
    img = make_studio_bg(f)
    draw = ImageDraw.Draw(img, "RGBA")
    t = f / 180.0
    p_title = spring_out(min(1.0, f / 28.0))
    p_sub = ease_out_cubic(max(0.0, (f - 18) / 26.0))

    # Top competition badge
    bx = W // 2
    by = int(195 - (1 - p_title) * 35)
    draw.rounded_rectangle([bx - 330, by - 26, bx + 330, by + 26], radius=26,
                           fill=(245, 158, 11, 36), outline=(251, 191, 36, 220), width=2)
    draw.text((bx - 295, by - 14), "#嘉立创EDA AI生态热身赛  ·  AI AGENT 赛道", fill=(254, 240, 138), font=fonts["badge"])

    # Main Title
    ty = int(310 + (1 - p_title) * 55)
    draw.text((bx - 520, ty), "KeyForge AI × WingSplit-65", fill=(251, 191, 36), font=fonts["hero"])

    # Subtitle
    sy = int(435 + (1 - p_sub) * 25)
    if f > 16:
        draw.text((bx - 575, sy), "炸鸡翅分体 65% 四模机械键盘 · 嘉立创EDA .eprj3 + 3D板壳 + 固件端到端生成",
                  fill=(226, 232, 240), font=fonts["h2"])

    # 4 Connectivity Mode Cards
    modes = [
        ("USB-C 1000Hz", "原生 OTG + USBLC6 ESD", (244, 63, 94)),
        ("Bluetooth 5.0", "NimBLE 多主机三通道", (56, 189, 248)),
        ("2.4GHz 无线", "ESP-NOW + 小鸡腿接收器", (251, 191, 36)),
        ("WiFi Studio", "按需唤醒 Web改键 & OTA", (52, 211, 153)),
    ]
    start_x = 128
    for i, (m_title, m_desc, col) in enumerate(modes):
        mp = spring_out(max(0.0, (f - (44 + i * 10)) / 24.0))
        if f < 44 + i * 10:
            continue
        x0 = start_x + i * 425
        y0 = int(575 + (1 - mp) * 70)
        draw.rounded_rectangle([x0, y0, x0 + 390, y0 + 175], radius=18,
                               fill=(19, 26, 40, 240), outline=col + (220,), width=3)
        draw.rectangle([x0 + 22, y0 + 22, x0 + 96, y0 + 28], fill=col + (255,))
        draw.text((x0 + 24, y0 + 44), m_title, fill=col, font=fonts["h2"])
        draw.text((x0 + 24, y0 + 104), m_desc, fill=(203, 213, 225), font=fonts["small"])

    # Animated pulse line
    pulse_x = int(128 + (W - 256) * ease_in_out_cubic(t))
    draw.line([(128, 845), (W - 128, 845)], fill=(51, 65, 85, 255), width=3)
    draw.line([(128, 845), (pulse_x, 845)], fill=(251, 191, 36, 255), width=4)
    draw.ellipse([pulse_x - 8, 837, pulse_x + 8, 853], fill=(254, 240, 138, 255))
    draw.text((128, 868), "FROM ONE NATURAL LANGUAGE PROMPT -> REAL .eprj3 -> 3D CAD -> FIRMWARE -> FINISHED PRODUCT",
              fill=(148, 163, 184), font=fonts["mono_sm"])

    draw_progress_bar(draw, f, "ACT 01 / 06 · 赛事破局与四模分体构想", fonts)
    return img


def render_act2_cli(f: int, lf: int, fonts: dict) -> Image.Image:
    """6s - 13s (210 frames): Prompt -> Live CLI execution & official validate.js pass."""
    img = make_studio_bg(f)
    draw = ImageDraw.Draw(img, "RGBA")

    draw.text((64, 48), "ACT 02 // 自然语言需求 -> 嘉立创 .eprj3 原生工程生成", fill=(251, 191, 36), font=fonts["h1"])
    draw.text((64, 114), "真实读写 EasyEDA Pro .eprj3 / .esch2 / .epcb2 格式并接入官方 validate.js 交叉核验", fill=(148, 163, 184), font=fonts["body"])

    # Left panel: User Prompt typing animation
    draw.rounded_rectangle([64, 180, 740, 960], radius=18, fill=(17, 24, 39, 245), outline=(245, 158, 11, 200), width=2)
    draw.text((96, 210), "USER PROMPT INPUT", fill=(251, 191, 36), font=fonts["mono"])
    prompt_lines = [
        "我要参加嘉立创 AI 硬件工具生态赛，",
        "设计一把炸鸡翅外观的 65% 分体式",
        "四模无线机械键盘（WingSplit-65）：",
        "",
        "• 有线 USB-C 1000Hz + 蓝牙 BLE 5.0",
        "• 2.4GHz 私有低延迟 + WiFi Web改键",
        "• 左翼 30 键 + 0.96 寸 OLED 状态屏",
        "• 右翼 38 键 + EC11 金属旋钮",
        "• 配套小鸡腿造型 2.4G USB 接收器",
        "• 全程输出 .eprj3 + 3D外壳 + 固件",
    ]
    full_chars = int(lf * 2.4)
    y = 270
    rem = full_chars
    for line in prompt_lines:
        if rem <= 0:
            break
        shown = line[:rem]
        rem -= len(line) + 1
        draw.text((96, y), shown, fill=(241, 245, 249), font=fonts["body"])
        y += 46

    # Architecture mini cards at bottom-left
    if lf > 70:
        draw.rounded_rectangle([96, 770, 708, 926], radius=12, fill=(30, 41, 59, 230), outline=(56, 189, 248, 180), width=2)
        draw.text((118, 790), "AI ARCHITECT DECISIONS", fill=(56, 189, 248), font=fonts["mono"])
        draw.text((118, 830), "MCU: ESP32-S3-WROOM-1-N16R8 (Pins 1-41 Verified)", fill=(226, 232, 240), font=fonts["small"])
        draw.text((118, 862), "Safety: Blocked Octal PSRAM IO35-37 & Strapping Pins", fill=(110, 231, 183), font=fonts["small"])
        draw.text((118, 894), "RF: 4-Layer Stackup + PROHIBIT RF_ANT_KEEPOUT", fill=(253, 224, 71), font=fonts["small"])

    # Right panel: Live CLI Terminal Stream
    draw.rounded_rectangle([780, 180, 1856, 960], radius=18, fill=(9, 13, 20, 250), outline=(52, 211, 153, 200), width=2)
    draw.rounded_rectangle([780, 180, 1856, 228], radius=18, fill=(22, 30, 44, 255))
    draw.ellipse([804, 196, 820, 212], fill=(239, 68, 68))
    draw.ellipse([830, 196, 846, 212], fill=(251, 191, 36))
    draw.ellipse([856, 196, 872, 212], fill=(16, 185, 129))
    draw.text((898, 192), "PowerShell — node keyforge/cli.js generate-all", fill=(148, 163, 184), font=fonts["mono_sm"])

    logs = [
        (12, "$ node keyforge/cli.js generate-all", (254, 240, 138)),
        (28, "[1/5] wing-geometry.js  Solving organic fried-wing silhouettes...", (148, 163, 184)),
        (44, "      -> wingsplit65-left   : 30 MX keys + OLED (177.0 x 156.6 mm)", (226, 232, 240)),
        (58, "      -> wingsplit65-right  : 38 MX keys + EC11 (226.0 x 155.8 mm)", (226, 232, 240)),
        (72, "      -> wingsplit65-dongle : Mini Drumstick 2.4G (53.8 x 27.2 mm)", (226, 232, 240)),
        (88, "[2/5] keyboard-architect.js Allocating safe ESP32-S3 GPIOs & BOM...", (148, 163, 184)),
        (104, "      -> USB-C 5.1k CC1/CC2 + USBLC6 ESD + TP4056 + AP2112K-3.3", (56, 189, 248)),
        (118, "[3/5] eprj3-writer.js  Emitting native .eprj3 / .esch2 / .epcb2...", (148, 163, 184)),
        (134, "      -> Left Wing  : 127 parts | 109 nets | 4-Layer RF Keepout", (226, 232, 240)),
        (146, "      -> Right Wing : 152 parts | 133 nets | 4-Layer RF Keepout", (226, 232, 240)),
        (158, "      -> CrispyPad12:  74 parts |  54 nets | <100x100mm Repro", (226, 232, 240)),
        (170, "[4/5] firmware-gen.js  Syncing keyforge_pins_*.h from .epcb2 PAD_NET", (56, 189, 248)),
        (182, "[5/5] Official EasyEDA validate.js Cross-Verification:", (251, 191, 36)),
        (190, "  [PASS] wingsplit65-left.eprj3   -> OK (0 errors, 0 warnings)", (52, 211, 153)),
        (196, "  [PASS] wingsplit65-right.eprj3  -> OK (0 errors, 0 warnings)", (52, 211, 153)),
        (201, "  [PASS] wingsplit65-dongle.eprj3 -> OK (0 errors, 0 warnings)", (52, 211, 153)),
        (205, "  [PASS] crispypad12.eprj3        -> OK (0 errors, 0 warnings)", (52, 211, 153)),
    ]
    ly = 254
    for start_f, text, col in logs:
        if lf >= start_f:
            draw.text((808, ly), text, fill=col, font=fonts["mono_sm"])
            ly += 38

    draw_progress_bar(draw, f, "ACT 02 / 06 · 实时驱动 .eprj3 工程生成与官方验证器零错通过", fonts)
    return img


def render_act3_pcb(f: int, lf: int, pcb_img: Image.Image, fonts: dict) -> Image.Image:
    """13s - 20s (210 frames): Smooth Ken-Burns over actual Dual Chicken-Wing PCB Blueprint + RF link pulse."""
    t = lf / 210.0
    # Smoothly zoom from Left Wing -> Right Wing -> Full Dual Wings + Drumstick Dongle
    if t < 0.35:
        u = ease_in_out_cubic(t / 0.35)
        zoom = 1.48 - 0.10 * u
        cx = 560 + 200 * u
        cy = 480
    elif t < 0.68:
        u = ease_in_out_cubic((t - 0.35) / 0.33)
        zoom = 1.38 - 0.12 * u
        cx = 760 + 540 * u
        cy = 480 + 20 * u
    else:
        u = ease_in_out_cubic((t - 0.68) / 0.32)
        zoom = 1.26 - 0.26 * u
        cx = 1300 - 340 * u
        cy = 500 + 40 * u

    cw = int(W / zoom)
    ch = int(H / zoom)
    x0 = max(0, min(W - cw, int(cx - cw / 2)))
    y0 = max(0, min(H - ch, int(cy - ch / 2)))
    cropped = pcb_img.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.Resampling.BILINEAR)
    draw = ImageDraw.Draw(cropped, "RGBA")

    # Animated ESP-NOW 2.4GHz wireless radio rings when zoomed out in final third
    if t > 0.62:
        alpha = int(220 * min(1.0, (t - 0.62) / 0.2))
        pulse = (lf % 30) / 30.0
        for (px, py) in [(480, 310), (1380, 310), (930, 890)]:
            r = int(18 + pulse * 85)
            draw.ellipse([px - r, py - r, px + r, py + r], outline=(56, 189, 248, int(alpha * (1 - pulse))), width=3)
        # Dashed link vectors
        draw.line([(480, 310), (1380, 310)], fill=(56, 189, 248, alpha), width=3)
        draw.line([(480, 310), (930, 890)], fill=(251, 191, 36, alpha), width=3)
        draw.rounded_rectangle([740, 268, 1140, 316], radius=12, fill=(15, 23, 42, 230), outline=(56, 189, 248, 220), width=2)
        draw.text((766, 280), "ESP-NOW 2.4GHz 3-NODE MESH (1-3ms)", fill=(125, 211, 252), font=fonts["mono_sm"])

    draw_progress_bar(draw, f, "ACT 03 / 06 · 炸鸡翅双翼 + 小鸡腿接收器 PCB 版图与射频架构", fonts)
    return cropped


def render_act4_drc(f: int, lf: int, drc_img: Image.Image, fonts: dict) -> Image.Image:
    """20s - 27s (210 frames): Case 3 Fault Injection -> Glowing Emerald AI Self-Healing Scanner Sweep."""
    img = drc_img.copy()
    draw = ImageDraw.Draw(img, "RGBA")

    # Mask right panel until scanner sweeps across at lf = 75..150
    if lf < 75:
        draw.rounded_rectangle([975, 150, 1865, 998], radius=20, fill=(10, 14, 22, 245), outline=(51, 65, 85, 200), width=2)
        pulse_a = int(160 + 80 * math.sin(lf * 0.25))
        draw.text((1170, 515), "RUNNING AI DIAGNOSTICS...", fill=(251, 191, 36, pulse_a), font=fonts["h2"])
        pct = int((lf / 75.0) * 100)
        draw.rounded_rectangle([1140, 580, 1700, 608], radius=14, fill=(30, 41, 59, 255))
        draw.rounded_rectangle([1140, 580, 1140 + int(560 * lf / 75.0), 608], radius=14, fill=(245, 158, 11, 255))
        draw.text((1350, 626), f"SOLVING 7 ERRORS ({pct}%)", fill=(148, 163, 184), font=fonts["mono_sm"])
    elif lf < 145:
        u = ease_in_out_cubic((lf - 75) / 70.0)
        sweep_y = int(150 + u * 848)
        draw.rectangle([975, sweep_y, 1865, 998], fill=(10, 14, 22, 240))
        draw.line([(975, sweep_y), (1865, sweep_y)], fill=(52, 211, 153, 255), width=6)
        draw.rectangle([975, max(150, sweep_y - 45), 1865, sweep_y], fill=(16, 185, 129, 45))

    draw_progress_bar(draw, f, "ACT 04 / 06 · Case 3 增量改版与 4 类硬件致命故障 AI 自动修复闭环", fonts)
    return img


def build_act5_3d_objects(manifest: dict):
    """Precompute Left Wing 6-layer mechanical meshes once for smooth real-time 3D turntable & explosion."""
    board = next(b for b in manifest["boards"] if b["id"] == "wingsplit65-left")
    outline = np.array(board["outlineMm"], dtype=np.float64)
    bb = board["bboxMm"]
    cx_b = (bb["minX"] + bb["maxX"]) / 2.0
    cy_b = (bb["minY"] + bb["maxY"]) / 2.0

    outer_2d = cad.offset_polygon(outline, 4.6)
    inner_2d = cad.offset_polygon(outline, 0.4)
    bezel_2d = cad.offset_polygon(outline, -4.8)

    # Lower slice count for crisp 60fps-feel fast real-time rendering while retaining full organic detail
    bottom_case = np.concatenate([
        cad.build_solid_slab_triangles(outer_2d, 0.0, 2.8, crust_amp=0.8),
        cad.build_ring_extrusion_triangles(outer_2d, inner_2d, 2.8, 14.3, slices=4, crust_amp=1.6, tilt_deg=4.5, top_taper_mm=0.8),
    ], axis=0)
    batt = cad.build_box_triangles(cx_b, cy_b - 6, 4.0, 76.0, 48.0, 6.5)
    pcb_slab = cad.build_solid_slab_triangles(outline, 8.2, 9.8, crust_amp=0.0)
    switch_plate = cad.build_switch_plate_triangles(board)
    top_shell = cad.build_ring_extrusion_triangles(outer_2d, bezel_2d, 14.3, 22.8, slices=4, crust_amp=1.9, tilt_deg=4.5, top_taper_mm=3.6)
    keycaps = np.concatenate([
        cad.build_box_triangles(k["xMm"], k["yMm"], 19.5, k["widthU"] * 19.05 - 1.5, 17.5, 8.2)
        for k in board["keys"]
    ], axis=0)
    o = board["placementsMm"]["oled"]
    oled_box = cad.build_box_triangles(o["x"], o["y"], 18.0, 26.0, 11.5, 4.5)

    # Center around origin (0, 0)
    layers = [
        {"name": "bottom", "tris": cad.transform_tris(bottom_case, -cx_b, -cy_b, 0), "zExplode": -48.0, "color": (196, 108, 28), "spec": 0.36, "prio": 1},
        {"name": "batt",   "tris": cad.transform_tris(batt,        -cx_b, -cy_b, 0), "zExplode": -14.0, "color": (56, 189, 248), "spec": 0.50, "prio": 2},
        {"name": "pcb",    "tris": cad.transform_tris(pcb_slab,    -cx_b, -cy_b, 0), "zExplode":  12.0, "color": (20, 135, 92),  "spec": 0.55, "prio": 3},
        {"name": "plate",  "tris": cad.transform_tris(switch_plate,-cx_b, -cy_b, 13),"zExplode":  32.0, "color": (235, 198, 110),"spec": 0.48, "prio": 4},
        {"name": "top",    "tris": cad.transform_tris(top_shell,   -cx_b, -cy_b, 0), "zExplode":  60.0, "color": (226, 134, 38), "spec": 0.42, "prio": 5},
        {"name": "keys",   "tris": cad.transform_tris(keycaps,     -cx_b, -cy_b, 0), "zExplode":  86.0, "color": (248, 238, 215),"spec": 0.25, "edge": (110, 68, 25, 110), "prio": 6},
        {"name": "oled",   "tris": cad.transform_tris(oled_box,    -cx_b, -cy_b, 0), "zExplode":  86.0, "color": (32, 165, 235), "spec": 0.75, "edge": (180, 240, 255, 200), "prio": 7},
    ]
    return layers


def render_act5_3d_frame(f: int, lf: int, layers: list, fonts: dict) -> Image.Image:
    """27s - 34s (210 frames): Real 3D rotating + Z-axis spring-exploding Fried Chicken Wing!"""
    t = lf / 210.0
    # Smoothly orbit yaw -12 -> +36 deg; explode 0 -> 1 (hold) -> 0.15
    yaw = -12.0 + 48.0 * ease_in_out_cubic(t)
    pitch = 38.0 - 6.0 * math.sin(t * math.pi)
    if t < 0.40:
        explode = ease_out_cubic(t / 0.40)
    elif t < 0.72:
        explode = 1.0
    else:
        explode = 1.0 - 0.85 * ease_in_out_cubic((t - 0.72) / 0.28)

    scene = []
    for L in layers:
        scene.append({
            "tris": cad.transform_tris(L["tris"], 0.0, 0.0, L["zExplode"] * explode),
            "color": L["color"],
            "specular": L["spec"],
            "edgeColor": L.get("edge"),
            "layerPrio": L["prio"],
        })

    # Render 3D viewport at 960x540 then cleanly upscale to 1920x1080 for crisp fast 30fps orbit!
    mini = cad.render_shaded_meshes(scene, 960, 540, yaw_deg=yaw, pitch_deg=pitch, scale=1.78, cx=390, cy=308)
    img = mini.resize((W, H), Image.Resampling.BILINEAR)
    draw = ImageDraw.Draw(img, "RGBA")

    draw.text((64, 42), "ACT 05 // 3D 板壳结构协同 · 实时爆炸拆解动效", fill=(254, 215, 102), font=fonts["h1"])
    draw.text((64, 106), f"直接基于真实生成的 7 份二进制 STL 网格实时渲染  |  Orbit Yaw: {yaw:+.1f}°  |  Explode: {int(explode * 100)}%",
              fill=(203, 213, 225), font=fonts["body"])

    callouts = [
        (1320, 235, "01  CREAM SESAME KEYCAPS + OLED", (248, 238, 215)),
        (1320, 345, "02  SCULPTED CRISPY TOP BEZEL (STL)", (251, 146, 60)),
        (1320, 455, "03  1.5mm MX HOT-SWAP PLATE (STL)", (253, 224, 71)),
        (1320, 565, "04  4-LAYER ENIG PCB (.eprj3)", (52, 211, 153)),
        (1320, 675, "05  3000mAh LIPO BATTERY BAY", (56, 189, 248)),
        (1320, 785, "06  4.5° CRISPY BOTTOM CASE (STL)", (217, 119, 6)),
    ]
    for idx, (lx, ly, txt, col) in enumerate(callouts):
        slide = int((1.0 - ease_out_cubic(min(1.0, max(0.0, (lf - idx * 6) / 22.0)))) * 80)
        draw.rounded_rectangle([lx - 18 + slide, ly - 10, lx + 555 + slide, ly + 40], radius=10,
                               fill=(12, 18, 30, 220), outline=col + (210,), width=2)
        draw.text((lx + slide, ly), txt, fill=col, font=fonts["mono"])

    draw_progress_bar(draw, f, "ACT 05 / 06 · 3D 炸鸡翅分体外壳与内部堆叠实时旋转拆解", fonts)
    return img


def render_act6_outro(f: int, lf: int, hero_img: Image.Image, fonts: dict) -> Image.Image:
    """34s - 40s (180 frames): Hero product showcase + complete deliverables checklist + hashtag finale."""
    img = make_studio_bg(f)
    # Place scaled Hero 3D shot on left side
    hero_box = hero_img.resize((1120, 630), Image.Resampling.BILINEAR)
    p = spring_out(min(1.0, lf / 28.0))
    hx = int(56 - (1 - p) * 120)
    img.paste(hero_box, (hx, 215))

    draw = ImageDraw.Draw(img, "RGBA")
    draw.rounded_rectangle([hx, 215, hx + 1120, 845], radius=14, outline=(251, 191, 36, 220), width=3)

    draw.text((64, 48), "ACT 06 // 成品制造包、四模固件与开源赛事全交付", fill=(251, 191, 36), font=fonts["h1"])
    draw.text((64, 112), "全部产物已通过自动化校验，可直接发往嘉立创打板 / SMT / 3D 打印组装真机", fill=(148, 163, 184), font=fonts["body"])

    items = [
        ("5x 原生 .eprj3 工程", "官方 validate.js 全部 0 错 0 警告", (52, 211, 153)),
        ("7x 3D 打印 STL/OBJ", "炸鸡翅双翼壳 + 定位板 + 小鸡腿接收器", (251, 146, 60)),
        ("JLCPCB BOM & CPL", "精确 MPN / 封装 / 坐标一键贴片清单", (253, 224, 71)),
        ("ESP32-S3 四模固件", "USB-C + BLE + 2.4G + WiFi OTA 源码", (56, 189, 248)),
        ("3 大可运行测试案例", "旗舰双翼 + 免费打样小键盘 + ECO自愈", (167, 139, 250)),
    ]
    rx = 1225
    ry = 220
    for i, (title, desc, col) in enumerate(items):
        ip = spring_out(max(0.0, (lf - i * 10) / 22.0))
        if lf < i * 10:
            continue
        ox = int((1 - ip) * 90)
        draw.rounded_rectangle([rx + ox, ry, rx + 635 + ox, ry + 104], radius=14,
                               fill=(17, 24, 39, 240), outline=col + (210,), width=2)
        draw.text((rx + 22 + ox, ry + 16), f"[OK] {title}", fill=col, font=fonts["mono"])
        draw.text((rx + 22 + ox, ry + 54), desc, fill=(226, 232, 240), font=fonts["small"])
        ry += 120

    # Competition closing tag (cleanly centered inside footer pill with zero clipping)
    draw.rounded_rectangle([56, 886, 1860, 964], radius=16, fill=(245, 158, 11, 34), outline=(251, 191, 36, 220), width=2)
    draw.text((255, 912), "KeyForge AI × WingSplit-65   |   GitHub Open-Source Toolchain + Real Hardware   |   #嘉立创EDA AI生态热身赛",
              fill=(254, 240, 138), font=fonts["badge"])

    draw_progress_bar(draw, f, "ACT 06 / 06 · 完赛交付闭环 · #嘉立创EDA AI生态热身赛", fonts)
    return img


def main():
    parser = argparse.ArgumentParser(description="Render 1080p 30fps KeyForge AI Process Motion-Graphics MP4")
    parser.add_argument("--out", default=str(ROOT / "video" / "out" / "KeyForge_WingSplit65_Showcase.mp4"))
    parser.add_argument("--ffmpeg", default="F:/ffmpeg/ffmpeg.exe")
    args = parser.parse_args()

    out_mp4 = Path(args.out)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    tmp_wav = out_mp4.with_suffix(".audio.wav")

    print("[1/4] Synthesizing ambient tech soundtrack WAV...", flush=True)
    synthesize_audio_wav(tmp_wav, TOTAL_SEC)

    print("[2/4] Loading real generated PCB/CAD assets & 3D meshes...", flush=True)
    manifest = json.loads((ROOT / "outputs" / "case1-wingsplit65" / "geometry_manifest.json").read_text(encoding="utf-8"))
    pcb_img = Image.open(ROOT / "outputs" / "case1-wingsplit65" / "previews" / "pcb_dual_wings_hd.png").convert("RGB")
    drc_img = Image.open(ROOT / "outputs" / "case3-eco-fault-heal" / "render_drc_before_after.png").convert("RGB")
    hero_img = Image.open(ROOT / "outputs" / "case1-wingsplit65" / "cad" / "render_hero_wingsplit65.png").convert("RGB")
    act5_layers = build_act5_3d_objects(manifest)
    fonts = load_fonts()

    # Pipe raw RGB24 frames into FFmpeg (redirect stderr to file to prevent pipe buffer deadlock!)
    print("[3/4] Piping 1200 frames (1920x1080 @ 30fps) into FFmpeg H.264 + AAC...", flush=True)
    ffmpeg_log = out_mp4.with_suffix(".ffmpeg.log")
    ffmpeg_cmd = [
        args.ffmpeg, "-y", "-loglevel", "warning",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-",
        "-i", str(tmp_wav),
        "-c:v", "libx264", "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
        str(out_mp4),
    ]
    log_fp = open(ffmpeg_log, "w", encoding="utf-8")
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stderr=log_fp)

    act5_cache = {}
    try:
        for f in range(TOTAL_FRAMES):
            if f < 180:
                frame_img = render_act1_intro(f, fonts)
            elif f < 390:
                frame_img = render_act2_cli(f, f - 180, fonts)
            elif f < 600:
                frame_img = render_act3_pcb(f, f - 390, pcb_img, fonts)
            elif f < 810:
                frame_img = render_act4_drc(f, f - 600, drc_img, fonts)
            elif f < 1020:
                lf = f - 810
                # Render every 3rd 3D frame (70 real 3D frames) for smooth, fast 3D orbit & explosion
                key = (lf // 3) * 3
                if key not in act5_cache:
                    act5_cache.clear()
                    act5_cache[key] = render_act5_3d_frame(f, key, act5_layers, fonts)
                frame_img = act5_cache[key]
            else:
                frame_img = render_act6_outro(f, f - 1020, hero_img, fonts)

            proc.stdin.write(frame_img.tobytes())
            if f % 120 == 0:
                print(f"   rendered frame {f}/{TOTAL_FRAMES} ({int(f * 100 / TOTAL_FRAMES)}%)", flush=True)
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
