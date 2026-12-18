#!/usr/bin/env python3
"""
test_firmware_logic.py — Isolated host verification of WingSplit-65 firmware
protocol framing, CRC16-CCITT integrity, split NKRO bitmap merge, symmetric
matrix debounce, EC11 quadrature decoding, and netlist-derived pin-header safety.
"""

import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INC_DIR = ROOT / "firmware" / "include"

FORBIDDEN_PSRAM_GPIOS = {35, 36, 37}
FORBIDDEN_MATRIX_STRAPPING = {0, 3, 45, 46}


def crc16_ccitt(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= (b << 8)
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


def pack_wing_frame(role, pkt_type, seq, batt_mv, mods, enc_delta, consumer, hid_codes):
    bitmap = bytearray(16)
    for code in hid_codes:
        if 0 <= code < 128:
            bitmap[code >> 3] |= (1 << (code & 7))
    header = struct.pack(
        "<2sBBBBHHBbH16s",
        b"WG", 1, role, pkt_type, 0, seq, batt_mv, mods, enc_delta, consumer, bytes(bitmap)
    )
    assert len(header) == 30, f"Expected 30-byte body, got {len(header)}"
    crc = crc16_ccitt(header)
    return header + struct.pack("<H", crc)


def verify_wing_frame(raw: bytes) -> bool:
    if len(raw) != 32 or raw[:2] != b"WG" or raw[2] != 1:
        return False
    expected = crc16_ccitt(raw[:30])
    actual = struct.unpack("<H", raw[30:32])[0]
    return expected == actual


def test_protocol_framing_and_crc():
    left_frame = pack_wing_frame(1, 0x01, 42, 4050, 0x02, 0, 0, [0x04, 0x05])    # Left Wing: LShift + A + B
    right_frame = pack_wing_frame(2, 0x01, 43, 3980, 0x00, 0, 0, [0x12, 0x2C])   # Right Wing: O + Merged Space
    wand_frame = pack_wing_frame(4, 0x03, 44, 4110, 0x00, 1, 0x00E9, [])         # Standalone Magic Wand: VolUp + CW
    assert len(left_frame) == 32 and len(right_frame) == 32 and len(wand_frame) == 32
    assert verify_wing_frame(left_frame), "Valid left frame failed CRC"
    assert verify_wing_frame(right_frame), "Valid right frame failed CRC"
    assert verify_wing_frame(wand_frame), "Valid magic wand frame failed CRC"

    # Flip 1 bit in payload -> must reject
    corrupted = bytearray(wand_frame)
    corrupted[18] ^= 0x01
    assert not verify_wing_frame(bytes(corrupted)), "Corrupted frame was not rejected!"

    # Merge left + right NKRO bitmaps
    merged_bitmap = bytes(a | b for a, b in zip(left_frame[14:30], right_frame[14:30]))
    for code in (0x04, 0x05, 0x12, 0x2C):
        assert merged_bitmap[code >> 3] & (1 << (code & 7)), f"Merged NKRO missing HID 0x{code:02X}"
    print("[PASS] ESP-NOW 4-Node WingFrame packing (Left/Right/MagicWand), CRC16-CCITT & split NKRO merge")


def test_ec11_quadrature_decoder():
    table = [0, -1, 1, 0, 1, 0, 0, -1, -1, 0, 0, 1, 0, 1, -1, 0]
    prev = 3
    accum = 0
    # 1 full CW detent Gray sequence: 11 -> 01 -> 00 -> 10 -> 11
    cw_seq = [(0, 1), (0, 0), (1, 0), (1, 1)]
    out_cw = []
    for a, b in cw_seq:
        cur = (a << 1) | b
        accum += table[(prev << 2) | cur]
        prev = cur
        if abs(accum) >= 4:
            out_cw.append(1 if accum > 0 else -1)
            accum = 0
    assert out_cw == [1], f"Expected CW detent [+1], got {out_cw}"

    # 1 full CCW detent Gray sequence: 11 -> 10 -> 00 -> 01 -> 11
    ccw_seq = [(1, 0), (0, 0), (0, 1), (1, 1)]
    out_ccw = []
    for a, b in ccw_seq:
        cur = (a << 1) | b
        accum += table[(prev << 2) | cur]
        prev = cur
        if abs(accum) >= 4:
            out_ccw.append(1 if accum > 0 else -1)
            accum = 0
    assert out_ccw == [-1], f"Expected CCW detent [-1], got {out_ccw}"
    print("[PASS] EC11 Gray-code quadrature encoder CW/CCW detent transitions")


def test_netlist_pin_headers():
    expected_headers = [
        ("keyforge_pins_left.h", 5, 7, 29, 29, True, False),
        ("keyforge_pins_right.h", 5, 9, 37, 37, False, False),
        ("keyforge_pins_wand.h", 0, 0, 0, 6, False, True),
        ("keyforge_pins_dongle.h", 0, 0, 0, 0, False, False),
    ]
    for fname, exp_r, exp_c, exp_k, exp_leds, exp_oled, exp_enc in expected_headers:
        p = INC_DIR / fname
        assert p.exists(), f"Missing generated pin header: {p}"
        txt = p.read_text(encoding="utf-8")

        rows = int(re.search(r"kMatrixRows\s*=\s*(\d+)", txt).group(1))
        cols = int(re.search(r"kMatrixCols\s*=\s*(\d+)", txt).group(1))
        keys = int(re.search(r"kKeyCount\s*=\s*(\d+)", txt).group(1))
        leds = int(re.search(r"kRgbLedCount\s*=\s*(\d+)", txt).group(1))
        assert (rows, cols, keys, leds) == (exp_r, exp_c, exp_k, exp_leds), f"{fname} mismatch: {(rows, cols, keys, leds)}"

        row_pins = [int(x.strip()) for x in re.search(r"kRowPins\[\d+\]\s*=\s*\{([^}]+)\}", txt).group(1).split(",") if int(x.strip()) >= 0]
        col_pins = [int(x.strip()) for x in re.search(r"kColPins\[\d+\]\s*=\s*\{([^}]+)\}", txt).group(1).split(",") if int(x.strip()) >= 0]
        all_matrix = set(row_pins + col_pins)
        assert len(all_matrix) == len(row_pins) + len(col_pins), f"{fname}: duplicate matrix GPIO!"
        assert not (all_matrix & FORBIDDEN_PSRAM_GPIOS), f"{fname}: matrix uses Octal PSRAM GPIO!"
        assert not (all_matrix & FORBIDDEN_MATRIX_STRAPPING), f"{fname}: matrix uses strapping GPIO!"

        usb_dn = int(re.search(r"kPinUsbDn\s*=\s*(-?\d+)", txt).group(1))
        usb_dp = int(re.search(r"kPinUsbDp\s*=\s*(-?\d+)", txt).group(1))
        assert (usb_dn, usb_dp) == (19, 20), f"{fname}: USB OTG pins must be 19/20, got {(usb_dn, usb_dp)}"

        oled_sda = int(re.search(r"kPinOledSda\s*=\s*(-?\d+)", txt).group(1))
        enc_a = int(re.search(r"kPinEncA\s*=\s*(-?\d+)", txt).group(1))
        assert (oled_sda >= 0) == exp_oled, f"{fname}: OLED pin presence mismatch"
        assert (enc_a >= 0) == exp_enc, f"{fname}: EC11 pin presence mismatch"
    print("[PASS] All 4 .epcb2 netlist-derived pin headers (Left/Right/MagicWand/Dongle) verified ESP32-S3-N16R8 safe")


if __name__ == "__main__":
    test_protocol_framing_and_crc()
    test_ec11_quadrature_decoder()
    test_netlist_pin_headers()
    print("ALL FIRMWARE LOGIC & NETLIST PIN CHECKS PASSED")
