import React from 'react';
import {
  AbsoluteFill,
  Sequence,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';

export interface ShowcaseProps {
  hashtag: string;
  productName: string;
}

const TitleCard: React.FC<{ hashtag: string; productName: string }> = ({ hashtag, productName }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const scale = spring({ frame, fps, config: { damping: 14, stiffness: 120 } });
  const opacity = interpolate(frame, [0, 18], [0, 1], { extrapolateRight: 'clamp' });

  return (
    <AbsoluteFill
      style={{
        background: 'radial-gradient(circle at 30% 25%, #24190e 0%, #0b0f17 70%)',
        justifyContent: 'center',
        alignItems: 'center',
        fontFamily: 'system-ui, sans-serif',
        color: '#f9fafb',
      }}
    >
      <div style={{ transform: `scale(${scale})`, opacity, textAlign: 'center', padding: 64 }}>
        <div
          style={{
            display: 'inline-block',
            padding: '10px 24px',
            borderRadius: 999,
            border: '2px solid #f59e0b',
            color: '#fcd34d',
            fontSize: 24,
            fontWeight: 700,
            marginBottom: 28,
          }}
        >
          {hashtag} · AI AGENT TRACK
        </div>
        <h1 style={{ fontSize: 96, margin: 0, color: '#fbbf24', letterSpacing: '-0.02em' }}>
          KeyForge AI × {productName}
        </h1>
        <p style={{ fontSize: 34, color: '#cbd5e1', marginTop: 24 }}>
          炸鸡翅分体 65% 四模机械键盘 · 嘉立创 EDA `.eprj3` + 3D 板壳 + 固件端到端生成
        </p>
      </div>
    </AbsoluteFill>
  );
};

const PipelineSlide: React.FC<{ title: string; subtitle: string; bullets: string[]; accent: string }> = ({
  title,
  subtitle,
  bullets,
  accent,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={{ backgroundColor: '#0b0f17', padding: 90, fontFamily: 'system-ui, sans-serif', color: '#f3f4f6' }}>
      <h2 style={{ fontSize: 58, color: accent, margin: 0 }}>{title}</h2>
      <p style={{ fontSize: 28, color: '#94a3b8', marginTop: 12, marginBottom: 44 }}>{subtitle}</p>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 22 }}>
        {bullets.map((line, i) => {
          const prog = spring({ frame: Math.max(0, frame - i * 8), fps, config: { damping: 16 } });
          return (
            <div
              key={line}
              style={{
                opacity: prog,
                transform: `translateX(${(1 - prog) * 40}px)`,
                background: '#131a26',
                borderLeft: `6px solid ${accent}`,
                borderRadius: 12,
                padding: '22px 30px',
                fontSize: 30,
              }}
            >
              {line}
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

export const KeyForgeShowcase: React.FC<ShowcaseProps> = ({ hashtag, productName }) => {
  return (
    <AbsoluteFill style={{ backgroundColor: '#0b0f17' }}>
      <Sequence from={0} durationInFrames={180}>
        <TitleCard hashtag={hashtag} productName={productName} />
      </Sequence>
      <Sequence from={180} durationInFrames={240}>
        <PipelineSlide
          title="ACT 02 // EASYEDA PRO .eprj3 NATIVE SYNTHESIS"
          subtitle="From natural language prompt to 3 verified .eprj3 boards in one command"
          accent="#fbbf24"
          bullets={[
            'Left Crispy Wing: 30 MX Hot-Swap Keys + 0.96" OLED + ESP32-S3 (127 Parts)',
            'Right Crispy Wing: 38 MX Hot-Swap Keys + EC11 Knob + ESP32-S3 (152 Parts)',
            'Mini Drumstick 2.4G Dongle: ESP-NOW -> TinyUSB 1000Hz HID (15 Parts)',
            'Cross-validated by official EasyEDA validate.js: 0 Errors, 0 Warnings',
          ]}
        />
      </Sequence>
      <Sequence from={420} durationInFrames={240}>
        <PipelineSlide
          title="ACT 03 // QUAD-MODE WIRELESS ARCHITECTURE"
          subtitle="Native ESP32-S3-WROOM-1-N16R8 single-module RF + USB-OTG topology"
          accent="#38bdf8"
          bullets={[
            'USB-C Wired: Native OTG 1000Hz NKRO + USBLC6 ESD + Dual 5.1k CC',
            'Bluetooth 5.0 LE: Multi-host NimBLE HID across 3 paired devices',
            '2.4GHz Wireless: Encrypted CRC16 ESP-NOW Split-Sync + Drumstick Dongle',
            'WiFi Studio: On-demand SoftAP Web Keymap Configurator & Wireless OTA',
          ]}
        />
      </Sequence>
      <Sequence from={660} durationInFrames={240}>
        <PipelineSlide
          title="ACT 04 // CASE 3 ECO & HARDWARE SELF-HEALING"
          subtitle="Closed-loop fault detection and in-place .eprj3 repair"
          accent="#34d399"
          bullets={[
            'Injected 4 real hardware traps (7 total ERC/DRC errors caught)',
            'Fixed missing USB-C CC pulldowns & Octal PSRAM IO35 bus collision',
            'Cleared RF_ANT_KEEPOUT copper intrusion & reversed matrix diodes D1-D3',
            '12/12 existing switch coordinates locked & preserved -> 0 Errors',
          ]}
        />
      </Sequence>
      <Sequence from={900} durationInFrames={420}>
        <PipelineSlide
          title="ACT 05 // 3D CRISPY SHELLS + NETLIST FIRMWARE"
          subtitle={`Production-ready files for JLCPCB PCB/SMT + 3D Print | ${hashtag}`}
          accent="#fb923c"
          bullets={[
            '7 Watertight Binary STL & OBJ meshes (0 degenerate triangles)',
            'Firmware pin headers auto-extracted straight from .epcb2 PAD_NET records',
            '3 Reproducible Competition Cases + Multi-Model Evaluation Harness',
            'Full open-source commit history ready for OSHWHub submission',
          ]}
        />
      </Sequence>
    </AbsoluteFill>
  );
};
