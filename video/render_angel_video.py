#!/usr/bin/env python3
"""
render_angel_video.py — 纯中文旗舰硬件发布动效宣传片渲染器 (1920x1080 @ 30fps,
42s, H.264 + 立体声 AAC) — SeraphSplit-65 天使之翼 & 独立无线魔法棒旋钮。

特色:
  - 全程采用思源黑体 (Noto Sans SC) 纯正中文排版与苹果/红点级工业设计留白美学
  - 展示 4 项最新定型升级：左右翼单大空格、右翼无旋钮纯对称星徽、独立无线魔法棒
    旋钮控制器（SeraphWand）、紧凑矩形 PCB 与矩形定位板内嵌雕塑天使羽翼外壳
  - 6 幕丝滑 18 帧交叉溶变 + 定制立体声天籁竖琴与大九和弦柔光配乐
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
    for c in candidates:
        if os.path.exists(c):
            try:
                return ImageFont.truetype(c, size)
            except Exception:
                pass
    return ImageFont.load_default()


def load_fonts():
    return {
        "display": load_font(62, bold=True),
        "h1": load_font(40, bold=True),
        "h2": load_font(24, bold=True),
        "h3": load_font(20, bold=True),
        "body": load_font(19, bold=False),
        "eyebrow": load_font(17, bold=True),
        "small": load_font(16, bold=False),
        "mono": load_font(17, bold=False),
        "mono_b": load_font(18, bold=True),
    }


def synthesize_celestial_audio_wav(out_wav: Path, duration_sec: float):
    """立体声天籁竖琴琶音 + 梦幻大九和弦柔光氛围配乐。"""
    sr = 44100
    n = int(sr * duration_sec)
    t = np.linspace(0, duration_sec, n, endpoint=False, dtype=np.float64)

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

    harp_rate = 3.5
    step = (t * harp_rate).astype(int)
    harp_notes = np.array([
        523.25, 659.25, 783.99, 987.77, 1174.66, 987.77, 783.99, 659.25,
        587.33, 739.99, 880.00, 1174.66, 1318.51, 1174.66, 880.00, 739.99,
    ])
    hf = harp_notes[step % len(harp_notes)]
    phase_note = (t * harp_rate) % 1.0
    harp_env = np.exp(-phase_note * 6.5) * np.minimum(1.0, phase_note / 0.015) * 0.095
    pan_l = 0.65 + 0.35 * np.sin(step * 0.9)
    pan_r = 0.65 - 0.35 * np.sin(step * 0.9)
    harp_wave = np.sin(2 * math.pi * hf * t) + 0.25 * np.sin(2 * math.pi * hf * 2.0 * t)
    left += harp_wave * harp_env * pan_l
    right += harp_wave * harp_env * pan_r

    bp = (t * 1.4) % 1.0
    breath = np.sin(2 * math.pi * 65.41 * t) * (0.5 + 0.5 * np.sin(math.pi * bp)) * 0.14
    left += breath
    right += breath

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
    if not light_bg:
        draw.rectangle([0, H - 52, W, H], fill=(12, 14, 24, 215))
    else:
        draw.rectangle([0, H - 52, W, H], fill=(248, 244, 242, 200))
    bar_bg = (212, 202, 206, 200) if light_bg else (46, 44, 62, 220)
    bar_fg = (206, 126, 134, 255) if light_bg else (238, 184, 166, 255)
    txt_l = (76, 68, 84) if light_bg else (196, 198, 220)
    txt_r = (176, 98, 106) if light_bg else (242, 188, 170)
    draw.rectangle([0, H - 4, W, H], fill=bar_bg)
    draw.rectangle([0, H - 4, int(W * frac), H], fill=bar_fg)
    draw.text((56, H - 38), chapter, fill=txt_l, font=fonts["small"])
    if tag:
        tw = draw.textlength(tag, font=fonts["small"])
        draw.text((W - 56 - tw, H - 38), tag, fill=txt_r, font=fonts["small"])


def render_act1_hero(f: int, lf: int, hero_hd: Image.Image, fonts: dict) -> Image.Image:
    """0s - 7s: 轻盈开场 — 标题严格居于左上留白区，100% 不遮挡天使双翼与中央独立魔法棒。"""
    t = lf / 210.0
    zoom = 1.01 + 0.055 * ease_in_out_sine(t)
    frame = ken_burns(hero_hd, zoom=zoom, cx_norm=0.50, cy_norm=0.52)
    if lf < 22:
        frame = ImageEnhance.Brightness(frame).enhance(0.15 + 0.85 * ease_out_cubic(lf / 22.0))
    draw = ImageDraw.Draw(frame, "RGBA")

    p1 = ease_out_cubic(max(0.0, (lf - 12) / 26.0))
    p2 = ease_out_cubic(max(0.0, (lf - 26) / 26.0))

    if lf > 10:
        dy = int((1.0 - p1) * 20)
        a1 = int(255 * p1)
        draw.text((58, 36 + dy), "KeyForge AI  ×  #嘉立创EDA AI生态热身赛", fill=(176, 98, 106, a1), font=fonts["eyebrow"])
        draw.text((56, 68 + dy), "天使之翼", fill=(36, 32, 48, a1), font=fonts["display"])
        draw.text((58, 146 + dy), "SeraphSplit-65 · 四模分体机械键盘", fill=(78, 66, 88, a1), font=fonts["h2"])
    if lf > 24:
        dy2 = int((1.0 - p2) * 16)
        a2 = int(242 * p2)
        draw.text((58, 188 + dy2), "左右单大空格  ·  独立无线魔法棒旋钮", fill=(148, 86, 96, a2), font=fonts["h3"])
        # Right-top serene four-mode badge in empty marble corner
        t_r1 = "USB-C 1000Hz  ·  BLE 5.0"
        t_r2 = "2.4GHz 四节点  ·  WiFi 改键"
        draw.text((W - 58 - draw.textlength(t_r1, font=fonts["h3"]), 54 + dy2), t_r1, fill=(76, 66, 86, a2), font=fonts["h3"])
        draw.text((W - 58 - draw.textlength(t_r2, font=fonts["small"]), 88 + dy2), t_r2, fill=(124, 112, 134, a2), font=fonts["small"])

    draw_editorial_footer(draw, f, "01 / 06   少女天使之翼工业设计与独立魔法棒旋钮概念", fonts, "KeyForge AI · AI Agent 赛道", light_bg=True)
    return frame


def render_act2_macro_cli(f: int, lf: int, macro_hd: Image.Image, fonts: dict) -> Image.Image:
    """7s - 14s: 左侧独立魔法棒旋钮微距，右侧 AI 自动生成 4 板矩形 .eprj3 与官方零错校验。"""
    t = lf / 210.0
    canvas = Image.new("RGB", (W, H), (14, 16, 26))

    zoom = 1.04 + 0.06 * ease_in_out_sine(t)
    crop_m = ken_burns(macro_hd, zoom=zoom, cx_norm=0.45 + 0.08 * t, cy_norm=0.50).crop((150, 0, 1060, H))
    canvas.paste(crop_m, (0, 0))

    draw = ImageDraw.Draw(canvas, "RGBA")
    for x in range(720, 910):
        a = int(255 * ((x - 720) / 190.0) ** 1.35)
        draw.line([(x, 0), (x, H)], fill=(14, 16, 26, a), width=1)
    draw.line([(910, 62), (910, H - 72)], fill=(238, 184, 166, 55), width=1)

    rx = 956
    draw.text((rx, 62), "02  ·  AI 硬件工程智能体自动合成", fill=(242, 188, 170), font=fonts["eyebrow"])
    draw.text((rx, 94), "一句话直出四板嘉立创 .eprj3 工程", fill=(252, 249, 252), font=fonts["h1"])
    draw.text((rx, 154), "PCB 与定位板采用紧凑矩形降本增韧，仅 3D 外壳雕琢天使双翼与魔法棒", fill=(184, 188, 212), font=fonts["small"])

    draw.rounded_rectangle([rx, 204, W - 56, 942], radius=16, fill=(20, 22, 36, 255), outline=(238, 184, 166, 68), width=1)
    draw.line([(rx, 252), (W - 56, 252)], fill=(238, 184, 166, 48), width=1)
    draw.ellipse([rx + 22, 222, rx + 34, 234], fill=(244, 164, 192))
    draw.ellipse([rx + 42, 222, rx + 54, 234], fill=(238, 184, 166))
    draw.ellipse([rx + 62, 222, rx + 74, 234], fill=(147, 197, 253))
    draw.text((rx + 96, 218), "KeyForge AI CLI  —  node keyforge/cli.js generate-all", fill=(182, 186, 208), font=fonts["small"])

    lines = [
        (6,   "$ node keyforge/cli.js generate-all", (249, 200, 184)),
        (18,  "[几何求解] 矩形低废料 PCB + 雕塑天使羽翼/魔法棒外壳套合", (184, 188, 212)),
        (32,  "  左翼矩形板：29 键单大空格 + OLED   (156 × 126 mm)", (246, 244, 252)),
        (46,  "  右翼矩形板：37 键单大空格 无旋钮   (190 × 126 mm)", (246, 244, 252)),
        (60,  "  独立魔法棒：EC11 旋钮 + 6 珠光环   ( 30 × 148 mm)", (249, 178, 208)),
        (74,  "  圣羽接收器：2.4G 四节点无线中枢    ( 48 ×  18 mm)", (156, 206, 255)),
        (92,  "[电路架构] ESP32-S3-N16R8 引脚自动避让 PSRAM 与启动脚", (184, 188, 212)),
        (106, "  四层哑光白沉金 ENIG · 2.4GHz 天线全层净空禁铜", (249, 168, 212)),
        (122, "[固件联动] 从 .epcb2 网表实时同步 4 份 C++ 引脚头文件", (249, 200, 184)),
        (138, "[官方校验] 嘉立创 easyeda-eprj3-skill/scripts/validate.js：", (246, 244, 252)),
        (148, "  通过  seraphsplit65-left.eprj3     0 错误 · 0 警告", (110, 231, 183)),
        (156, "  通过  seraphsplit65-right.eprj3    0 错误 · 0 警告", (110, 231, 183)),
        (164, "  通过  seraphsplit65-wand.eprj3     0 错误 · 0 警告", (110, 231, 183)),
        (172, "  通过  seraphsplit65-dongle.eprj3   0 错误 · 0 警告", (110, 231, 183)),
        (180, "  通过  crispypad12.eprj3            0 错误 · 0 警告", (110, 231, 183)),
    ]
    ly = 276
    for sf, txt, col in lines:
        if lf >= sf:
            draw.text((rx + 24, ly), txt, fill=col, font=fonts["mono"])
            ly += 42

    # High-contrast frosted pill badge over bright macro bottom-left
    draw.rounded_rectangle([40, H - 118, 635, H - 68], radius=14, fill=(18, 20, 34, 218), outline=(238, 184, 166, 120), width=1)
    draw.text((62, H - 104), "独立无线魔法棒旋钮：玫瑰金滚花星环 + 蛋白石按键 + 底部 USB-C", fill=(250, 244, 246), font=fonts["small"])

    draw_editorial_footer(draw, f, "02 / 06   四板 .EPRJ3 工程全自动生成与官方零错校验", fonts, "#嘉立创EDA AI生态热身赛")
    return canvas


def render_act3_pcb(f: int, lf: int, pcb_hd: Image.Image, fonts: dict) -> Image.Image:
    """14s - 21s: 中文四板矩形哑光白沉金 PCB 蓝图 + ESP-NOW 2.4G 四节点星型组网动效。"""
    t = lf / 210.0
    if t < 0.34:
        u = ease_in_out_sine(t / 0.34)
        frame = ken_burns(pcb_hd, zoom=1.22 - 0.08 * u, cx_norm=0.38 + 0.18 * u, cy_norm=0.48)
    elif t < 0.62:
        u = ease_in_out_sine((t - 0.34) / 0.28)
        frame = ken_burns(pcb_hd, zoom=1.14 - 0.14 * u, cx_norm=0.56 - 0.06 * u, cy_norm=0.49)
    else:
        frame = pcb_hd.copy()

    draw = ImageDraw.Draw(frame, "RGBA")
    if t > 0.64:
        alpha = int(235 * min(1.0, (t - 0.64) / 0.18))
        pulse = (lf % 36) / 36.0
        # 4 ESP32-S3 nodes: Left Wing, Right Wing, Magic Wand, Feather 2.4G Dongle
        n_left = (370, 304)
        n_right = (1296, 304)
        n_wand = (1716, 294)
        n_dongle = (812, 872)
        for (px, py) in [n_left, n_right, n_wand, n_dongle]:
            r = int(14 + pulse * 62)
            draw.ellipse([px - r, py - r, px + r, py + r], outline=(244, 174, 198, int(alpha * (1 - pulse))), width=2)
        draw.line([n_left, n_right], fill=(238, 184, 166, int(alpha * 0.80)), width=2)
        draw.line([n_right, n_wand], fill=(244, 164, 192, int(alpha * 0.82)), width=2)
        draw.line([n_left, n_dongle], fill=(147, 197, 253, int(alpha * 0.85)), width=2)
        draw.line([n_wand, n_dongle], fill=(244, 164, 192, int(alpha * 0.72)), width=2)

        badge_x0, badge_x1 = 560, 1360
        draw.rounded_rectangle([badge_x0, 178, badge_x1, 228], radius=25, fill=(18, 20, 34, 244), outline=(238, 184, 166, alpha), width=1)
        btxt = "ESP-NOW 2.4GHz 四节点低延迟组网 · 左翼 / 右翼 / 魔法棒 / 圣羽接收器"
        btw = draw.textlength(btxt, font=fonts["mono_b"])
        draw.text(((badge_x0 + badge_x1 - btw) / 2, 191), btxt, fill=(252, 249, 252, alpha), font=fonts["mono_b"])

    draw_editorial_footer(draw, f, "03 / 06   四板紧凑矩形哑光白沉金 PCB 架构蓝图", fonts, "4 块主板 · 328 颗器件 · 0 DRC")
    return frame


def build_chinese_case3_dashboard(fonts: dict) -> Image.Image:
    """原生纯中文 1080p 案例三（增量改板 ECO 与 AI 闭环硬件自愈）双栏高清对照面板。"""
    img = Image.new("RGB", (W, H), (14, 16, 26))
    draw = ImageDraw.Draw(img, "RGBA")
    for x in range(0, W, 64):
        draw.line([(x, 0), (x, H)], fill=(238, 184, 166, 10), width=1)
    for y in range(0, H, 64):
        draw.line([(0, y), (W, y)], fill=(238, 184, 166, 10), width=1)

    draw.text((64, 28), "04  ·  案例三 · 增量工程改板 (ECO) 与 AI 闭环硬件自愈实测", fill=(242, 188, 170), font=fonts["eyebrow"])
    draw.text((64, 58), "零坐标漂移增量改板 · 自动捕获 4 类 7 项致命缺陷并自愈至零错", fill=(252, 249, 252), font=fonts["h1"])
    draw.line([(64, 134), (W - 64, 134)], fill=(238, 184, 166, 65), width=2)

    # Left panel (Fault injection) & Right panel (AI Self-Healed)
    draw.rounded_rectangle([64, 156, 938, 996], radius=18, fill=(24, 16, 24, 248), outline=(244, 114, 142, 110), width=1)
    draw.rounded_rectangle([982, 156, 1856, 996], radius=18, fill=(14, 26, 26, 248), outline=(110, 231, 183, 125), width=1)

    draw.ellipse([92, 184, 108, 200], fill=(244, 102, 132))
    draw.text((120, 178), "阶段二 · 故障注入检出（共捕获 7 项致命错误）", fill=(253, 164, 175), font=fonts["h2"])
    draw.ellipse([1010, 184, 1026, 200], fill=(52, 211, 153))
    draw.text((1038, 178), "阶段三 · KeyForge AI 闭环自愈（0 错误 · 轴位零漂移）", fill=(110, 231, 183), font=fonts["h2"])

    faults = [
        ("PSRAM 引脚冲突  [KF_ERC_PSRAM_CONFLICT]", "U1 第 28 脚（八线 PSRAM 专用脚 IO35）被误绑至矩阵行线 ROW_0"),
        ("USB-C 缺失 CC 下拉  [KF_ERC_USB_CC]", "缺少 R1/R2 两颗 5.1kΩ 下拉电阻，C-to-C 线接入主机无法供电枚举"),
        ("矩阵防鬼键二极管 D1 反接  [KF_ERC_DIODE_POLARITY]", "D1 阴极/阳极接反导致列扫行矩阵短路，无法正常触发按键"),
        ("矩阵防鬼键二极管 D2 反接  [KF_ERC_DIODE_POLARITY]", "D2 极性与 COL2ROW 方向相反，触发串联鬼键异常"),
        ("矩阵防鬼键二极管 D3 反接  [KF_ERC_DIODE_POLARITY]", "D3 极性与 COL2ROW 方向相反，阻断按键扫描回路"),
        ("射频天线净空区器件入侵  [KF_DRC_RF_KEEPOUT_COMP]", "退耦电容 C4 坐标闯入 2.4GHz 板载天线禁布区，严重衰减无线信号"),
        ("射频天线净空区铜线穿越  [KF_DRC_RF_KEEPOUT_TRACK]", "顶层 3V3 电源铜线横穿 RF_ANT_KEEPOUT 区域，触发射频失配"),
    ]
    fixes = [
        ("已修复 · 释放 PSRAM 专用脚并安全重映射", "解除 Pin 28 (IO35) 绑定为 NC，将 ROW_0 自动重映射至安全脚 Pin 4 (IO4)"),
        ("已修复 · 自动补齐 USB-C 5.1kΩ 规范下拉网络", "在 J1 接口旁原位恢复 R1(USB_CC1→GND) 与 R2(USB_CC2→GND)"),
        ("已修复 · 自动翻转 D1 二极管至 COL2ROW 规范极性", "重连 D1 引脚：Pin 1 (K) → ROW_0，Pin 2 (A) → KNET_1"),
        ("已修复 · 自动翻转 D2 二极管至 COL2ROW 规范极性", "重连 D2 引脚：Pin 1 (K) → ROW_0，Pin 2 (A) → KNET_2"),
        ("已修复 · 自动翻转 D3 二极管至 COL2ROW 规范极性", "重连 D3 引脚：Pin 1 (K) → ROW_0，Pin 2 (A) → KNET_3"),
        ("已修复 · 移出射频禁布区并就近归位退耦电容", "将 C4 平移至 U1 电源引脚旁安全坐标，天线净空区 100% 净空"),
        ("已修复 · 清除违规天线区走线并通过官方复验", "移除违规 3V3 穿越线段；12 颗轴体坐标 0.00mm 漂移，官方校验 0 错"),
    ]

    for i in range(7):
        y0 = 232 + i * 102
        draw.rounded_rectangle([88, y0, 914, y0 + 88], radius=12, fill=(36, 20, 30, 235), outline=(244, 114, 142, 85), width=1)
        draw.text((108, y0 + 14), faults[i][0], fill=(253, 164, 175), font=fonts["h3"])
        draw.text((108, y0 + 48), faults[i][1], fill=(224, 204, 212), font=fonts["small"])

        draw.rounded_rectangle([1006, y0, 1832, y0 + 88], radius=12, fill=(18, 36, 34, 235), outline=(110, 231, 183, 95), width=1)
        draw.text((1026, y0 + 14), fixes[i][0], fill=(110, 231, 183), font=fonts["h3"])
        draw.text((1026, y0 + 48), fixes[i][1], fill=(208, 236, 224), font=fonts["small"])

    return img


def render_act4_drc(f: int, lf: int, drc_zh: Image.Image, fonts: dict) -> Image.Image:
    """21s - 28s: 纯中文案例三增量改板 ECO 与 AI 闭环硬件自愈激光扫描。"""
    frame = drc_zh.copy()
    draw = ImageDraw.Draw(frame, "RGBA")

    if lf < 64:
        draw.rounded_rectangle([982, 156, 1856, 996], radius=18, fill=(14, 16, 26, 252), outline=(238, 184, 166, 95), width=1)
        pct = int((lf / 64.0) * 100)
        t1 = "KeyForge AI 闭环硬件自愈引擎"
        t2 = f"正在自动修复 7 项 ERC / 射频净空 / 二极管极性缺陷 · {pct}%"
        draw.text((1419 - draw.textlength(t1, font=fonts["h2"]) / 2, 505), t1, fill=(242, 188, 170), font=fonts["h2"])
        draw.rounded_rectangle([1156, 566, 1682, 578], radius=6, fill=(44, 42, 62, 255))
        draw.rounded_rectangle([1156, 566, 1156 + int(526 * lf / 64.0), 578], radius=6, fill=(244, 164, 192, 255))
        draw.text((1419 - draw.textlength(t2, font=fonts["small"]) / 2, 598), t2, fill=(192, 196, 218), font=fonts["small"])
    elif lf < 140:
        u = ease_in_out_sine((lf - 64) / 76.0)
        sy = int(160 + u * 832)
        draw.rectangle([984, sy, 1854, 994], fill=(14, 16, 26, 248))
        draw.line([(984, sy), (1854, sy)], fill=(244, 174, 198, 255), width=4)
        draw.rectangle([984, max(160, sy - 42), 1854, sy], fill=(244, 174, 198, 42))

    draw_editorial_footer(draw, f, "04 / 06   案例三 · 增量工程改板与闭环硬件自愈验证", fonts, "7 项致命故障 -> 0 错误通过")
    return frame


def render_act5_exploded(f: int, lf: int, exp_hd: Image.Image, fonts: dict) -> Image.Image:
    """28s - 35s: 完整展现左右双翼 + 矩形板 + 独立魔法棒 + 圣羽接收器爆炸图，底部 3×2 悬浮中文结构卡零遮挡！"""
    t = lf / 210.0
    # Frame the full exploded scene slightly upward so bottom dock sits below the lower shadow!
    canvas = Image.new("RGB", (W, H), (235, 224, 218))
    zoom = 1.03 - 0.03 * ease_in_out_sine(t)
    exp_crop = ken_burns(exp_hd, zoom=zoom, cx_norm=0.50, cy_norm=0.52)
    # Scale into upper 76% band cleanly preserving full 16:9 width & showing Magic Wand + Dongle on right!
    vis_h = 780
    vis_w = int(round(vis_h * (16.0 / 9.0)))
    scaled = exp_crop.resize((vis_w, vis_h), Image.Resampling.LANCZOS)
    canvas.paste(scaled, ((W - vis_w) // 2, 0))

    draw = ImageDraw.Draw(canvas, "RGBA")
    # Gentle edge blend left/right into warm pearlescent studio wall
    pad_x = (W - vis_w) // 2
    if pad_x > 0:
        for i in range(60):
            a = int(255 * (1.0 - i / 60.0))
            draw.line([(pad_x + i, 0), (pad_x + i, vis_h)], fill=(235, 224, 218, a), width=1)
            draw.line([(W - pad_x - i, 0), (W - pad_x - i, vis_h)], fill=(235, 224, 218, a), width=1)

    # Top-left clean dark-ink title on open pearl canvas (zero overlap with hardware!)
    draw.text((58, 28), "05  ·  可量产结构与板壳 3D 协同设计", fill=(176, 98, 106), font=fonts["eyebrow"])
    draw.text((56, 56), "矩形内胆 · 天使羽翼与魔法棒外甲", fill=(36, 32, 48), font=fonts["h1"])

    # Bottom 2-row x 3-col frosted twilight-glass engineering spec dock (100% clear of all exploded parts!)
    dock_y0, dock_y1 = 744, 1012
    draw.rounded_rectangle([52, dock_y0, W - 52, dock_y1], radius=20, fill=(16, 18, 30, 236), outline=(238, 184, 166, 145), width=1)

    callouts = [
        ("01", "左右单大空格 & 纯净双翼上盖", "底排合并单颗蛋白石大空格，右翼无旋钮纯对称"),
        ("02", "独立无线魔法棒旋钮 (SeraphWand)", "玫瑰金滚花星环 EC11 + 蛋白石按键 + 6 珠光环"),
        ("03", "紧凑矩形 1.5mm 玫瑰金定位板", "无需异形羽翼切割，CNC 降本增韧且精准对齐轴孔"),
        ("04", "紧凑矩形 4 层哑光白沉金 PCB", "极低嘉立创拼板废料率，四板直出 SMT BOM/CPL"),
        ("05", "天使之翼雕塑底壳（内置矩形板仓）", "珠光白羽翼外观 + M2.5 定位柱 + 樱粉/冰蓝羽尖"),
        ("06", "圣羽 2.4G 四节点接收器", "48×18mm 迷你矩形主板内嵌蛋白石圣羽外壳"),
    ]
    col_w = (W - 144) // 3
    for i, (num, title, sub) in enumerate(callouts):
        p = ease_out_cubic(max(0.0, (lf - (10 + i * 10)) / 20.0))
        if lf < 10 + i * 10:
            continue
        col = i % 3
        row = i // 3
        cx = 78 + col * col_w
        cy = dock_y0 + 22 + row * 124
        dy = int((1.0 - p) * 14)
        a = int(255 * p)
        if col > 0:
            draw.line([(cx - 18, cy + 8), (cx - 18, cy + 94)], fill=(238, 184, 166, int(55 * p)), width=1)
        draw.text((cx, cy + 10 + dy), num, fill=(244, 164, 192, a), font=fonts["mono_b"])
        draw.text((cx + 38, cy + 6 + dy), title, fill=(252, 249, 252, a), font=fonts["h3"])
        draw.text((cx + 38, cy + 44 + dy), sub, fill=(186, 190, 214, int(238 * p)), font=fonts["small"])

    draw_editorial_footer(draw, f, "05 / 06   矩形内胆 × 雕塑天使羽翼与魔法棒 3D 爆炸拆解", fonts, "9 组可打印 STL · PBR 3D 交互模型", light_bg=True)
    return canvas


def render_act6_finale(f: int, lf: int, hero_hd: Image.Image, fonts: dict) -> Image.Image:
    """35s - 42s: 优雅收官 — 标题严格避让魔法棒顶冠，底部四模无线生态与开源清单。"""
    t = lf / 210.0
    bg = ken_burns(hero_hd, zoom=1.05 - 0.04 * ease_in_out_sine(t), cx_norm=0.50, cy_norm=0.50)
    bg = ImageEnhance.Brightness(bg).enhance(0.94)
    draw = ImageDraw.Draw(bg, "RGBA")

    p = ease_out_cubic(min(1.0, lf / 28.0))
    dy = int((1.0 - p) * 16)
    draw.text((58, 38 + dy), "嘉立创四层白沉金打样 / SMT 贴片 / 3D 打印全链路就绪", fill=(176, 98, 106), font=fonts["eyebrow"])
    draw.text((56, 68 + dy), "KeyForge AI", fill=(36, 32, 48), font=fonts["display"])
    draw.text((58, 146 + dy), "× 天使之翼 · 独立魔法棒全栈开源", fill=(78, 66, 88), font=fonts["h2"])

    dock_y = 702
    draw.rounded_rectangle([64, dock_y, W - 64, 974], radius=22, fill=(18, 20, 32, 234), outline=(238, 184, 166, 155), width=1)
    modes = [
        ("有线 USB-C 1000Hz", "原生 OTG 全键无冲 · ESD 静电防护"),
        ("蓝牙 BLE 5.0", "NimBLE 三主机切换 · 锂电低功耗休眠"),
        ("2.4GHz 四节点组网", "左翼 / 右翼 / 魔法棒直连圣羽接收器"),
        ("WiFi 网页工作台", "按需唤醒浏览器改键 & 无线 OTA 升级"),
    ]
    col_w = (W - 128) // 4
    for i, (m_t, m_s) in enumerate(modes):
        mx = 96 + i * col_w
        if i > 0:
            draw.line([(64 + i * col_w, dock_y + 26), (64 + i * col_w, dock_y + 144)], fill=(238, 184, 166, 65), width=1)
        dot_c = (244, 164, 192, 255) if i % 2 == 0 else (147, 197, 253, 255)
        draw.ellipse([mx, dock_y + 36, mx + 10, dock_y + 46], fill=dot_c)
        draw.text((mx + 22, dock_y + 24), m_t, fill=(252, 249, 252), font=fonts["h2"])
        draw.text((mx, dock_y + 74), m_s, fill=(192, 194, 218), font=fonts["small"])

    draw.line([(96, dock_y + 164), (W - 96, dock_y + 164)], fill=(238, 184, 166, 65), width=1)
    draw.text((96, dock_y + 186),
              "6 套官方零错 .eprj3 工程   ·   9 组可打印 3D STL + PBR 模型   ·   4 板嘉立创 BOM / CPL   ·   ESP32-S3 四节点固件",
              fill=(248, 246, 252), font=fonts["mono_b"])
    draw.text((96, dock_y + 224),
              "#嘉立创EDA AI生态热身赛   ·   AI Agent 赛道全栈硬件工程开源交付（炸鸡翅旧版已双备份保留）",
              fill=(244, 174, 198), font=fonts["small"])

    if lf > 180:
        fade = 1.0 - (lf - 180) / 30.0
        bg = ImageEnhance.Brightness(bg).enhance(max(0.0, fade))
        draw = ImageDraw.Draw(bg, "RGBA")

    draw_editorial_footer(draw, f, "06 / 06   KEYFORGE AI × 天使之翼 · 独立无线魔法棒旋钮", fonts, "#嘉立创EDA AI生态热身赛", light_bg=True)
    return bg


def main():
    parser = argparse.ArgumentParser(description="渲染 SeraphSplit-65 天使之翼纯中文 42s 1080p 动效介绍片")
    parser.add_argument("--out", default=str(ROOT / "video" / "out" / "KeyForge_SeraphSplit65_AngelWings.mp4"))
    parser.add_argument("--ffmpeg", default="F:/ffmpeg/ffmpeg.exe")
    args = parser.parse_args()

    out_mp4 = Path(args.out)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    tmp_wav = out_mp4.with_suffix(".audio.wav")
    ffmpeg_log = out_mp4.with_suffix(".ffmpeg.log")

    print("[1/4] Synthesizing stereo Celestial Harp + Angelic Major-9th score...", flush=True)
    synthesize_celestial_audio_wav(tmp_wav, TOTAL_SEC)

    print("[2/4] Loading V2 Angel Wings + Magic Wand CMF & Chinese 4-Board PCB assets...", flush=True)
    cad_dir = ROOT / "outputs" / "case1-seraphsplit65" / "cad"
    hero_hd = fit_cover(Image.open(cad_dir / "studio_angel_hero.jpg").convert("RGB"), W, H)
    macro_hd = fit_cover(Image.open(cad_dir / "studio_angel_macro.jpg").convert("RGB"), W, H)
    exp_hd = fit_cover(Image.open(cad_dir / "studio_angel_exploded.jpg").convert("RGB"), W, H)
    pcb_hd = fit_cover(Image.open(ROOT / "outputs" / "case1-seraphsplit65" / "previews" / "pcb_angel_wings_hd.png").convert("RGB"), W, H)
    fonts = load_fonts()
    drc_hd = build_chinese_case3_dashboard(fonts)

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
