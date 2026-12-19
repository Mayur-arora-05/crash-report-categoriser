"""Generate a studio-grade, interactive CrashPulse HTML dashboard.

Loads Inter + JetBrains Mono (Google Fonts) and Apache ECharts 5.5.1 (jsDelivr)
for crisp typography and animated charts, with full inline SVG chart fallbacks
when viewed offline.
"""

import json
from pathlib import Path

_HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>CrashPulse — Crash Intelligence</title>
  <link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Cdefs%3E%3ClinearGradient id='g' x1='0' y1='0' x2='1' y2='1'%3E%3Cstop offset='0' stop-color='%237c8cff'/%3E%3Cstop offset='1' stop-color='%2338bdf8'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect width='32' height='32' rx='8' fill='url(%23g)'/%3E%3Cpolyline points='27 16 22 16 19 25 13 7 10 16 5 16' fill='none' stroke='%23fff' stroke-width='2.6' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600;700&display=swap" rel="stylesheet" />
  <script src="https://cdn.jsdelivr.net/npm/echarts@5.5.1/dist/echarts.min.js"></script>
  <style>
    :root, [data-theme="dark"] {
      color-scheme: dark;
      --bg: #07090e;
      --bg-elev: #0c1018;
      --bg-sidebar: rgba(11, 14, 22, 0.88);
      --card: rgba(14, 18, 28, 0.82);
      --card-hover: rgba(20, 26, 40, 0.94);
      --card-solid: #101522;
      --surface-2: rgba(255, 255, 255, 0.04);
      --surface-3: rgba(255, 255, 255, 0.075);
      --border: rgba(255, 255, 255, 0.085);
      --border-hi: rgba(255, 255, 255, 0.19);
      --sheen: rgba(255, 255, 255, 0.09);
      --text: #f4f6fb;
      --text-2: #c3cbd9;
      --muted: #8e99b0;
      --accent: #8b9cff;
      --accent-2: #38bdf8;
      --accent-soft: rgba(139, 156, 255, 0.15);
      --accent-border: rgba(139, 156, 255, 0.34);
      --green: #34d399;
      --green-soft: rgba(52, 211, 153, 0.14);
      --green-border: rgba(52, 211, 153, 0.34);
      --amber: #fbbf24;
      --amber-soft: rgba(251, 191, 36, 0.14);
      --amber-border: rgba(251, 191, 36, 0.38);
      --rose: #fb7185;
      --rose-soft: rgba(251, 113, 133, 0.14);
      --rose-border: rgba(251, 113, 133, 0.36);
      --violet: #c490ff;
      --violet-soft: rgba(196, 144, 255, 0.15);
      --violet-border: rgba(196, 144, 255, 0.36);
      --cyan-soft: rgba(56, 189, 248, 0.14);
      --cyan-border: rgba(56, 189, 248, 0.34);
      --orb-1: rgba(99, 102, 241, 0.22);
      --orb-2: rgba(14, 165, 233, 0.16);
      --orb-3: rgba(192, 132, 252, 0.11);
      --btn-bg: linear-gradient(135deg, #f4f6fb 0%, #d4ddff 100%);
      --btn-fg: #080b12;
      --shadow: 0 22px 54px rgba(0, 0, 0, 0.48), inset 0 1px 0 var(--sheen);
      --trace-bg: #090c14;
      --grid-line: rgba(255, 255, 255, 0.036);
      --chart-text: #94a0b8;
      --chart-split: rgba(255, 255, 255, 0.07);
      --scroll-thumb: rgba(255, 255, 255, 0.16);
      --scroll-thumb-hi: rgba(255, 255, 255, 0.28);
      --chevron: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 24 24' fill='none' stroke='%2394a0b8' stroke-width='2.4' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpolyline points='6 9 12 15 18 9'/%3E%3C/svg%3E");
    }

    [data-theme="aurora"] {
      color-scheme: dark;
      --bg: #040b0e;
      --bg-elev: #071319;
      --bg-sidebar: rgba(6, 16, 21, 0.88);
      --card: rgba(8, 21, 27, 0.82);
      --card-hover: rgba(13, 31, 40, 0.94);
      --card-solid: #0a181f;
      --surface-2: rgba(45, 212, 191, 0.055);
      --surface-3: rgba(45, 212, 191, 0.10);
      --border: rgba(94, 234, 212, 0.13);
      --border-hi: rgba(94, 234, 212, 0.28);
      --sheen: rgba(153, 246, 228, 0.10);
      --text: #edfef9;
      --text-2: #ade0d7;
      --muted: #7ebcb3;
      --accent: #2dd4bf;
      --accent-2: #60a5fa;
      --accent-soft: rgba(45, 212, 191, 0.15);
      --accent-border: rgba(45, 212, 191, 0.36);
      --green: #4ade80;
      --green-soft: rgba(74, 222, 128, 0.14);
      --green-border: rgba(74, 222, 128, 0.34);
      --amber: #facc15;
      --amber-soft: rgba(250, 204, 21, 0.14);
      --amber-border: rgba(250, 204, 21, 0.38);
      --rose: #fb7185;
      --rose-soft: rgba(251, 113, 133, 0.14);
      --rose-border: rgba(251, 113, 133, 0.36);
      --violet: #b79cff;
      --violet-soft: rgba(183, 156, 255, 0.15);
      --violet-border: rgba(183, 156, 255, 0.36);
      --cyan-soft: rgba(96, 165, 250, 0.15);
      --cyan-border: rgba(96, 165, 250, 0.34);
      --orb-1: rgba(20, 184, 166, 0.24);
      --orb-2: rgba(56, 189, 248, 0.17);
      --orb-3: rgba(167, 139, 250, 0.11);
      --btn-bg: linear-gradient(135deg, #5eead4 0%, #38bdf8 100%);
      --btn-fg: #031215;
      --shadow: 0 22px 54px rgba(0, 0, 0, 0.54), inset 0 1px 0 var(--sheen);
      --trace-bg: #050f14;
      --grid-line: rgba(94, 234, 212, 0.048);
      --chart-text: #86c3ba;
      --chart-split: rgba(94, 234, 212, 0.09);
      --scroll-thumb: rgba(94, 234, 212, 0.22);
      --scroll-thumb-hi: rgba(94, 234, 212, 0.38);
      --chevron: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 24 24' fill='none' stroke='%2386c3ba' stroke-width='2.4' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpolyline points='6 9 12 15 18 9'/%3E%3C/svg%3E");
    }

    [data-theme="light"] {
      color-scheme: light;
      --bg: #f1f4f9;
      --bg-elev: #ffffff;
      --bg-sidebar: rgba(255, 255, 255, 0.90);
      --card: rgba(255, 255, 255, 0.92);
      --card-hover: #ffffff;
      --card-solid: #ffffff;
      --surface-2: rgba(15, 23, 42, 0.038);
      --surface-3: rgba(15, 23, 42, 0.072);
      --border: rgba(15, 23, 42, 0.095);
      --border-hi: rgba(15, 23, 42, 0.20);
      --sheen: rgba(255, 255, 255, 0.9);
      --text: #0f172a;
      --text-2: #334155;
      --muted: #475569;
      --accent: #4338ca;
      --accent-2: #0369a1;
      --accent-soft: rgba(67, 56, 202, 0.10);
      --accent-border: rgba(67, 56, 202, 0.28);
      --green: #047857;
      --green-soft: rgba(4, 120, 87, 0.10);
      --green-border: rgba(4, 120, 87, 0.28);
      --amber: #92400e;
      --amber-soft: rgba(180, 83, 9, 0.10);
      --amber-border: rgba(180, 83, 9, 0.28);
      --rose: #be123c;
      --rose-soft: rgba(190, 18, 60, 0.09);
      --rose-border: rgba(190, 18, 60, 0.26);
      --violet: #6d28d9;
      --violet-soft: rgba(109, 40, 217, 0.09);
      --violet-border: rgba(109, 40, 217, 0.28);
      --cyan-soft: rgba(3, 105, 161, 0.10);
      --cyan-border: rgba(3, 105, 161, 0.28);
      --orb-1: rgba(99, 102, 241, 0.10);
      --orb-2: rgba(14, 165, 233, 0.09);
      --orb-3: rgba(192, 132, 252, 0.08);
      --btn-bg: linear-gradient(135deg, #0f172a 0%, #312e81 100%);
      --btn-fg: #ffffff;
      --shadow: 0 14px 36px rgba(15, 23, 42, 0.065), inset 0 1px 0 var(--sheen);
      --trace-bg: #f8fafc;
      --grid-line: rgba(15, 23, 42, 0.042);
      --chart-text: #475569;
      --chart-split: rgba(15, 23, 42, 0.085);
      --scroll-thumb: rgba(15, 23, 42, 0.18);
      --scroll-thumb-hi: rgba(15, 23, 42, 0.32);
      --chevron: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 24 24' fill='none' stroke='%23475569' stroke-width='2.4' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpolyline points='6 9 12 15 18 9'/%3E%3C/svg%3E");
    }

    * { box-sizing: border-box; }
    html, body { margin: 0; padding: 0; min-height: 100vh; }
    body {
      font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      font-size: 13px;
      line-height: 1.48;
      color: var(--text);
      background: var(--bg);
      overflow-x: hidden;
      -webkit-font-smoothing: antialiased;
    }

    /* Custom themed scrollbars */
    * {
      scrollbar-width: thin;
      scrollbar-color: var(--scroll-thumb) transparent;
    }
    *::-webkit-scrollbar { width: 8px; height: 8px; }
    *::-webkit-scrollbar-track { background: transparent; }
    *::-webkit-scrollbar-thumb {
      background: var(--scroll-thumb);
      border-radius: 999px;
      border: 2px solid transparent;
      background-clip: content-box;
    }
    *::-webkit-scrollbar-thumb:hover {
      background: var(--scroll-thumb-hi);
      border: 2px solid transparent;
      background-clip: content-box;
    }

    /* Ambient Glow + Subtle Grid */
    .ambient { position: fixed; inset: 0; pointer-events: none; z-index: 0; overflow: hidden; }
    .ambient::before {
      content: ""; position: absolute; inset: 0;
      background-image: linear-gradient(var(--grid-line) 1px, transparent 1px), linear-gradient(90deg, var(--grid-line) 1px, transparent 1px);
      background-size: 48px 48px;
      mask-image: radial-gradient(ellipse 90% 62% at 52% 0%, black 18%, transparent 82%);
      -webkit-mask-image: radial-gradient(ellipse 90% 62% at 52% 0%, black 18%, transparent 82%);
    }
    .orb {
      position: absolute; border-radius: 50%; filter: blur(105px); opacity: 0.85;
      animation: drift 22s ease-in-out infinite alternate;
    }
    .orb.o1 { width: 540px; height: 540px; background: var(--orb-1); top: -210px; left: 6%; }
    .orb.o2 { width: 460px; height: 460px; background: var(--orb-2); top: -140px; right: 5%; animation-delay: -7s; }
    .orb.o3 { width: 380px; height: 380px; background: var(--orb-3); bottom: -180px; left: 42%; animation-delay: -13s; }
    @keyframes drift {
      0% { transform: translate(0, 0) scale(1); }
      100% { transform: translate(26px, 18px) scale(1.06); }
    }
    @keyframes fadeUp {
      from { opacity: 0; transform: translateY(8px); }
      to { opacity: 1; transform: translateY(0); }
    }
    @media (prefers-reduced-motion: reduce) {
      .orb { animation: none; }
      .view { animation: none !important; }
      * { transition-duration: 0.01ms !important; }
    }

    .mono { font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace; }
    .num { font-variant-numeric: tabular-nums; }

    /* App Shell */
    .app { position: relative; z-index: 1; display: grid; grid-template-columns: 244px minmax(0, 1fr); min-height: 100vh; }

    .sidebar {
      position: sticky; top: 0; height: 100vh; padding: 20px 14px 16px;
      display: flex; flex-direction: column; gap: 20px;
      background: var(--bg-sidebar); border-right: 1px solid var(--border);
      backdrop-filter: blur(22px); -webkit-backdrop-filter: blur(22px);
      z-index: 20;
    }
    .brand { display: flex; align-items: center; gap: 11px; padding: 2px 6px; }
    .brand-icon {
      width: 36px; height: 36px; border-radius: 11px; display: grid; place-items: center;
      background: linear-gradient(135deg, var(--accent) 0%, var(--accent-2) 100%);
      color: #fff; box-shadow: 0 8px 22px rgba(99, 102, 241, 0.32);
      flex-shrink: 0;
    }
    .brand-text { min-width: 0; }
    .brand-name { font-size: 15.5px; font-weight: 800; letter-spacing: -0.03em; line-height: 1.15; }
    .brand-sub { font-size: 10.5px; color: var(--muted); font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

    .nav-label {
      font-size: 10px; font-weight: 700; text-transform: uppercase;
      letter-spacing: 0.085em; color: var(--muted); padding: 0 10px; margin-bottom: 6px;
    }
    .nav { display: flex; flex-direction: column; gap: 4px; }
    .nav-btn {
      width: 100%; display: flex; align-items: center; justify-content: space-between; gap: 8px;
      padding: 9px 11px; border-radius: 10px; border: 1px solid transparent;
      background: transparent; color: var(--text-2); font: inherit; font-size: 12.5px; font-weight: 550;
      cursor: pointer; transition: background 0.15s ease, color 0.15s ease, border-color 0.15s ease;
    }
    .nav-btn .nl { display: flex; align-items: center; gap: 9px; white-space: nowrap; }
    .nav-btn .nr { display: flex; align-items: center; gap: 5px; }
    .nav-btn:hover { background: var(--surface-2); color: var(--text); }
    .nav-btn.active {
      background: var(--accent-soft); color: var(--text);
      border-color: var(--accent-border);
      box-shadow: inset 3px 0 0 var(--accent);
    }
    .nav-badge {
      font-family: "JetBrains Mono", monospace; font-size: 10px; font-weight: 600;
      padding: 1px 6.5px; border-radius: 999px; background: var(--surface-2); color: var(--muted);
    }
    .nav-btn.active .nav-badge { background: var(--accent-soft); color: var(--text); border: 1px solid var(--accent-border); }

    .side-box {
      padding: 12px; border-radius: 12px; background: var(--surface-2); border: 1px solid var(--border);
      font-size: 11px; color: var(--text-2);
    }
    .side-footer { margin-top: auto; display: flex; flex-direction: column; gap: 8px; }
    .theme-row { display: flex; align-items: center; justify-content: space-between; padding: 0 2px; }
    .theme-cycle {
      width: 24px; height: 24px; border-radius: 7px; border: 1px solid var(--border);
      background: var(--surface-2); color: var(--text-2); cursor: pointer;
      display: grid; place-items: center; padding: 0; transition: all 0.14s ease;
    }
    .theme-cycle:hover { border-color: var(--border-hi); color: var(--text); background: var(--surface-3); }
    .theme-swatches {
      display: grid; grid-template-columns: repeat(3, 1fr); gap: 4px;
      padding: 3px; border-radius: 10px; background: var(--surface-2); border: 1px solid var(--border);
    }
    .swatch {
      padding: 6px 4px; border-radius: 7px; border: 1px solid transparent;
      background: transparent; color: var(--muted); font: inherit; font-size: 10.5px; font-weight: 650;
      cursor: pointer; transition: all 0.15s ease; display: flex; align-items: center; justify-content: center; gap: 4px;
    }
    .swatch .sw-dot { width: 7px; height: 7px; border-radius: 50%; flex-shrink: 0; }
    .swatch:hover { color: var(--text); }
    .swatch.active {
      border-color: var(--accent-border); background: var(--card-solid); color: var(--text);
      box-shadow: 0 2px 8px rgba(0, 0, 0, 0.18);
    }
    .kbd {
      font-family: "JetBrains Mono", monospace; font-size: 9.5px; padding: 1px 5px;
      border-radius: 4px; border: 1px solid var(--border-hi); color: var(--muted);
      line-height: 1.3;
    }

    /* Main Workspace */
    .main { padding: 26px 30px 52px; max-width: 1480px; width: 100%; margin: 0 auto; }
    .view { animation: fadeUp 0.24s ease; }

    .hero-head {
      display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: 16px;
      margin-bottom: 18px;
    }
    .hero-eyebrow {
      display: inline-flex; align-items: center; gap: 7px; font-size: 10.5px; font-weight: 700;
      color: var(--accent); text-transform: uppercase; letter-spacing: 0.085em; margin-bottom: 6px;
    }
    .snap-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--accent); opacity: 0.9; }
    .hero-title {
      margin: 0; font-size: clamp(24px, 2.8vw, 33px); font-weight: 800; letter-spacing: -0.04em; line-height: 1.1;
      color: var(--text);
    }
    .hero-title.grad {
      background: linear-gradient(118deg, var(--text) 32%, var(--accent-2) 100%);
      -webkit-background-clip: text; background-clip: text; color: transparent;
    }
    .hero-sub { margin: 6px 0 0; font-size: 12.8px; color: var(--muted); max-width: 680px; }

    .hero-actions { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
    .btn-primary {
      padding: 9px 16px; border-radius: 10px; border: 0; cursor: pointer;
      background: var(--btn-bg); color: var(--btn-fg); font: inherit; font-size: 12px; font-weight: 700;
      box-shadow: 0 8px 22px rgba(0, 0, 0, 0.22); transition: transform 0.14s ease, opacity 0.14s ease;
      display: inline-flex; align-items: center; gap: 6px;
    }
    .btn-primary:hover { transform: translateY(-1px); opacity: 0.95; }
    .btn-ghost {
      padding: 7px 12px; border-radius: 9px; border: 1px solid var(--border); cursor: pointer;
      background: var(--surface-2); color: var(--text); font: inherit; font-size: 12px; font-weight: 600;
      transition: all 0.14s ease; display: inline-flex; align-items: center; gap: 6px;
    }
    .btn-ghost:hover { border-color: var(--border-hi); background: var(--surface-3); }

    /* Executive Summary Strip */
    .story-strip {
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px 18px;
      padding: 11px 16px; border-radius: 12px; margin-bottom: 16px;
      background: var(--card); border: 1px solid var(--border);
      box-shadow: inset 0 1px 0 var(--sheen);
      font-size: 12px; color: var(--text-2);
    }
    .story-items { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 16px; }
    .story-item { display: inline-flex; align-items: center; gap: 6px; }
    .story-item strong { color: var(--text); font-weight: 700; }
    .story-sep { width: 3px; height: 3px; border-radius: 50%; background: var(--border-hi); }

    /* Bento Cards */
    .card {
      position: relative; overflow: hidden; border-radius: 16px; padding: 18px 20px;
      background: var(--card); border: 1px solid var(--border);
      backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px);
      box-shadow: var(--shadow); transition: border-color 0.2s ease;
    }
    .card::after {
      content: ""; position: absolute; inset: 0; pointer-events: none; opacity: 0; transition: opacity 0.25s ease;
      background: radial-gradient(340px circle at var(--mx, 50%) var(--my, 50%), var(--accent-soft), transparent 68%);
    }
    .card:hover::after { opacity: 0.55; }
    .card:hover { border-color: var(--border-hi); }
    .card > * { position: relative; z-index: 1; }
    .card-head {
      display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: 10px;
      margin-bottom: 12px;
    }
    .card-title { font-size: 13.5px; font-weight: 700; letter-spacing: -0.015em; color: var(--text); }
    .card-sub { font-size: 11.2px; color: var(--muted); margin-top: 2px; }

    /* Segmented Controls */
    .seg {
      display: inline-flex; align-items: center; gap: 2px; padding: 3px;
      border-radius: 9px; background: var(--surface-2); border: 1px solid var(--border);
    }
    .seg-btn {
      padding: 4px 10px; border-radius: 6px; border: 0; background: transparent;
      color: var(--muted); font: inherit; font-size: 11px; font-weight: 650;
      cursor: pointer; transition: all 0.14s ease; white-space: nowrap;
    }
    .seg-btn:hover { color: var(--text); }
    .seg-btn.active { background: var(--card-solid); color: var(--text); box-shadow: 0 1px 6px rgba(0, 0, 0, 0.2); }

    /* KPI Row */
    .kpis { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; margin-bottom: 14px; }
    .kpi { padding: 17px 19px 13px; display: flex; flex-direction: column; }
    .kpi-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
    .kpi-label { font-size: 10.5px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.065em; color: var(--muted); }
    .kpi-icon {
      width: 28px; height: 28px; border-radius: 8px; display: grid; place-items: center;
      flex-shrink: 0;
    }
    .kpi-num { font-size: 34px; font-weight: 800; letter-spacing: -0.045em; line-height: 1.08; margin-top: 8px; }
    .kpi-foot { font-size: 11.2px; color: var(--text-2); margin-top: 5px; }
    .kpi-spark { width: 100%; height: 42px; margin-top: auto; padding-top: 8px; }

    .mini-bars { display: flex; align-items: flex-end; gap: 5px; height: 34px; padding-top: 4px; }
    .mini-bar-col { flex: 1; display: flex; flex-direction: column; align-items: center; gap: 2px; height: 100%; justify-content: flex-end; }
    .mini-bar-fill { width: 100%; border-radius: 4px 4px 2px 2px; min-height: 5px; transition: opacity 0.15s ease; }

    /* Overview Bento Grid */
    .bento { display: grid; grid-template-columns: repeat(12, minmax(0, 1fr)); gap: 14px; }
    .col-8 { grid-column: span 8; }
    .col-4 { grid-column: span 4; }
    .col-7 { grid-column: span 7; }
    .col-5 { grid-column: span 5; }
    .col-6 { grid-column: span 6; }
    .col-12 { grid-column: span 12; }
    .echart-box { width: 100%; height: 332px; }
    .echart-sm { width: 100%; height: 224px; }
    .echart-donut { width: 100%; height: 186px; }

    .chart-legend {
      display: flex; flex-wrap: wrap; align-items: center; gap: 6px 14px;
      margin-top: 8px; padding-top: 9px; border-top: 1px solid var(--border);
      font-size: 11px; color: var(--muted);
    }
    .lg-item { display: inline-flex; align-items: center; gap: 6px; }
    .lg-dot { width: 9px; height: 9px; border-radius: 50%; flex-shrink: 0; }
    .lg-dot.dashed { background: transparent; border: 2px dashed var(--accent-2); }

    .donut-legend { display: flex; flex-direction: column; gap: 6px; margin-top: 6px; }
    .dl-row {
      display: flex; align-items: center; justify-content: space-between; gap: 10px;
      padding: 5px 8px; border-radius: 8px; background: var(--surface-2); font-size: 11.5px;
    }
    .dl-left { display: flex; align-items: center; gap: 8px; color: var(--text-2); font-weight: 550; }
    .dl-right { display: flex; align-items: center; gap: 8px; font-family: "JetBrains Mono", monospace; font-size: 11px; }

    /* Spotlights */
    .spot-list { display: flex; flex-direction: column; gap: 9px; }
    .spot {
      width: 100%; text-align: left; padding: 12px 14px; border-radius: 12px;
      border: 1px solid var(--border); background: var(--surface-2); color: var(--text);
      cursor: pointer; transition: all 0.16s ease; display: flex; flex-direction: column; gap: 4px;
      border-left: 3px solid var(--s-col, var(--accent));
    }
    .spot:hover { border-color: var(--border-hi); border-left-color: var(--s-col, var(--accent)); background: var(--card-hover); transform: translateX(3px); }
    .spot-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
    .spot-kicker { font-size: 10px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.08em; }
    .spot-main { font-size: 14.5px; font-weight: 750; letter-spacing: -0.02em; color: var(--text); }
    .spot-meta { font-size: 11px; color: var(--text-2); }
    .spot-desc { font-size: 11px; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

    /* Overview Top 5 Leaderboard */
    .leader-table { width: 100%; border-collapse: collapse; font-size: 12px; }
    .leader-table th {
      text-align: left; padding: 8px 12px; font-size: 10px; font-weight: 700;
      text-transform: uppercase; letter-spacing: 0.07em; color: var(--muted);
      border-bottom: 1px solid var(--border);
    }
    .leader-table td { padding: 10px 12px; border-bottom: 1px solid var(--border); vertical-align: middle; }
    .leader-table tbody tr { cursor: pointer; transition: background 0.14s ease; }
    .leader-table tbody tr:hover { background: var(--surface-2); }
    .leader-table tbody tr:last-child td { border-bottom: 0; }
    .score-bar { width: 88px; height: 6px; border-radius: 999px; background: var(--surface-3); overflow: hidden; }
    .score-bar-fill { height: 100%; border-radius: 999px; }

    /* Pills */
    .pill {
      display: inline-flex; align-items: center; gap: 5px; font-size: 10px; font-weight: 700;
      padding: 2.5px 8px; border-radius: 999px; border: 1px solid transparent;
      text-transform: uppercase; letter-spacing: 0.05em; white-space: nowrap; line-height: 1.25;
    }
    .dot { width: 5.5px; height: 5.5px; border-radius: 50%; background: currentColor; flex-shrink: 0; }
    .pill.new { color: var(--green); background: var(--green-soft); border-color: var(--green-border); }
    .pill.ongoing { color: var(--accent-2); background: var(--cyan-soft); border-color: var(--cyan-border); }
    .pill.back { color: var(--amber); background: var(--amber-soft); border-color: var(--amber-border); }
    .pill.quiet { color: var(--muted); background: var(--surface-2); border-color: var(--border); }
    .pill.fatal { color: var(--rose); background: var(--rose-soft); border-color: var(--rose-border); }
    .pill.caught { color: var(--amber); background: var(--amber-soft); border-color: var(--amber-border); }
    .pill.merged { color: var(--violet); background: var(--violet-soft); border-color: var(--violet-border); }
    .pill.loop { color: var(--amber); background: var(--amber-soft); border-color: var(--amber-border); }
    .pill.delta-up { color: var(--rose); background: var(--rose-soft); border-color: var(--rose-border); }
    .pill.delta-dn { color: var(--green); background: var(--green-soft); border-color: var(--green-border); }

    /* Triage Controls */
    .toolbar { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin-bottom: 12px; }
    .search-wrap { position: relative; flex: 1; min-width: 220px; }
    .search-wrap svg {
      position: absolute; left: 12px; top: 50%; transform: translateY(-50%);
      color: var(--muted); pointer-events: none;
    }
    .search-input {
      width: 100%; padding: 9.5px 14px 9.5px 36px; border-radius: 11px;
      border: 1px solid var(--border); background: var(--card); color: var(--text); font: inherit; font-size: 12.5px;
      transition: border-color 0.15s ease, box-shadow 0.15s ease;
    }
    .search-input::placeholder { color: var(--muted); }
    .search-input:focus { outline: none; border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
    select {
      appearance: none; -webkit-appearance: none;
      padding: 9.5px 34px 9.5px 13px; border-radius: 11px;
      border: 1px solid var(--border); background-color: var(--card);
      background-image: var(--chevron); background-repeat: no-repeat; background-position: right 11px center;
      color: var(--text); font: inherit; font-size: 12px; font-weight: 600; cursor: pointer;
    }
    select:focus { outline: none; border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
    select option { background: var(--card-solid); color: var(--text); }

    .chips { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; margin-bottom: 14px; }
    .chip {
      padding: 6px 12px; border-radius: 999px; border: 1px solid var(--border);
      background: var(--card); color: var(--text-2); font: inherit; font-size: 11.5px; font-weight: 600;
      cursor: pointer; transition: all 0.14s ease;
    }
    .chip:hover { color: var(--text); border-color: var(--border-hi); background: var(--card-hover); }
    .chip.active { background: var(--btn-bg); color: var(--btn-fg); border-color: transparent; }
    .result-meta { margin-left: auto; font-size: 11px; color: var(--muted); font-family: "JetBrains Mono", monospace; }

    /* Triage Master-Detail */
    .triage-grid { display: grid; grid-template-columns: minmax(0, 4.3fr) minmax(0, 7.7fr); gap: 16px; align-items: start; }
    .list-card { padding: 0; max-height: calc(100vh - 170px); overflow-y: auto; }
    .irow {
      display: block; width: 100%; text-align: left; padding: 13px 15px; border: 0;
      border-bottom: 1px solid var(--border); background: transparent; color: var(--text);
      cursor: pointer; transition: background 0.13s ease;
    }
    .irow:last-child { border-bottom: 0; }
    .irow:hover { background: var(--surface-2); }
    .irow.selected { background: var(--accent-soft); box-shadow: inset 3px 0 0 var(--accent); }
    .irow-title {
      font-size: 12px; font-weight: 600; margin-top: 6px; line-height: 1.38;
      display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
      word-break: break-word; color: var(--text);
    }
    .irow-foot { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-top: 7px; font-size: 11px; color: var(--muted); }

    .inspector { position: sticky; top: 18px; max-height: calc(100vh - 36px); overflow-y: auto; padding: 22px; }
    .sec { padding: 17px 0; border-bottom: 1px solid var(--border); }
    .sec:first-child { padding-top: 0; }
    .sec:last-child { border-bottom: 0; padding-bottom: 0; }

    .insight-banner {
      display: flex; align-items: flex-start; gap: 10px; padding: 11px 13px; border-radius: 11px;
      margin-top: 12px; font-size: 12px; line-height: 1.42; border: 1px solid var(--border);
      background: var(--surface-2); color: var(--text-2);
    }
    .insight-banner.amber { background: var(--amber-soft); border-color: var(--amber-border); }
    .insight-banner.violet { background: var(--violet-soft); border-color: var(--violet-border); }
    .insight-banner.rose { background: var(--rose-soft); border-color: var(--rose-border); }
    .insight-banner.green { background: var(--green-soft); border-color: var(--green-border); }
    .insight-icon { font-size: 14px; line-height: 1.25; flex-shrink: 0; font-weight: 800; }
    .insight-body strong { color: var(--text); font-weight: 700; }

    .stat-row { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; margin-top: 14px; }
    .stat { padding: 11px 13px; border-radius: 11px; background: var(--surface-2); border: 1px solid var(--border); min-width: 0; }
    .stat-k { font-size: 10px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); }
    .stat-v { font-size: 18px; font-weight: 800; margin-top: 3px; letter-spacing: -0.03em; color: var(--text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .stat-sub { font-size: 10.8px; color: var(--muted); margin-top: 2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

    .two-col { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; }
    .bar-item { margin-bottom: 10px; }
    .bar-item:last-child { margin-bottom: 0; }
    .bar-hdr { display: flex; justify-content: space-between; gap: 8px; font-size: 11.5px; margin-bottom: 4px; }
    .bar-track { height: 7px; border-radius: 999px; background: var(--surface-3); overflow: hidden; }
    .bar-fill { height: 100%; border-radius: 999px; transition: width 0.35s cubic-bezier(.22,1,.36,1); }

    .sig-box {
      display: flex; align-items: center; gap: 10px; padding: 10px 12px; border-radius: 10px;
      background: var(--violet-soft); border: 1px solid var(--violet-border);
      font-size: 11.5px; margin-bottom: 7px; word-break: break-word; color: var(--text);
    }
    .sig-box:last-child { margin-bottom: 0; }

    /* Stack Trace Window */
    .trace-win { border-radius: 12px; overflow: hidden; border: 1px solid var(--border); background: var(--trace-bg); }
    .trace-chrome {
      display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
      padding: 9px 13px; background: var(--surface-2); border-bottom: 1px solid var(--border);
      font-size: 11px; color: var(--muted);
    }
    .trace-actions { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
    .dots { display: flex; gap: 6px; align-items: center; }
    .dots span { width: 10px; height: 10px; border-radius: 50%; opacity: 0.85; }
    .trace-body { overflow-x: auto; padding: 8px 0; height: auto; }
    .tl { display: flex; align-items: flex-start; gap: 12px; padding: 3.5px 14px; font-size: 11.5px; color: var(--muted); line-height: 1.5; }
    .tl > span:last-child { flex: 1; min-width: 0; white-space: pre; }
    .trace-body.wrap .tl > span:last-child,
    .tl.exc > span:last-child { white-space: pre-wrap; overflow-wrap: break-word; word-break: break-word; }
    .tl .ln { min-width: 22px; text-align: right; opacity: 0.48; user-select: none; flex-shrink: 0; }
    .tl.exc { color: var(--rose); font-weight: 600; background: var(--rose-soft); padding-top: 7px; padding-bottom: 7px; }
    .tl.app { color: var(--text); font-weight: 600; background: var(--accent-soft); box-shadow: inset 3px 0 0 var(--accent); }
    .tl.fw.hide { display: none; }
    .tl-pkg { color: var(--accent-2); font-weight: 500; }
    .tl-file { color: var(--green); }

    /* Tables */
    table { width: 100%; border-collapse: collapse; font-size: 12px; }
    th, td { text-align: left; padding: 10px 12px; border-bottom: 1px solid var(--border); }
    th {
      font-size: 10px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.065em;
      color: var(--muted); background: var(--bg-elev);
    }
    tbody tr:last-child td { border-bottom: 0; }
    tbody tr:hover td { background: var(--surface-2); }

    .sample-scroll { max-height: 320px; overflow: auto; border: 1px solid var(--border); border-radius: 11px; }
    .sample-scroll th { position: sticky; top: 0; z-index: 2; }

    /* Lifecycle Matrix */
    .matrix-controls { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 12px; }
    .matrix-legend { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; font-size: 11px; color: var(--muted); }
    .matrix-wrap { overflow: auto; max-height: calc(100vh - 245px); border-radius: 12px; }
    .matrix { border-collapse: separate; border-spacing: 0; width: 100%; min-width: 720px; }
    .matrix thead th {
      position: sticky; top: 0; z-index: 6; background: var(--card-solid);
      border-bottom: 1px solid var(--border-hi); padding: 10px 8px;
    }
    .matrix th.col-issue, .matrix td.m-name {
      position: sticky; left: 0; z-index: 4; background: var(--card-solid);
      border-right: 1px solid var(--border); min-width: 300px; max-width: 360px;
    }
    .matrix thead th.col-issue { z-index: 8; }
    .matrix th.wk { text-align: center; min-width: 96px; }
    .matrix tr.mrow { cursor: pointer; }
    .matrix tr.mrow:hover td.m-name { background: var(--card-hover); color: var(--accent); }
    .m-name {
      white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
      color: var(--text-2); padding: 8px 12px; border-bottom: 1px solid var(--border);
    }
    .m-cell-wrap { padding: 4px; border-bottom: 1px solid var(--border); text-align: center; }
    .m-cell {
      padding: 7px 8px; border-radius: 8px;
      font-family: "JetBrains Mono", monospace; font-size: 11px; font-weight: 700;
      border: 1px solid var(--border); transition: transform 0.12s ease, border-color 0.12s ease;
    }
    .matrix tr.mrow:hover .m-cell { transform: scale(1.03); border-color: var(--border-hi); }
    .m-cell.empty { opacity: 0.35; border-style: dashed; color: var(--muted); background: transparent; }
    .m-cell.c-quiet { background: var(--surface-2); color: var(--muted); font-weight: 600; }

    /* Ingestion Runs */
    .pipeline-banner {
      display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 12px; margin-bottom: 14px;
    }
    .pb-stat {
      padding: 15px 16px; border-radius: 14px; background: var(--card); border: 1px solid var(--border);
      box-shadow: var(--shadow);
    }
    .pb-v { font-size: 26px; font-weight: 800; letter-spacing: -0.04em; margin-top: 4px; line-height: 1.1; }
    .pb-sub { font-size: 11px; color: var(--muted); margin-top: 4px; }
    .comp-bar {
      display: flex; height: 9px; border-radius: 999px; overflow: hidden; gap: 2px;
      background: var(--surface-3); margin-top: 12px;
    }
    .comp-seg { height: 100%; border-radius: 999px; min-width: 4px; }
    .noise-mini-track { width: 72px; height: 6px; border-radius: 999px; background: var(--surface-3); overflow: hidden; display: inline-block; vertical-align: middle; margin-left: 6px; }
    .noise-mini-fill { height: 100%; border-radius: 999px; background: var(--amber); }

    /* Empty state */
    .empty-state { padding: 48px 24px; text-align: center; color: var(--muted); }
    .empty-state h3 { margin: 8px 0 4px; color: var(--text); font-size: 15px; }

    .toast {
      position: fixed; bottom: 22px; right: 22px; z-index: 200;
      padding: 10px 16px; border-radius: 10px; font-size: 12px; font-weight: 700;
      background: var(--btn-bg); color: var(--btn-fg); box-shadow: var(--shadow);
      opacity: 0; transform: translateY(10px); pointer-events: none; transition: all 0.2s ease;
    }
    .toast.show { opacity: 1; transform: translateY(0); }
    .hidden { display: none !important; }
    .back-btn { display: none; margin-bottom: 12px; }

    @media (max-width: 1120px) {
      .kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .pipeline-banner { grid-template-columns: repeat(3, minmax(0, 1fr)); }
      .col-8, .col-4, .col-7, .col-5, .col-6 { grid-column: span 12; }
    }
    @media (max-width: 1080px) {
      .app { grid-template-columns: 1fr; }
      .sidebar {
        position: sticky; top: 0; height: auto; flex-direction: row; flex-wrap: nowrap;
        align-items: center; gap: 10px; padding: 9px 12px;
        border-right: 0; border-bottom: 1px solid var(--border);
      }
      .brand { padding: 0; flex-shrink: 0; gap: 8px; }
      .brand-name { font-size: 14.5px; }
      .brand-sub { display: none; }
      .nav-wrap { flex: 1; min-width: 0; overflow-x: auto; scrollbar-width: none; }
      .nav-wrap::-webkit-scrollbar { display: none; }
      .nav { flex-direction: row; flex-wrap: nowrap; gap: 3px; width: max-content; }
      .nav-btn { width: auto; padding: 6.5px 9px; font-size: 12px; flex-shrink: 0; gap: 6px; }
      .nav-btn .kbd, .nav-label, .side-box { display: none; }
      .side-footer { margin-top: 0; flex-direction: row; align-items: center; flex-shrink: 0; }
      .theme-row { display: none; }
      .theme-swatches { grid-template-columns: repeat(3, auto); gap: 3px; padding: 3px; }
      .swatch { padding: 6px 7px; }
      .swatch-lbl { display: none; }
      .swatch .sw-dot { width: 9px; height: 9px; }
      .main { padding: 18px 16px 40px; }
      .triage-grid { grid-template-columns: 1fr; }
      .inspector, .list-card { position: static; max-height: none; }
      .back-btn { display: inline-flex; }
      .m-hide { display: none !important; }
    }
    @media (min-width: 1081px) {
      .m-hide { display: block !important; }
    }
    @media (max-width: 680px) {
      .kpis, .stat-row, .two-col, .pipeline-banner { grid-template-columns: 1fr; }
      .brand-name { display: none; }
      .swatch-lbl { display: none; }
      .swatch { padding: 6px 8px; }
      .result-meta { width: 100%; margin-left: 0; }
      .story-strip { padding: 10px 12px; }
    }
  </style>
</head>
<body>
  <div class="ambient" aria-hidden="true">
    <div class="orb o1"></div>
    <div class="orb o2"></div>
    <div class="orb o3"></div>
  </div>

  <div class="app">
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-icon" aria-hidden="true">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
            <polyline points="22 12 18 12 15 21 9 3 6 12 2 12"></polyline>
          </svg>
        </div>
        <div class="brand-text">
          <div class="brand-name">CrashPulse</div>
          <div class="brand-sub mono" id="sideRunSub">snapshot</div>
        </div>
      </div>

      <div class="nav-wrap">
        <div class="nav-label">Workspace</div>
        <nav class="nav" aria-label="Primary navigation">
          <button class="nav-btn active" data-view="overview" type="button">
            <span class="nl">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/></svg>
              Overview
            </span>
            <span class="nr"><span class="kbd">1</span></span>
          </button>
          <button class="nav-btn" data-view="triage" type="button">
            <span class="nl">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>
              Triage
            </span>
            <span class="nr"><span class="nav-badge" id="navIssueCount">0</span><span class="kbd">2</span></span>
          </button>
          <button class="nav-btn" data-view="matrix" type="button">
            <span class="nl">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="4" width="18" height="16" rx="2"/><line x1="3" y1="10" x2="21" y2="10"/><line x1="9" y1="4" x2="9" y2="20"/></svg>
              Lifecycle
            </span>
            <span class="nr"><span class="kbd">3</span></span>
          </button>
          <button class="nav-btn" data-view="runs" type="button">
            <span class="nl">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/></svg>
              Runs
            </span>
            <span class="nr"><span class="nav-badge" id="navRunCount">0</span><span class="kbd">4</span></span>
          </button>
        </nav>
      </div>

      <div class="side-box">
        <div style="font-weight:700;color:var(--text);margin-bottom:6px;">Shortcuts</div>
        <div style="display:flex;justify-content:space-between;margin-bottom:4px;"><span>Switch view</span><span><span class="kbd">1</span>–<span class="kbd">4</span></span></div>
        <div style="display:flex;justify-content:space-between;margin-bottom:4px;"><span>Search issues</span><span class="kbd">/</span></div>
        <div style="display:flex;justify-content:space-between;margin-bottom:4px;"><span>Next / Prev</span><span><span class="kbd">j</span> <span class="kbd">k</span></span></div>
        <div style="display:flex;justify-content:space-between;"><span>Cycle theme</span><span class="kbd">t</span></div>
      </div>

      <div class="side-footer">
        <div class="theme-row">
          <span class="nav-label" style="padding:0;margin:0;">Theme</span>
          <button id="themeBtn" class="theme-cycle" type="button" title="Cycle theme (t)" aria-label="Cycle theme">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
              <circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>
            </svg>
          </button>
        </div>
        <div class="theme-swatches" role="group" aria-label="Select theme">
          <button class="swatch" data-set-theme="dark" type="button" title="Midnight dark theme"><span class="sw-dot" style="background:#8b9cff;"></span><span class="swatch-lbl">Midnight</span></button>
          <button class="swatch" data-set-theme="aurora" type="button" title="Aurora teal theme"><span class="sw-dot" style="background:#2dd4bf;"></span><span class="swatch-lbl">Aurora</span></button>
          <button class="swatch" data-set-theme="light" type="button" title="Paper light theme"><span class="sw-dot" style="background:#4338ca;"></span><span class="swatch-lbl">Paper</span></button>
        </div>
      </div>
    </aside>

    <main class="main">
      <!-- OVERVIEW -->
      <section id="view-overview" class="view">
        <div class="hero-head">
          <div>
            <div class="hero-eyebrow"><span class="snap-dot"></span><span id="heroEyebrow">Snapshot · Crash Intelligence</span></div>
            <h1 class="hero-title grad">Focus on bugs hurting real users.</h1>
            <p class="hero-sub">Root-cause clustering, cross-release refactor linking, and retry-loop dampening from your local SQLite snapshot.</p>
          </div>
          <div class="hero-actions">
            <button class="btn-ghost" id="jumpMatrixBtn" type="button">Lifecycle Grid</button>
            <button class="btn-primary" id="jumpTriageBtn" type="button">Open Issue Triage →</button>
          </div>
        </div>

        <div class="story-strip" id="storyStrip"></div>
        <div class="kpis" id="kpiStrip"></div>

        <div class="bento">
          <div class="card col-8">
            <div class="card-head">
              <div>
                <div class="card-title">Impact vs. Retry-Loop Radar</div>
                <div class="card-sub">Bubble size = total reports · click any bubble to inspect · dashed ring = caught error</div>
              </div>
              <div class="seg" role="group" aria-label="Scatter scale">
                <button class="seg-btn active" data-scatter-mode="log" type="button">Log Scale</button>
                <button class="seg-btn" data-scatter-mode="core" type="button">Core Zoom ≤3×</button>
              </div>
            </div>
            <div class="echart-box" id="scatterChart"></div>
            <div class="chart-legend" id="scatterLegend"></div>
          </div>

          <div class="card col-4">
            <div class="card-head">
              <div>
                <div class="card-title">Spotlight Anomalies</div>
                <div class="card-sub">Key stories detected automatically</div>
              </div>
            </div>
            <div class="spot-list" id="spotList"></div>
          </div>

          <div class="card col-7">
            <div class="card-head">
              <div>
                <div class="card-title">Weekly Ingestion &amp; Noise Rate</div>
                <div class="card-sub">Valid report volume (bars) vs. duplicate &amp; invalid drop rate (amber line)</div>
              </div>
              <span class="pill back" id="noiseSummaryPill">0% noise</span>
            </div>
            <div class="echart-sm" id="weeklyChart"></div>
          </div>

          <div class="card col-5">
            <div class="card-head">
              <div>
                <div class="card-title">Issue Mix</div>
                <div class="card-sub" id="donutSub">Active severity vs. quiet fixes</div>
              </div>
              <div class="seg" role="group" aria-label="Donut mode">
                <button class="seg-btn active" data-donut-mode="severity" type="button">Severity</button>
                <button class="seg-btn" data-donut-mode="lifecycle" type="button">Lifecycle</button>
              </div>
            </div>
            <div class="echart-donut" id="statusDonut"></div>
            <div class="donut-legend" id="donutLegend"></div>
          </div>

          <div class="card col-12" style="padding:0;overflow:hidden;">
            <div class="card-head" style="padding:16px 20px 10px;margin-bottom:0;">
              <div>
                <div class="card-title">Top Priority Queue Preview</div>
                <div class="card-sub">Highest-impact active issues ranked by dampened user score — click any row to open full trace</div>
              </div>
              <button class="btn-ghost" id="viewAllIssuesBtn" type="button" style="font-size:11px;padding:5px 10px;">View all →</button>
            </div>
            <div style="overflow-x:auto;">
              <table class="leader-table" id="leaderTable"></table>
            </div>
          </div>
        </div>
      </section>

      <!-- TRIAGE -->
      <section id="view-triage" class="view hidden">
        <div class="hero-head" style="margin-bottom:14px;">
          <div>
            <div class="hero-eyebrow"><span class="snap-dot"></span> Triage Console</div>
            <h1 class="hero-title" style="font-size:26px;">Prioritised Issue Queue</h1>
          </div>
        </div>
        <div class="toolbar">
          <div class="search-wrap">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
            <input id="searchBox" class="search-input" type="search" placeholder="Search issue ID, exception, method, release...  (press /)" />
          </div>
          <select id="sortSelect" aria-label="Sort issues">
            <option value="score">Sort: Priority score</option>
            <option value="users">Sort: Unique users</option>
            <option value="reports">Sort: Total reports</option>
            <option value="ratio">Sort: Reports / user</option>
            <option value="recent">Sort: Most recent</option>
          </select>
        </div>
        <div class="chips" id="chipBar"></div>
        <div class="triage-grid">
          <div class="card list-card" id="issueList"></div>
          <div class="card inspector" id="detailPane"></div>
        </div>
      </section>

      <!-- LIFECYCLE MATRIX -->
      <section id="view-matrix" class="view hidden">
        <div class="hero-head" style="margin-bottom:14px;">
          <div>
            <div class="hero-eyebrow"><span class="snap-dot"></span> Temporal View</div>
            <h1 class="hero-title" style="font-size:26px;">Weekly Lifecycle Grid</h1>
            <p class="hero-sub">Color intensity scales with report volume each week. Click any row to jump to its stack trace and release breakdown.</p>
          </div>
        </div>
        <div class="card">
          <div class="matrix-controls">
            <div class="search-wrap" style="max-width:300px;min-width:200px;">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
              <input id="matrixSearch" class="search-input" type="search" placeholder="Filter issues..." style="padding-top:7px;padding-bottom:7px;font-size:12px;" />
            </div>
            <div class="seg" id="matrixFilterSeg" role="group" aria-label="Filter matrix">
              <button class="seg-btn active" data-matrix-filter="all" type="button">All</button>
              <button class="seg-btn" data-matrix-filter="active" type="button">Active</button>
              <button class="seg-btn" data-matrix-filter="quiet" type="button">Quiet</button>
              <button class="seg-btn" data-matrix-filter="merged" type="button">Merged</button>
              <button class="seg-btn" data-matrix-filter="rising" type="button">Rising</button>
            </div>
            <div class="matrix-legend">
              <span class="lg-item"><span class="lg-dot" style="background:var(--green);"></span>New</span>
              <span class="lg-item"><span class="lg-dot" style="background:var(--accent-2);"></span>Ongoing</span>
              <span class="lg-item"><span class="lg-dot" style="background:var(--amber);"></span>Back</span>
              <span class="lg-item"><span class="lg-dot" style="background:var(--muted);"></span>Quiet</span>
              <span style="opacity:.8;">Brighter cell = higher volume</span>
            </div>
          </div>
          <div class="matrix-wrap" id="matrixWrap"></div>
        </div>
      </section>

      <!-- RUNS -->
      <section id="view-runs" class="view hidden">
        <div class="hero-head" style="margin-bottom:14px;">
          <div>
            <div class="hero-eyebrow"><span class="snap-dot"></span> Pipeline Observatory</div>
            <h1 class="hero-title" style="font-size:26px;">Ingestion Runs</h1>
            <p class="hero-sub">Track report throughput, duplicate suppression, and malformed entries dropped across every imported weekly file.</p>
          </div>
        </div>

        <div class="pipeline-banner" id="pipelineBanner"></div>

        <div class="card" style="margin-bottom:14px;">
          <div class="card-head" style="margin-bottom:4px;">
            <div>
              <div class="card-title">Pipeline Composition</div>
              <div class="card-sub" id="compSub">Share of all raw entries processed across runs</div>
            </div>
          </div>
          <div class="comp-bar" id="compBar"></div>
          <div class="chart-legend" id="compLegend" style="border-top:0;padding-top:8px;margin-top:4px;"></div>
        </div>

        <div class="bento" style="margin-bottom:14px;">
          <div class="card col-6">
            <div class="card-head">
              <div>
                <div class="card-title">Valid Report Volume per Run</div>
                <div class="card-sub">Weekly valid reports added to SQLite with running trend</div>
              </div>
            </div>
            <div class="echart-sm" id="runsVolumeChart"></div>
          </div>
          <div class="card col-6">
            <div class="card-head">
              <div>
                <div class="card-title">Noise Dropped per Run</div>
                <div class="card-sub">Duplicates vs. invalid records on dedicated scale</div>
              </div>
            </div>
            <div class="echart-sm" id="runsNoiseChart"></div>
          </div>
        </div>

        <div class="card" style="padding:0;overflow-x:auto;">
          <table>
            <thead>
              <tr>
                <th>Run</th>
                <th>Source file</th>
                <th>Valid added</th>
                <th>WoW Δ</th>
                <th>Duplicates</th>
                <th>Invalid</th>
                <th>Dedup rate</th>
                <th>Noise rate</th>
              </tr>
            </thead>
            <tbody id="runsTable"></tbody>
          </table>
        </div>
      </section>
    </main>
  </div>

  <div id="toast" class="toast" role="status" aria-live="polite"></div>

  <script>
    const DATA = __PAYLOAD_JSON__;
    const THEMES = ["dark", "aurora", "light"];
    const THEME_LABEL = { dark: "Midnight", aurora: "Aurora", light: "Paper" };
    const PREFERS_REDUCED = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const ANIM_MS = PREFERS_REDUCED ? 0 : 320;
    const SVG_NS = "http://www.w3.org/2000/svg";

    let currentView = "overview";
    let activeChip = "all";
    let searchTerm = "";
    let sortBy = "score";
    let selectedId = DATA.issues.length ? DATA.issues[0].id : null;
    let collapseFw = false;
    let wrapTrace = true;
    let scatterMode = "log";
    let donutMode = "severity";
    let matrixFilter = "all";
    let matrixSearch = "";
    let mobileDetailOpen = false;
    let detailRenderToken = 0;

    const charts = {};
    const dirtyViews = { overview: true, runs: true };

    function el(tag, cls, text) {
      const n = document.createElement(tag);
      if (cls) n.className = cls;
      if (text !== undefined && text !== null) n.textContent = String(text);
      return n;
    }

    function svgEl(tag, attrs) {
      const n = document.createElementNS(SVG_NS, tag);
      if (attrs) {
        Object.keys(attrs).forEach((k) => n.setAttribute(k, String(attrs[k])));
      }
      return n;
    }

    function cssVar(name) {
      return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
    }

    function withAlpha(color, alpha) {
      const c = (color || "").trim();
      if (!c) return `rgba(139, 156, 255, ${alpha})`;
      if (c.startsWith("#")) {
        let hex = c.slice(1);
        if (hex.length === 3) hex = hex.split("").map((ch) => ch + ch).join("");
        if (hex.length >= 6) {
          const r = parseInt(hex.slice(0, 2), 16);
          const g = parseInt(hex.slice(2, 4), 16);
          const b = parseInt(hex.slice(4, 6), 16);
          if (!Number.isNaN(r) && !Number.isNaN(g) && !Number.isNaN(b)) {
            return `rgba(${r}, ${g}, ${b}, ${alpha})`;
          }
        }
      }
      const m = c.match(/^rgba?\(([^)]+)\)$/i);
      if (m) {
        const parts = m[1].split(",").map((s) => s.trim());
        if (parts.length >= 3) return `rgba(${parts[0]}, ${parts[1]}, ${parts[2]}, ${alpha})`;
      }
      return c;
    }

    function toast(msg) {
      const t = document.getElementById("toast");
      t.textContent = msg;
      t.classList.add("show");
      clearTimeout(toast._id);
      toast._id = setTimeout(() => t.classList.remove("show"), 2000);
    }

    function copyText(text, successMsg) {
      function fallbackCopy() {
        const ta = document.createElement("textarea");
        ta.value = text;
        ta.setAttribute("readonly", "");
        ta.style.position = "fixed";
        ta.style.top = "-9999px";
        ta.style.opacity = "0";
        document.body.appendChild(ta);
        ta.select();
        let ok = false;
        try { ok = document.execCommand("copy"); } catch (_) { ok = false; }
        document.body.removeChild(ta);
        toast(ok ? successMsg : "Copy blocked by browser");
      }
      if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(text).then(() => toast(successMsg)).catch(fallbackCopy);
      } else {
        fallbackCopy();
      }
    }

    function ratioOf(it) {
      return it.reports / Math.max(1, it.users);
    }

    function wowDelta(it) {
      const w = it.weekly || [];
      if (w.length < 2) return null;
      const cur = w[w.length - 1][1];
      const prev = w[w.length - 2][1];
      if (prev === 0 && cur === 0) return { pct: null, label: "—", dir: "flat" };
      if (prev === 0 && cur > 0) return { pct: 100, label: "new", dir: "up" };
      const pct = Math.round(((cur - prev) / prev) * 100);
      return { pct, label: `${pct > 0 ? "+" : ""}${pct}%`, dir: pct > 0 ? "up" : (pct < 0 ? "dn" : "flat") };
    }

    function fmtShortDate(iso) {
      if (!iso || iso.length < 10) return "—";
      const d = new Date(iso.slice(0, 10) + "T00:00:00Z");
      if (Number.isNaN(d.getTime())) return iso.slice(0, 10);
      return d.toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" });
    }

    function statusColor(status) {
      if (status === "new") return cssVar("--green");
      if (status === "ongoing") return cssVar("--accent-2");
      if (status === "back") return cssVar("--amber");
      return cssVar("--muted");
    }

    function classifyIssue(it) {
      if (it.status === "quiet") return { key: "quiet", label: "Quiet / Fixed", colorVar: "--muted" };
      if (ratioOf(it) >= 10) return { key: "loop", label: "Retry Loop", colorVar: "--amber" };
      if (it.sigs.length > 1) return { key: "merged", label: "Merged Refactor", colorVar: "--violet" };
      if (it.crashes > 0) return { key: "fatal", label: "Fatal Crash", colorVar: "--rose" };
      return { key: "caught", label: "Caught Error", colorVar: "--accent-2" };
    }

    function makePill(status) {
      const p = el("span", `pill ${status}`);
      p.appendChild(el("span", "dot"));
      p.appendChild(document.createTextNode(status));
      return p;
    }

    function disposeChart(id) {
      if (charts[id]) {
        try { charts[id].dispose(); } catch (_) {}
        delete charts[id];
      }
    }

    function isVisible(dom) {
      return !!(dom && dom.offsetParent !== null && dom.clientWidth > 0 && dom.clientHeight > 0);
    }

    function initChart(id) {
      if (typeof echarts === "undefined") return null;
      const dom = document.getElementById(id);
      if (!dom || !isVisible(dom)) return null;
      disposeChart(id);
      const c = echarts.init(dom, null, { renderer: "canvas" });
      charts[id] = c;
      return c;
    }

    function resizeVisibleCharts() {
      Object.keys(charts).forEach((id) => {
        const dom = document.getElementById(id);
        if (!isVisible(dom)) {
          if (id === "detailTrend") disposeChart(id);
          return;
        }
        try { charts[id].resize(); } catch (_) {}
      });
    }

    // Subtle mouse spotlight on cards
    document.addEventListener("mousemove", (e) => {
      const card = e.target.closest(".card");
      if (!card) return;
      const rect = card.getBoundingClientRect();
      card.style.setProperty("--mx", `${e.clientX - rect.left}px`);
      card.style.setProperty("--my", `${e.clientY - rect.top}px`);
    });

    function animateValue(node, target) {
      if (PREFERS_REDUCED || target === 0) {
        node.textContent = target.toLocaleString();
        return;
      }
      const dur = 420;
      const start = performance.now();
      function step(now) {
        const p = Math.min(1, (now - start) / dur);
        const eased = 1 - Math.pow(1 - p, 3);
        node.textContent = Math.round(target * eased).toLocaleString();
        if (p < 1) requestAnimationFrame(step);
      }
      requestAnimationFrame(step);
    }

    // --- SVG Fallbacks (100% offline-ready!) ---
    function renderSparkSvg(dom, vals, color, padZero = false) {
      dom.replaceChildren();
      if (!vals || !vals.length) {
        dom.appendChild(el("div", "card-sub", "No series data"));
        return;
      }
      const w = 220, h = 34, px = 4, py = 4;
      const svg = svgEl("svg", { viewBox: `0 0 ${w} ${h}`, preserveAspectRatio: "none", width: "100%", height: "34" });
      if (vals.length === 1) {
        svg.appendChild(svgEl("circle", { cx: w / 2, cy: h / 2, r: 3.5, fill: color }));
        dom.appendChild(svg);
        return;
      }
      const min = padZero ? 0 : Math.min(...vals);
      const max = Math.max(...vals);
      const span = Math.max(1, max - min);
      const pts = vals.map((v, i) => [
        px + (i / (vals.length - 1)) * (w - px * 2),
        h - py - ((v - min) / span) * (h - py * 2),
      ]);
      const lineD = pts.map(([x, y], i) => `${i ? "L" : "M"}${x.toFixed(1)},${y.toFixed(1)}`).join(" ");
      const areaD = `${lineD} L${pts[pts.length - 1][0].toFixed(1)},${h} L${pts[0][0].toFixed(1)},${h} Z`;
      const gid = "sg-" + dom.id + "-" + Math.random().toString(36).slice(2, 6);
      const defs = svgEl("defs");
      const grad = svgEl("linearGradient", { id: gid, x1: "0", y1: "0", x2: "0", y2: "1" });
      grad.appendChild(svgEl("stop", { offset: "0%", "stop-color": color, "stop-opacity": "0.34" }));
      grad.appendChild(svgEl("stop", { offset: "100%", "stop-color": color, "stop-opacity": "0.02" }));
      defs.appendChild(grad);
      svg.appendChild(defs);
      svg.appendChild(svgEl("path", { d: areaD, fill: `url(#${gid})` }));
      svg.appendChild(svgEl("path", { d: lineD, fill: "none", stroke: color, "stroke-width": "2.2", "stroke-linecap": "round", "stroke-linejoin": "round" }));
      const last = pts[pts.length - 1];
      svg.appendChild(svgEl("circle", { cx: last[0], cy: last[1], r: 3, fill: color }));
      dom.appendChild(svg);
    }

    function renderMiniBarsSvg(dom, issues, color) {
      dom.replaceChildren();
      if (!issues.length) {
        dom.appendChild(el("div", "card-sub", "0 merged"));
        return;
      }
      const wrap = el("div", "mini-bars");
      const maxS = Math.max(1, ...issues.map((i) => i.sigs.length));
      issues.slice(0, 8).forEach((it) => {
        const col = el("div", "mini-bar-col");
        const bar = el("div", "mini-bar-fill");
        bar.style.height = `${Math.max(25, (it.sigs.length / maxS) * 100)}%`;
        bar.style.background = color;
        bar.style.opacity = "0.85";
        bar.title = `${it.id}: ${it.sigs.length} linked signatures`;
        col.appendChild(bar);
        wrap.appendChild(col);
      });
      dom.appendChild(wrap);
    }

    function renderSvgBarsFallback(dom, labels, vals, color, unitSuffix = "") {
      dom.replaceChildren();
      if (!vals.length) {
        dom.appendChild(el("div", "empty-state", "No data available."));
        return;
      }
      const w = 480, h = 200, pl = 42, pr = 16, pt = 20, pb = 28;
      const svg = svgEl("svg", { viewBox: `0 0 ${w} ${h}`, width: "100%", height: "100%" });
      const max = Math.max(1, ...vals);
      const step = (w - pl - pr) / Math.max(1, vals.length);
      const bw = Math.min(48, step * 0.56);
      const tc = cssVar("--chart-text");
      const sc = cssVar("--chart-split");
      svg.appendChild(svgEl("line", { x1: pl, y1: h - pb, x2: w - pr, y2: h - pb, stroke: sc }));
      vals.forEach((v, i) => {
        const bh = ((v / max) * (h - pt - pb));
        const x = pl + i * step + (step - bw) / 2;
        const y = h - pb - bh;
        svg.appendChild(svgEl("rect", { x, y, width: bw, height: Math.max(2, bh), rx: 6, fill: color, opacity: "0.88" }));
        const tv = svgEl("text", { x: x + bw / 2, y: Math.max(12, y - 5), "text-anchor": "middle", fill: cssVar("--text"), "font-size": "10.5", "font-weight": "700" });
        tv.textContent = v.toLocaleString() + unitSuffix;
        svg.appendChild(tv);
        const tl = svgEl("text", { x: x + bw / 2, y: h - 10, "text-anchor": "middle", fill: tc, "font-size": "10.5" });
        tl.textContent = labels[i];
        svg.appendChild(tl);
      });
      dom.appendChild(svg);
    }

    function renderSvgLineFallback(dom, labels, vals, color) {
      dom.replaceChildren();
      if (!vals.length) {
        dom.appendChild(el("div", "empty-state", "No weekly trend data."));
        return;
      }
      const w = 480, h = 156, pl = 38, pr = 22, pt = 20, pb = 26;
      const svg = svgEl("svg", { viewBox: `0 0 ${w} ${h}`, width: "100%", height: "100%" });
      const max = Math.max(1, ...vals);
      const pts = vals.map((v, i) => [
        vals.length === 1 ? (w + pl - pr) / 2 : pl + (i / (vals.length - 1)) * (w - pl - pr),
        h - pb - (v / max) * (h - pt - pb),
      ]);
      const d = pts.map(([x, y], i) => `${i ? "L" : "M"}${x.toFixed(1)},${y.toFixed(1)}`).join(" ");
      svg.appendChild(svgEl("line", { x1: pl, y1: h - pb, x2: w - pr, y2: h - pb, stroke: cssVar("--chart-split") }));
      if (pts.length > 1) {
        svg.appendChild(svgEl("path", { d: `${d} L${pts[pts.length - 1][0]},${h - pb} L${pts[0][0]},${h - pb} Z`, fill: withAlpha(color, 0.2) }));
        svg.appendChild(svgEl("path", { d, fill: "none", stroke: color, "stroke-width": "2.6", "stroke-linecap": "round" }));
      }
      pts.forEach(([x, y], i) => {
        svg.appendChild(svgEl("circle", { cx: x, cy: y, r: 4.5, fill: color, stroke: cssVar("--card-solid"), "stroke-width": "2" }));
        const tv = svgEl("text", { x, y: Math.max(11, y - 9), "text-anchor": "middle", fill: cssVar("--text"), "font-size": "10.5", "font-weight": "700" });
        tv.textContent = vals[i].toLocaleString();
        svg.appendChild(tv);
        const tl = svgEl("text", { x, y: h - 9, "text-anchor": "middle", fill: cssVar("--chart-text"), "font-size": "10.5" });
        tl.textContent = labels[i];
        svg.appendChild(tl);
      });
      dom.appendChild(svg);
    }

    function renderSvgDonutFallback(dom, items, centerVal, centerLbl) {
      dom.replaceChildren();
      const total = items.reduce((s, x) => s + x.value, 0) || 1;
      const svg = svgEl("svg", { viewBox: "0 0 180 180", width: "176", height: "176" });
      svg.style.display = "block";
      svg.style.margin = "0 auto";
      const r = 64, circ = 2 * Math.PI * r;
      let offset = 0;
      items.forEach((it) => {
        const len = (it.value / total) * circ;
        svg.appendChild(svgEl("circle", {
          cx: 90, cy: 90, r, fill: "none", stroke: it.color, "stroke-width": 20,
          "stroke-dasharray": `${Math.max(1, len - 2)} ${circ}`,
          "stroke-dashoffset": -offset,
          transform: "rotate(-90 90 90)",
        }));
        offset += len;
      });
      const t1 = svgEl("text", { x: 90, y: 88, "text-anchor": "middle", fill: cssVar("--text"), "font-size": "24", "font-weight": "800" });
      t1.textContent = centerVal;
      const t2 = svgEl("text", { x: 90, y: 108, "text-anchor": "middle", fill: cssVar("--muted"), "font-size": "11", "font-weight": "600" });
      t2.textContent = centerLbl;
      svg.appendChild(t1);
      svg.appendChild(t2);
      dom.appendChild(svg);
    }

    function renderSvgScatterFallback(dom) {
      dom.replaceChildren();
      if (!DATA.issues.length) {
        dom.appendChild(el("div", "empty-state", "No issues in snapshot."));
        return;
      }
      const w = 680, h = 300, pl = 48, pr = 22, pt = 18, pb = 34;
      const svg = svgEl("svg", { viewBox: `0 0 ${w} ${h}`, width: "100%", height: "100%" });
      const maxU = Math.max(2, ...DATA.issues.map((i) => i.users));
      const maxR = scatterMode === "core" ? 3 : Math.max(2, ...DATA.issues.map((i) => ratioOf(i)));
      const maxRep = Math.max(1, ...DATA.issues.map((i) => i.reports));
      const toX = (u) => pl + (Math.log10(Math.max(1, u)) / Math.log10(maxU)) * (w - pl - pr);
      const toY = (r) => scatterMode === "core"
        ? h - pb - ((Math.min(3, Math.max(0.8, r)) - 0.8) / 2.2) * (h - pt - pb)
        : h - pb - ((Math.log10(Math.max(0.7, r)) - Math.log10(0.7)) / (Math.log10(maxR * 1.3) - Math.log10(0.7))) * (h - pt - pb);
      svg.appendChild(svgEl("line", { x1: pl, y1: h - pb, x2: w - pr, y2: h - pb, stroke: cssVar("--chart-split") }));
      svg.appendChild(svgEl("line", { x1: pl, y1: pt, x2: pl, y2: h - pb, stroke: cssVar("--chart-split") }));
      const pts = scatterMode === "core" ? DATA.issues.filter((i) => ratioOf(i) <= 3.2) : DATA.issues;
      pts.forEach((it) => {
        const cls = classifyIssue(it);
        const col = cssVar(cls.colorVar);
        const cx = toX(it.users), cy = toY(ratioOf(it));
        const r = 5 + Math.sqrt(it.reports / maxRep) * 14;
        const c = svgEl("circle", {
          cx, cy, r, fill: withAlpha(col, it.status === "quiet" ? 0.3 : 0.72),
          stroke: it.crashes > 0 ? col : cssVar("--text"), "stroke-width": "1.6",
          "stroke-dasharray": it.crashes > 0 ? "none" : "3 2",
        });
        c.style.cursor = "pointer";
        c.onclick = () => openIssue(it.id);
        const t = svgEl("title");
        t.textContent = `${it.id}: ${it.reports} reports, ${it.users} users (${ratioOf(it).toFixed(1)}×/u)`;
        c.appendChild(t);
        svg.appendChild(c);
      });
      const xl = svgEl("text", { x: (w + pl - pr) / 2, y: h - 8, "text-anchor": "middle", fill: cssVar("--chart-text"), "font-size": "11" });
      xl.textContent = "Unique Users (log scale · offline SVG view)";
      svg.appendChild(xl);
      dom.appendChild(svg);
    }

    // --- Theme & View Navigation ---
    function setTheme(theme) {
      if (!THEMES.includes(theme)) theme = "dark";
      document.documentElement.setAttribute("data-theme", theme);
      document.querySelectorAll("[data-set-theme]").forEach((b) => {
        b.classList.toggle("active", b.dataset.setTheme === theme);
      });
      const btn = document.getElementById("themeBtn");
      if (btn) btn.title = `Theme: ${THEME_LABEL[theme]} — click or press t to cycle`;
      try { localStorage.setItem("crashpulse-v2-theme", theme); } catch (_) {}

      dirtyViews.overview = true;
      dirtyViews.runs = true;
      if (currentView === "overview") {
        renderOverviewCharts();
        dirtyViews.overview = false;
      } else if (currentView === "runs") {
        renderRunsCharts();
        dirtyViews.runs = false;
      } else if (currentView === "triage") {
        renderDetail(false);
      } else if (currentView === "matrix") {
        renderMatrix();
      }
      renderKpiSparks();
    }

    function setView(v, opts = {}) {
      const prev = currentView;
      currentView = v;
      ["overview", "triage", "matrix", "runs"].forEach((name) => {
        document.getElementById(`view-${name}`).classList.toggle("hidden", name !== v);
      });
      document.querySelectorAll("[data-view]").forEach((b) => {
        b.classList.toggle("active", b.dataset.view === v);
      });

      if (prev === "triage" && v !== "triage") {
        disposeChart("detailTrend");
      }

      if (v === "overview") {
        requestAnimationFrame(() => {
          if (dirtyViews.overview || !charts.scatterChart) {
            renderOverviewCharts();
            dirtyViews.overview = false;
          } else {
            resizeVisibleCharts();
          }
          renderKpiSparks();
        });
      } else if (v === "triage") {
        if (!opts.fromIssue) mobileDetailOpen = false;
        syncMobileTriageVisibility();
        renderChips();
        renderList();
        renderDetail(!!opts.fromIssue);
        if (opts.fromIssue) scrollSelectedRow();
      } else if (v === "matrix") {
        renderMatrix();
      } else if (v === "runs") {
        requestAnimationFrame(() => {
          if (dirtyViews.runs || !charts.runsVolumeChart) {
            renderRunsCharts();
            dirtyViews.runs = false;
          } else {
            resizeVisibleCharts();
          }
        });
      }
      if (!opts.keepScroll) window.scrollTo({ top: 0, behavior: PREFERS_REDUCED ? "auto" : "smooth" });
    }

    function syncMobileTriageVisibility() {
      const listPane = document.getElementById("issueList");
      const detailPane = document.getElementById("detailPane");
      if (mobileDetailOpen) {
        listPane.classList.add("m-hide");
        detailPane.classList.remove("m-hide");
      } else {
        listPane.classList.remove("m-hide");
        detailPane.classList.add("m-hide");
      }
    }

    function scrollSelectedRow() {
      requestAnimationFrame(() => {
        const node = document.querySelector(`.irow[data-id="${CSS && CSS.escape ? CSS.escape(selectedId || "") : selectedId}"]`);
        if (node) node.scrollIntoView({ block: "nearest", behavior: "auto" });
      });
    }

    function openIssue(id) {
      selectedId = id;
      mobileDetailOpen = true;
      setView("triage", { fromIssue: true });
    }

    // --- Overview ---
    function renderStoryStrip() {
      const strip = document.getElementById("storyStrip");
      strip.replaceChildren();
      const totalSeen = DATA.totalReports + DATA.totalDups + DATA.totalInvalid;
      const noisePct = totalSeen ? ((DATA.totalDups + DATA.totalInvalid) / totalSeen * 100).toFixed(2) : "0.00";
      const loops = DATA.issues.filter((i) => ratioOf(i) >= 10 && i.status !== "quiet").length;
      const merged = DATA.issues.filter((i) => i.sigs.length > 1).length;
      const quiet = (DATA.statusCounts || {}).quiet || 0;

      document.getElementById("heroEyebrow").textContent = DATA.runId
        ? `Snapshot · Run #${DATA.runId} · ${DATA.runs.length} ${DATA.runs.length === 1 ? "week" : "weeks"}`
        : "Snapshot · Empty database";
      document.getElementById("noiseSummaryPill").textContent = `${noisePct}% noise dropped`;

      const items = el("div", "story-items");
      if (!DATA.issues.length) {
        items.appendChild(el("span", "story-item", "No reports ingested yet. Run `python -m categoriser ingest` to populate this snapshot."));
        strip.appendChild(items);
        return;
      }
      const addStory = (dotCol, strongText, restText) => {
        const s = el("span", "story-item");
        s.appendChild(el("span", "lg-dot")).style.background = dotCol;
        s.appendChild(el("strong", "num", strongText));
        s.appendChild(document.createTextNode(restText));
        items.appendChild(s);
      };
      addStory(cssVar("--green"), DATA.totalReports.toLocaleString(), ` valid reports across ${DATA.runs.length} runs`);
      items.appendChild(el("span", "story-sep"));
      addStory(cssVar("--amber"), `${DATA.totalDups + DATA.totalInvalid}`, ` noise dropped (${noisePct}%)`);
      if (loops > 0) {
        items.appendChild(el("span", "story-sep"));
        addStory(cssVar("--amber"), `${loops}`, ` retry-loop${loops > 1 ? "s" : ""} dampened`);
      }
      if (merged > 0) {
        items.appendChild(el("span", "story-sep"));
        addStory(cssVar("--violet"), `${merged}`, ` refactor${merged > 1 ? "s" : ""} merged`);
      }
      if (quiet > 0) {
        items.appendChild(el("span", "story-sep"));
        addStory(cssVar("--muted"), `${quiet}`, ` issue${quiet > 1 ? "s" : ""} gone quiet`);
      }
      strip.appendChild(items);
    }

    function renderKpis() {
      document.getElementById("sideRunSub").textContent = DATA.runId ? `run #${DATA.runId} · local db` : "empty db";
      document.getElementById("navIssueCount").textContent = DATA.totalIssues;
      document.getElementById("navRunCount").textContent = DATA.runs.length;

      const sc = DATA.statusCounts || {};
      const active = (sc.new || 0) + (sc.ongoing || 0) + (sc.back || 0);
      const mergedIssues = DATA.issues.filter((i) => i.sigs.length > 1);
      const totalSeen = DATA.totalReports + DATA.totalDups + DATA.totalInvalid;
      const noisePct = totalSeen ? ((DATA.totalDups + DATA.totalInvalid) / totalSeen * 100).toFixed(2) : "0.00";
      const fatalRep = DATA.issues.reduce((a, i) => a + i.crashes, 0);
      const fatalPct = DATA.totalReports ? Math.round((fatalRep / DATA.totalReports) * 100) : 0;

      const strip = document.getElementById("kpiStrip");
      strip.replaceChildren();

      const defs = [
        {
          label: "Tracked Issues", val: DATA.totalIssues,
          sub: `${active} active · ${sc.quiet || 0} quiet`,
          col: "--accent", soft: "--accent-soft",
          icon: "M12 9v4m0 4h.01M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z",
        },
        {
          label: "Valid Reports", val: DATA.totalReports,
          sub: `${fatalPct}% fatal · ${DATA.runs.length} weekly runs`,
          col: "--green", soft: "--green-soft",
          icon: "M22 12h-4l-3 9L9 3l-3 9H2",
        },
        {
          label: "Noise Filtered", val: DATA.totalDups + DATA.totalInvalid,
          sub: `${noisePct}% (${DATA.totalDups} dup · ${DATA.totalInvalid} bad)`,
          col: "--amber", soft: "--amber-soft",
          icon: "M22 3H2l8 9.5V19l4 2v-8.5L22 3z",
        },
        {
          label: "Merged Refactors", val: mergedIssues.length,
          sub: mergedIssues.length
            ? `${mergedIssues.reduce((s, i) => s + i.sigs.length, 0)} signatures linked across code changes`
            : "No multi-signature merges yet",
          col: "--violet", soft: "--violet-soft",
          icon: "M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01",
        },
      ];

      defs.forEach((d, idx) => {
        const c = el("div", "card kpi");
        const top = el("div", "kpi-top");
        top.appendChild(el("span", "kpi-label", d.label));
        const ic = el("div", "kpi-icon");
        ic.style.color = `var(${d.col})`;
        ic.style.background = `var(${d.soft})`;
        const svg = svgEl("svg", { width: 15, height: 15, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", "stroke-width": 2.2, "stroke-linecap": "round", "stroke-linejoin": "round" });
        svg.appendChild(svgEl("path", { d: d.icon }));
        ic.appendChild(svg);
        top.appendChild(ic);
        c.appendChild(top);

        const num = el("div", "kpi-num num", "0");
        c.appendChild(num);
        animateValue(num, d.val);
        c.appendChild(el("div", "kpi-foot", d.sub));

        const sp = el("div", "kpi-spark");
        sp.id = `kpi-spark-${idx}`;
        c.appendChild(sp);
        strip.appendChild(c);
      });
      renderKpiSparks();
    }

    function renderKpiSparks() {
      const mergedIssues = DATA.issues.filter((i) => i.sigs.length > 1);
      const specs = [
        { id: "kpi-spark-0", vals: DATA.runs.map((r) => DATA.issues.filter((i) => ((i.weekly || []).find(([w]) => w === r.id) || [0, 0])[1] > 0).length), col: cssVar("--accent") },
        { id: "kpi-spark-1", vals: DATA.runs.map((r) => r.added), col: cssVar("--green") },
        { id: "kpi-spark-2", vals: DATA.runs.map((r) => r.dup + r.invalid), col: cssVar("--amber") },
      ];
      specs.forEach((s) => {
        const dom = document.getElementById(s.id);
        if (dom) renderSparkSvg(dom, s.vals, s.col, false);
      });
      const mDom = document.getElementById("kpi-spark-3");
      if (mDom) renderMiniBarsSvg(mDom, mergedIssues, cssVar("--violet"));
    }

    function renderScatterLegend() {
      const box = document.getElementById("scatterLegend");
      box.replaceChildren();
      [
        ["Fatal Crash", "--rose", false],
        ["Retry Loop (≥10×/u)", "--amber", false],
        ["Merged Refactor", "--violet", false],
        ["Caught Error", "--accent-2", true],
        ["Quiet / Fixed", "--muted", false],
      ].forEach(([lbl, colVar, dashed]) => {
        const item = el("span", "lg-item");
        const dot = el("span", dashed ? "lg-dot dashed" : "lg-dot");
        if (dashed) dot.style.borderColor = `var(${colVar})`;
        else dot.style.background = `var(${colVar})`;
        item.appendChild(dot);
        item.appendChild(document.createTextNode(lbl));
        box.appendChild(item);
      });
    }

    function makeScatterTooltipDom(it) {
      const wrap = el("div");
      wrap.style.maxWidth = "290px";
      wrap.style.whiteSpace = "normal";
      wrap.style.fontFamily = "Inter, sans-serif";
      wrap.style.fontSize = "12px";

      const cls = classifyIssue(it);
      const hdr = el("div");
      hdr.style.display = "flex";
      hdr.style.alignItems = "center";
      hdr.style.justifyContent = "space-between";
      hdr.style.gap = "8px";
      hdr.style.marginBottom = "4px";
      const idSp = el("span", "mono", it.id);
      idSp.style.fontWeight = "800";
      idSp.style.color = cssVar("--text");
      const tagSp = el("span", "", cls.label.toUpperCase());
      tagSp.style.fontSize = "9.5px";
      tagSp.style.fontWeight = "700";
      tagSp.style.color = cssVar(cls.colorVar);
      hdr.appendChild(idSp);
      hdr.appendChild(tagSp);
      wrap.appendChild(hdr);

      const ttl = el("div", "", it.title);
      ttl.style.color = cssVar("--text-2");
      ttl.style.fontSize = "11.5px";
      ttl.style.lineHeight = "1.35";
      ttl.style.marginBottom = "7px";
      wrap.appendChild(ttl);

      const m1 = el("div", "mono", `${it.reports.toLocaleString()} reports · ${it.users.toLocaleString()} users (${ratioOf(it).toFixed(1)}×/u)`);
      m1.style.fontSize = "10.8px";
      m1.style.color = cssVar("--text");
      wrap.appendChild(m1);

      const m2 = el("div", "", `Score ${it.score} · ${it.crashes > 0 ? "Fatal crash" : "Caught error"}${it.sigs.length > 1 ? ` · ${it.sigs.length} sigs merged` : ""}`);
      m2.style.fontSize = "10.8px";
      m2.style.color = cssVar("--muted");
      m2.style.marginTop = "2px";
      wrap.appendChild(m2);
      return wrap;
    }

    function renderScatter() {
      renderScatterLegend();
      const dom = document.getElementById("scatterChart");
      if (!DATA.issues.length) {
        disposeChart("scatterChart");
        dom.replaceChildren();
        dom.appendChild(el("div", "empty-state", "No issues to plot yet."));
        return;
      }
      const ch = initChart("scatterChart");
      if (!ch) {
        if (typeof echarts === "undefined") renderSvgScatterFallback(dom);
        return;
      }
      const textCol = cssVar("--chart-text");
      const splitCol = cssVar("--chart-split");
      const maxRep = Math.max(1, ...DATA.issues.map((i) => i.reports));
      const isCore = scatterMode === "core";

      const visibleIssues = isCore
        ? DATA.issues.filter((i) => ratioOf(i) <= 3.5)
        : DATA.issues;

      const labelPriority = new Set(["ISS-005", "ISS-004", "ISS-007", "ISS-009", "ISS-043", "ISS-018"]);
      const posOverrides = isCore ? {
        "ISS-005": { position: "top", offset: [0, -2] },
        "ISS-004": { position: "left", offset: [-2, 0] },
        "ISS-007": { position: "right", offset: [2, 0] },
        "ISS-043": { position: "top", offset: [0, -2] },
        "ISS-018": { position: "bottom", offset: [0, 2] },
      } : {
        "ISS-005": { position: "top", offset: [14, -4] },
        "ISS-004": { position: "bottom", offset: [22, 16] },
        "ISS-007": { position: "top", offset: [0, -34] },
        "ISS-009": { position: "right", offset: [4, 0] },
        "ISS-043": { position: "top", offset: [-8, -16] },
        "ISS-018": { position: "bottom", offset: [-22, 14] },
      };

      const maxRatio = Math.max(20, ...DATA.issues.map((i) => ratioOf(i)));
      const yMaxLog = Math.pow(10, Math.ceil(Math.log10(maxRatio * 1.45)));
      const maxUsers = Math.max(20, ...DATA.issues.map((i) => i.users));
      const xMaxLog = Math.pow(10, Math.ceil(Math.log10(maxUsers * 1.6)));

      const scatterData = visibleIssues.map((it) => {
        const cls = classifyIssue(it);
        const col = cssVar(cls.colorVar);
        const ratio = Number(ratioOf(it).toFixed(2));
        const showLbl = labelPriority.has(it.id);
        return {
          name: it.id,
          value: [Math.max(1, it.users), isCore ? Math.min(3.2, ratio) : Math.max(0.9, ratio), it.reports],
          issue: it,
          symbolSize: 10 + Math.sqrt(it.reports / maxRep) * 32,
          itemStyle: {
            color: withAlpha(col, it.status === "quiet" ? 0.34 : 0.78),
            borderColor: it.crashes > 0 ? col : cssVar("--text"),
            borderWidth: it.crashes > 0 ? 1.5 : 1.9,
            borderType: it.crashes > 0 ? "solid" : "dashed",
            shadowBlur: labelPriority.has(it.id) ? 10 : 0,
            shadowColor: withAlpha(col, 0.45),
          },
          label: {
            show: showLbl,
            position: (posOverrides[it.id] && posOverrides[it.id].position) || "top",
            offset: (posOverrides[it.id] && posOverrides[it.id].offset) || [0, 0],
            distance: 6,
            formatter: it.id,
            fontFamily: "JetBrains Mono, monospace",
            fontSize: 10,
            fontWeight: 700,
            color: cssVar("--text"),
            backgroundColor: withAlpha(cssVar("--card-solid"), 0.9),
            borderColor: withAlpha(col, 0.5),
            borderWidth: 1,
            borderRadius: 4,
            padding: [2, 5],
          },
          labelLine: { show: showLbl, lineStyle: { color: withAlpha(col, 0.55), width: 1 } },
        };
      });

      const markArea = isCore ? undefined : {
        silent: true,
        label: {
          show: true,
          position: "insideTopLeft",
          offset: [10, 10],
          formatter: "RETRY LOOP ZONE (≥10×/user)",
          color: cssVar("--amber"),
          fontFamily: "JetBrains Mono, monospace",
          fontSize: 9.5,
          fontWeight: 700,
        },
        itemStyle: {
          color: withAlpha(cssVar("--amber"), 0.065),
          borderColor: withAlpha(cssVar("--amber"), 0.32),
          borderType: "dashed",
          borderWidth: 1,
        },
        data: [[{ xAxis: 1, yAxis: 10 }, { xAxis: Math.min(20, xMaxLog), yAxis: yMaxLog }]],
      };

      ch.setOption({
        backgroundColor: "transparent",
        animationDuration: ANIM_MS,
        tooltip: {
          trigger: "item",
          confine: true,
          backgroundColor: cssVar("--card-solid"),
          borderColor: cssVar("--border-hi"),
          borderWidth: 1,
          padding: [10, 12],
          formatter: (p) => (p.data && p.data.issue) ? makeScatterTooltipDom(p.data.issue) : "",
        },
        grid: { left: 56, right: 24, top: 20, bottom: 44 },
        xAxis: {
          type: "log",
          min: 1,
          max: xMaxLog,
          name: "Unique Users (log)",
          nameLocation: "middle",
          nameGap: 28,
          nameTextStyle: { color: textCol, fontSize: 11, fontWeight: 600 },
          axisLabel: { color: textCol, fontSize: 10.5 },
          splitLine: { lineStyle: { color: splitCol, type: "dashed" } },
          axisLine: { lineStyle: { color: splitCol } },
        },
        yAxis: isCore ? {
          type: "value",
          min: 0.9,
          max: 2.0,
          name: "Reports / User",
          nameLocation: "middle",
          nameGap: 40,
          nameTextStyle: { color: textCol, fontSize: 11, fontWeight: 600 },
          axisLabel: { color: textCol, fontSize: 10.5, formatter: (v) => `${v.toFixed(1)}×` },
          splitLine: { lineStyle: { color: splitCol, type: "dashed" } },
        } : {
          type: "log",
          min: 0.42,
          max: yMaxLog,
          name: "Reports / User (log)",
          nameLocation: "middle",
          nameGap: 40,
          nameTextStyle: { color: textCol, fontSize: 11, fontWeight: 600 },
          axisLabel: {
            color: textCol, fontSize: 10.5,
            formatter: (v) => (v >= 1 ? `${v}×` : ""),
          },
          splitLine: { lineStyle: { color: splitCol, type: "dashed" } },
        },
        series: [{
          type: "scatter",
          data: scatterData,
          emphasis: { scale: 1.24 },
          labelLayout: { hideOverlap: false },
          markArea,
        }],
      });
      if (isCore) {
        const coreMax = Math.max(1.6, ...visibleIssues.map((i) => ratioOf(i))) + 0.15;
        ch.setOption({ yAxis: { min: 0.9, max: Number(coreMax.toFixed(2)) } });
      }
      ch.on("click", (p) => { if (p.data && p.data.issue) openIssue(p.data.issue.id); });
    }

    function renderWeeklyChart() {
      const dom = document.getElementById("weeklyChart");
      if (!DATA.runs.length) {
        disposeChart("weeklyChart");
        dom.replaceChildren();
        dom.appendChild(el("div", "empty-state", "No ingestion runs yet."));
        return;
      }
      const ch = initChart("weeklyChart");
      const labels = DATA.runs.map((r) => `Week ${r.id}`);
      const validVals = DATA.runs.map((r) => r.added);
      const noisePct = DATA.runs.map((r) => {
        const tot = r.added + r.dup + r.invalid;
        return tot ? Number((((r.dup + r.invalid) / tot) * 100).toFixed(2)) : 0;
      });
      if (!ch) {
        if (typeof echarts === "undefined") renderSvgBarsFallback(dom, labels, validVals, cssVar("--accent"));
        return;
      }
      const textCol = cssVar("--chart-text");
      const splitCol = cssVar("--chart-split");
      ch.setOption({
        animationDuration: ANIM_MS,
        tooltip: {
          trigger: "axis",
          confine: true,
          backgroundColor: cssVar("--card-solid"),
          borderColor: cssVar("--border-hi"),
          borderWidth: 1,
          formatter: (params) => {
            const idx = params && params.length ? params[0].dataIndex : 0;
            const r = DATA.runs[idx];
            const tot = r.added + r.dup + r.invalid;
            const pct = tot ? (((r.dup + r.invalid) / tot) * 100).toFixed(2) : "0.00";
            const box = el("div");
            box.style.fontFamily = "Inter, sans-serif";
            box.style.fontSize = "11.5px";
            const h = el("div", "mono", `Week ${r.id} · ${r.file}`);
            h.style.fontWeight = "700"; h.style.color = cssVar("--text"); h.style.marginBottom = "5px";
            box.appendChild(h);
            [
              ["Valid reports", r.added.toLocaleString(), cssVar("--accent-2")],
              ["Duplicates dropped", r.dup.toLocaleString(), cssVar("--violet")],
              ["Invalid rejected", r.invalid.toLocaleString(), cssVar("--rose")],
              ["Noise rate", `${pct}%`, cssVar("--amber")],
            ].forEach(([k, v, c]) => {
              const row = el("div");
              row.style.display = "flex"; row.style.justifyContent = "space-between"; row.style.gap = "16px"; row.style.marginTop = "2px";
              const left = el("span", "", k); left.style.color = cssVar("--text-2");
              const right = el("span", "mono", v); right.style.fontWeight = "700"; right.style.color = c;
              row.appendChild(left); row.appendChild(right);
              box.appendChild(row);
            });
            return box;
          },
        },
        legend: { top: 0, right: 0, textStyle: { color: textCol, fontSize: 11 }, itemWidth: 10, itemHeight: 10 },
        grid: { left: 50, right: 48, top: 34, bottom: 26 },
        xAxis: { type: "category", data: labels, axisLabel: { color: textCol, fontSize: 11 }, axisLine: { lineStyle: { color: splitCol } } },
        yAxis: [
          { type: "value", axisLabel: { color: textCol, fontSize: 10.5 }, splitLine: { lineStyle: { color: splitCol, type: "dashed" } } },
          {
            type: "value",
            min: 0,
            max: (v) => Math.max(2, Math.ceil((v.max * 1.45) * 2) / 2),
            axisLabel: { color: cssVar("--amber"), fontSize: 10.5, formatter: "{value}%" },
            splitLine: { show: false },
          },
        ],
        series: [
          {
            name: "Valid Reports", type: "bar", barMaxWidth: 44,
            data: validVals,
            itemStyle: {
              borderRadius: [7, 7, 0, 0],
              color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                { offset: 0, color: cssVar("--accent") },
                { offset: 1, color: withAlpha(cssVar("--accent-2"), 0.72) },
              ]),
            },
          },
          {
            name: "Noise Rate %", type: "line", yAxisIndex: 1,
            smooth: 0.35, smoothMonotone: "x", symbol: "circle", symbolSize: 8,
            data: noisePct,
            lineStyle: { width: 2.5, color: cssVar("--amber") },
            itemStyle: { color: cssVar("--amber"), borderColor: cssVar("--card-solid"), borderWidth: 2 },
          },
        ],
      });
    }

    function renderStatusDonut() {
      const dom = document.getElementById("statusDonut");
      const leg = document.getElementById("donutLegend");
      const sub = document.getElementById("donutSub");
      leg.replaceChildren();

      const total = DATA.issues.length;
      if (!total) {
        disposeChart("statusDonut");
        dom.replaceChildren();
        dom.appendChild(el("div", "empty-state", "No issues."));
        return;
      }

      const sc = DATA.statusCounts || {};
      const activeTotal = (sc.new || 0) + (sc.ongoing || 0) + (sc.back || 0);
      const activePct = Math.round((activeTotal / total) * 100);

      let items;
      if (donutMode === "severity") {
        sub.textContent = "Active fatal vs. caught issues vs. quiet fixes";
        items = [
          { name: "Active Fatal", value: DATA.issues.filter((i) => i.status !== "quiet" && i.crashes > 0).length, color: cssVar("--rose") },
          { name: "Active Caught", value: DATA.issues.filter((i) => i.status !== "quiet" && i.crashes === 0).length, color: cssVar("--amber") },
          { name: "Quiet / Fixed", value: sc.quiet || 0, color: cssVar("--muted") },
        ].filter((x) => x.value > 0);
      } else {
        sub.textContent = "Lifecycle status after latest ingested file";
        items = [
          { name: "Ongoing", value: sc.ongoing || 0, color: cssVar("--accent-2") },
          { name: "New", value: sc.new || 0, color: cssVar("--green") },
          { name: "Back", value: sc.back || 0, color: cssVar("--amber") },
          { name: "Quiet", value: sc.quiet || 0, color: cssVar("--muted") },
        ].filter((x) => x.value > 0);
      }

      items.forEach((it) => {
        const row = el("div", "dl-row");
        const left = el("div", "dl-left");
        const dot = el("span", "lg-dot"); dot.style.background = it.color;
        left.appendChild(dot); left.appendChild(el("span", "", it.name));
        const right = el("div", "dl-right");
        const cnt = el("strong", "", String(it.value)); cnt.style.color = "var(--text)";
        const pct = el("span", "", `${Math.round((it.value / total) * 100)}%`); pct.style.color = "var(--muted)";
        right.appendChild(cnt); right.appendChild(pct);
        row.appendChild(left); row.appendChild(right);
        leg.appendChild(row);
      });

      const ch = initChart("statusDonut");
      if (!ch) {
        if (typeof echarts === "undefined") renderSvgDonutFallback(dom, items, `${activePct}%`, "active");
        return;
      }

      ch.setOption({
        animationDuration: ANIM_MS,
        tooltip: {
          trigger: "item",
          confine: true,
          backgroundColor: cssVar("--card-solid"),
          borderColor: cssVar("--border-hi"),
          borderWidth: 1,
          textStyle: { color: cssVar("--text"), fontFamily: "Inter, sans-serif", fontSize: 12 },
          formatter: (p) => `${p.name}: ${p.value} issues (${Math.round(p.percent)}%)`,
        },
        graphic: [
          {
            type: "text", left: "center", top: "40%",
            style: { text: `${activePct}%`, fill: cssVar("--text"), font: "800 26px Inter, sans-serif", textAlign: "center" },
          },
          {
            type: "text", left: "center", top: "56%",
            style: { text: `${activeTotal}/${total} active`, fill: cssVar("--muted"), font: "600 10.5px JetBrains Mono, monospace", textAlign: "center" },
          },
        ],
        series: [{
          type: "pie",
          radius: ["60%", "84%"],
          center: ["50%", "50%"],
          avoidLabelOverlap: true,
          padAngle: 3,
          itemStyle: { borderRadius: 7, borderColor: cssVar("--card-solid"), borderWidth: 2 },
          label: { show: false },
          emphasis: { scale: true, scaleSize: 4 },
          data: items.map((x) => ({ name: x.name, value: x.value, itemStyle: { color: x.color } })),
        }],
      });
    }

    function renderSpots() {
      const box = document.getElementById("spotList");
      box.replaceChildren();
      if (!DATA.issues.length) {
        box.appendChild(el("div", "empty-state", "No anomalies detected yet."));
        return;
      }
      const top = DATA.issues[0];
      const loop = [...DATA.issues].sort((a, b) => ratioOf(b) - ratioOf(a))[0];
      const merged = DATA.issues.find((i) => i.sigs.length > 1 && i.crashes === 0) || DATA.issues.find((i) => i.sigs.length > 1);
      const reg = [...DATA.issues].filter((i) => i.releases.length === 1 && i.status !== "quiet").sort((a, b) => b.score - a.score)[0];

      const spots = [
        { kicker: "Top Priority", it: top, main: `${top.users.toLocaleString()} users impacted`, meta: `Score ${top.score} · ${top.reports.toLocaleString()} reports${top.sigs.length > 1 ? ` · ${top.sigs.length} sigs` : ""}`, col: "--rose" },
        loop && ratioOf(loop) >= 5 ? { kicker: "Retry Loop Dampened", it: loop, main: `${Math.round(ratioOf(loop)).toLocaleString()}× reports / user`, meta: `${loop.reports.toLocaleString()} reports from ${loop.users} users → score ${loop.score}`, col: "--amber" } : null,
        merged ? { kicker: "Refactor Merged", it: merged, main: `${merged.sigs.length} signatures linked`, meta: `${merged.crashes > 0 ? "Fatal" : "Caught"} · ${merged.users.toLocaleString()} users across ${merged.releases.length} releases`, col: "--violet" } : null,
        reg && reg.releases.length ? { kicker: "Newest Regression", it: reg, main: `Release ${reg.releases[0][0]} only`, meta: `${reg.users.toLocaleString()} users · ${wowDelta(reg) ? `${wowDelta(reg).label} WoW` : `score ${reg.score}`}`, col: "--green" } : null,
      ].filter(Boolean);

      spots.forEach((sp) => {
        const b = el("button", "spot");
        b.type = "button";
        b.style.setProperty("--s-col", `var(${sp.col})`);
        b.onclick = () => openIssue(sp.it.id);
        const topRow = el("div", "spot-top");
        const k = el("span", "spot-kicker", sp.kicker); k.style.color = `var(${sp.col})`;
        topRow.appendChild(k);
        const idTag = el("span", "mono", `${sp.it.id} →`);
        idTag.style.fontSize = "11px"; idTag.style.fontWeight = "700"; idTag.style.color = "var(--text-2)";
        topRow.appendChild(idTag);
        b.appendChild(topRow);
        b.appendChild(el("div", "spot-main num", sp.main));
        b.appendChild(el("div", "spot-meta num", sp.meta));
        b.appendChild(el("div", "spot-desc", sp.it.title));
        box.appendChild(b);
      });
    }

    function renderLeaderboard() {
      const tbl = document.getElementById("leaderTable");
      tbl.replaceChildren();
      if (!DATA.issues.length) {
        const tr = el("tr");
        const td = el("td", "empty-state", "No ranked issues yet.");
        tr.appendChild(td); tbl.appendChild(tr);
        return;
      }
      const thead = el("thead");
      const htr = el("tr");
      ["Rank", "Issue", "Type", "Users", "Reports", "Trend", "Score"].forEach((t) => htr.appendChild(el("th", "", t)));
      thead.appendChild(htr); tbl.appendChild(thead);

      const tb = el("tbody");
      const top5 = DATA.issues.slice(0, 5);
      const maxScore = Math.max(1, ...top5.map((i) => i.score));
      top5.forEach((it, idx) => {
        const tr = el("tr");
        tr.onclick = () => openIssue(it.id);
        const rTd = el("td", "mono num", `#${idx + 1}`); rTd.style.color = "var(--muted)"; rTd.style.fontWeight = "700";
        tr.appendChild(rTd);

        const nm = el("td");
        nm.style.maxWidth = "440px";
        const nmTop = el("div");
        nmTop.style.display = "flex"; nmTop.style.alignItems = "center"; nmTop.style.gap = "7px";
        const idS = el("span", "mono", it.id); idS.style.fontWeight = "700";
        nmTop.appendChild(idS);
        nmTop.appendChild(makePill(it.status));
        if (it.sigs.length > 1) nmTop.appendChild(el("span", "pill merged", `${it.sigs.length} sigs`));
        nm.appendChild(nmTop);
        const ttl = el("div", "", it.title);
        ttl.style.color = "var(--text-2)"; ttl.style.fontSize = "11.5px"; ttl.style.whiteSpace = "nowrap";
        ttl.style.overflow = "hidden"; ttl.style.textOverflow = "ellipsis"; ttl.style.marginTop = "2px";
        nm.appendChild(ttl);
        tr.appendChild(nm);

        const tTd = el("td");
        tTd.appendChild(el("span", it.crashes > 0 ? "pill fatal" : "pill caught", it.crashes > 0 ? "fatal" : "caught"));
        tr.appendChild(tTd);

        tr.appendChild(el("td", "mono num", it.users.toLocaleString())).style.fontWeight = "700";
        tr.appendChild(el("td", "mono num", it.reports.toLocaleString())).style.color = "var(--text-2)";

        const spTd = el("td");
        spTd.appendChild(miniSparkSvg(it.weekly, statusColor(it.status)));
        tr.appendChild(spTd);

        const scTd = el("td");
        const scWrap = el("div");
        scWrap.style.display = "flex"; scWrap.style.alignItems = "center"; scWrap.style.gap = "8px";
        const bar = el("div", "score-bar");
        const fill = el("div", "score-bar-fill");
        fill.style.width = `${Math.max(4, (it.score / maxScore) * 100)}%`;
        fill.style.background = it.crashes > 0 ? "var(--rose)" : "var(--accent)";
        bar.appendChild(fill);
        const sv = el("span", "mono num", String(it.score)); sv.style.fontWeight = "700"; sv.style.minWidth = "46px";
        scWrap.appendChild(bar); scWrap.appendChild(sv);
        scTd.appendChild(scWrap);
        tr.appendChild(scTd);
        tb.appendChild(tr);
      });
      tbl.appendChild(tb);
    }

    function renderOverviewCharts() {
      renderScatter();
      renderWeeklyChart();
      renderStatusDonut();
    }

    // --- Triage ---
    function filteredIssues() {
      const q = searchTerm.trim().toLowerCase();
      const arr = DATA.issues.filter((it) => {
        if (activeChip === "fatal" && it.crashes === 0) return false;
        else if (activeChip === "caught" && it.crashes > 0) return false;
        else if (activeChip === "merged" && it.sigs.length < 2) return false;
        else if (activeChip === "loop" && ratioOf(it) < 10) return false;
        else if (["new", "ongoing", "back", "quiet"].includes(activeChip) && it.status !== activeChip) return false;
        if (!q) return true;
        return (
          it.id.toLowerCase().includes(q) ||
          it.title.toLowerCase().includes(q) ||
          (it.releases || []).some(([r]) => r.toLowerCase().includes(q)) ||
          (it.sigs || []).some((s) => s.toLowerCase().includes(q))
        );
      });
      if (sortBy === "users") arr.sort((a, b) => b.users - a.users);
      else if (sortBy === "reports") arr.sort((a, b) => b.reports - a.reports);
      else if (sortBy === "ratio") arr.sort((a, b) => ratioOf(b) - ratioOf(a));
      else if (sortBy === "recent") arr.sort((a, b) => String(b.lastSeen || "").localeCompare(String(a.lastSeen || "")));
      else arr.sort((a, b) => (b.status !== "quiet") - (a.status !== "quiet") || b.score - a.score);
      return arr;
    }

    function renderChips() {
      const bar = document.getElementById("chipBar");
      bar.replaceChildren();
      const defs = [
        ["all", "All", DATA.issues.length],
        ["ongoing", "Ongoing", DATA.issues.filter((i) => i.status === "ongoing").length],
        ["new", "New", DATA.issues.filter((i) => i.status === "new").length],
        ["back", "Back", DATA.issues.filter((i) => i.status === "back").length],
        ["quiet", "Quiet", DATA.issues.filter((i) => i.status === "quiet").length],
        ["fatal", "Fatal", DATA.issues.filter((i) => i.crashes > 0).length],
        ["caught", "Caught", DATA.issues.filter((i) => i.crashes === 0).length],
        ["merged", "Merged", DATA.issues.filter((i) => i.sigs.length > 1).length],
        ["loop", "Retry Loops", DATA.issues.filter((i) => ratioOf(i) >= 10).length],
      ];
      defs.forEach(([key, label, count]) => {
        if (count === 0 && !["all", "ongoing", "quiet"].includes(key)) return;
        const b = el("button", "chip" + (activeChip === key ? " active" : ""), `${label} · ${count}`);
        b.type = "button";
        b.onclick = () => { activeChip = key; renderChips(); renderList(); };
        bar.appendChild(b);
      });
      const shown = filteredIssues().length;
      bar.appendChild(el("span", "result-meta", `Showing ${shown} of ${DATA.issues.length}`));
    }

    function miniSparkSvg(weekly, col) {
      const svg = svgEl("svg", { viewBox: "0 0 72 20", width: 72, height: 20 });
      if (!weekly || weekly.length < 2) return svg;
      const vals = weekly.map(([, c]) => c);
      const max = Math.max(1, ...vals);
      const pts = vals.map((v, i) => [3 + (i / (vals.length - 1)) * 66, 17 - (v / max) * 14]);
      svg.appendChild(svgEl("path", {
        d: pts.map(([x, y], i) => `${i ? "L" : "M"}${x.toFixed(1)},${y.toFixed(1)}`).join(" "),
        fill: "none", stroke: col, "stroke-width": 1.8, "stroke-linecap": "round", "stroke-linejoin": "round",
      }));
      const last = pts[pts.length - 1];
      svg.appendChild(svgEl("circle", { cx: last[0], cy: last[1], r: 2.2, fill: col }));
      return svg;
    }

    function renderList() {
      const pane = document.getElementById("issueList");
      pane.replaceChildren();
      const items = filteredIssues();
      if (!items.length) {
        const empty = el("div", "empty-state", "No issues match your current search or filter.");
        pane.appendChild(empty);
        return;
      }
      items.forEach((it, idx) => {
        const row = el("button", "irow" + (it.id === selectedId ? " selected" : ""));
        row.type = "button";
        row.dataset.id = it.id;
        row.onclick = () => {
          selectedId = it.id;
          mobileDetailOpen = true;
          syncMobileTriageVisibility();
          renderList();
          renderDetail(true);
        };

        const top = el("div", "spot-top");
        const left = el("div"); left.style.display = "flex"; left.style.alignItems = "center"; left.style.gap = "5px"; left.style.flexWrap = "wrap";
        const rk = el("span", "mono", `#${idx + 1}`); rk.style.color = "var(--muted)"; rk.style.fontSize = "10.5px";
        left.appendChild(rk);
        const idS = el("span", "mono", it.id); idS.style.fontWeight = "700"; idS.style.fontSize = "11.5px";
        left.appendChild(idS);
        left.appendChild(makePill(it.status));
        if (it.sigs.length > 1) left.appendChild(el("span", "pill merged", `${it.sigs.length} sigs`));
        if (ratioOf(it) >= 10) left.appendChild(el("span", "pill loop", `${Math.round(ratioOf(it))}×`));
        top.appendChild(left);
        const sc = el("span", "mono num", `${it.score}`); sc.style.color = "var(--text-2)"; sc.style.fontWeight = "700"; sc.style.fontSize = "11.5px";
        top.appendChild(sc);
        row.appendChild(top);

        row.appendChild(el("div", "irow-title", it.title));
        const foot = el("div", "irow-foot num");
        const fLeft = el("div");
        fLeft.style.display = "flex"; fLeft.style.alignItems = "center"; fLeft.style.gap = "6px"; fLeft.style.flexWrap = "wrap";
        fLeft.appendChild(el("span", "", `${it.reports.toLocaleString()} rep · ${it.users.toLocaleString()} usr`));
        const d = wowDelta(it);
        if (d && d.dir !== "flat" && it.status !== "quiet" && Math.abs(d.pct || 0) >= 15) {
          const dp = el("span", `pill ${d.dir === "up" ? "delta-up" : "delta-dn"}`, d.label);
          dp.style.fontSize = "9px"; dp.style.padding = "1.5px 5.5px";
          fLeft.appendChild(dp);
        }
        foot.appendChild(fLeft);
        foot.appendChild(miniSparkSvg(it.weekly, statusColor(it.status)));
        row.appendChild(foot);
        pane.appendChild(row);
      });
    }

    function buildInsightBanners(it) {
      const banners = [];
      const ratio = ratioOf(it);
      if (ratio >= 10) {
        banners.push({
          cls: "amber", icon: "⚡", title: "Retry-Loop Dampening Active:",
          text: `${it.reports.toLocaleString()} reports came from just ${it.users.toLocaleString()} ${it.users === 1 ? "user" : "users"} (${Math.round(ratio).toLocaleString()}× per user). Scoring weights unique affected users so this loop doesn't bury widespread crashes (score ${it.score}).`,
        });
      }
      if (it.sigs.length > 1) {
        banners.push({
          cls: "violet", icon: "⇄", title: "Cross-Release Refactor Merge:",
          text: `${it.sigs.length} distinct stack signatures were fuzzy-matched and linked into ${it.id} so totals aren't fragmented across renames or moves.`,
        });
      }
      const d = wowDelta(it);
      if (it.releases && it.releases.length === 1 && it.status !== "quiet") {
        banners.push({
          cls: "rose", icon: "▲", title: `Isolated ${it.releases[0][0]} Regression:`,
          text: `Only seen in release ${it.releases[0][0]} (${it.users.toLocaleString()} users affected${d && d.dir === "up" ? `, ${d.label} week-over-week` : ""}). Strong candidate for a release-blocking fix.`,
        });
      } else if (it.status === "quiet") {
        banners.push({
          cls: "green", icon: "✓", title: "Quiet in Latest Run:",
          text: `Zero occurrences in Run #${DATA.runId} after affecting ${it.users.toLocaleString()} users in earlier builds.`,
        });
      }
      return banners;
    }

    function barSection(title, entries, colVar) {
      const wrap = el("div");
      const h = el("div", "card-title", title); h.style.marginBottom = "10px";
      wrap.appendChild(h);
      if (!entries || !entries.length) {
        wrap.appendChild(el("div", "card-sub", "No breakdown data."));
        return wrap;
      }
      const total = Math.max(1, entries.reduce((s, [, v]) => s + v, 0));
      const maxVal = Math.max(1, ...entries.map(([, v]) => v));
      entries.forEach(([label, val]) => {
        const row = el("div", "bar-item");
        const hdr = el("div", "bar-hdr");
        const l = el("span", "", label);
        l.style.color = "var(--text-2)"; l.style.overflow = "hidden"; l.style.textOverflow = "ellipsis"; l.style.whiteSpace = "nowrap";
        l.title = label;
        const pct = Math.round((val / total) * 100);
        const r = el("span", "mono num", `${val.toLocaleString()} (${pct}%)`);
        r.style.color = "var(--text)"; r.style.flexShrink = "0";
        hdr.appendChild(l); hdr.appendChild(r);
        const track = el("div", "bar-track");
        const fill = el("div", "bar-fill");
        fill.style.width = `${Math.max(3, (val / maxVal) * 100)}%`;
        fill.style.background = `var(${colVar})`;
        track.appendChild(fill);
        row.appendChild(hdr); row.appendChild(track);
        wrap.appendChild(row);
      });
      return wrap;
    }

    function renderTraceLineContent(text, isExc, isApp) {
      const clean = String(text || "").replace(/^\t/, "  ");
      const span = el("span");
      if (isExc || !isApp) {
        span.textContent = clean;
        return span;
      }
      const m = clean.match(/^(\s*at\s+)([^\s(]+)(\([^)]*\))(.*)$/);
      if (!m) {
        span.textContent = clean;
        return span;
      }
      span.appendChild(document.createTextNode(m[1]));
      const pkg = el("span", "tl-pkg", m[2]);
      const file = el("span", "tl-file", m[3]);
      span.appendChild(pkg);
      span.appendChild(file);
      if (m[4]) span.appendChild(document.createTextNode(m[4]));
      return span;
    }

    function renderDetail(resetScroll) {
      const token = ++detailRenderToken;
      const pane = document.getElementById("detailPane");
      disposeChart("detailTrend");
      pane.replaceChildren();

      const it = DATA.issues.find((x) => x.id === selectedId);
      if (!it) {
        pane.appendChild(el("div", "empty-state", "Select an issue from the queue to inspect its stack trace and impact."));
        return;
      }
      if (resetScroll) pane.scrollTop = 0;

      const back = el("button", "btn-ghost back-btn", "← Back to issue list");
      back.type = "button";
      back.onclick = () => {
        mobileDetailOpen = false;
        syncMobileTriageVisibility();
      };
      pane.appendChild(back);

      // Header section
      const s1 = el("div", "sec");
      const top = el("div", "spot-top");
      const left = el("div"); left.style.display = "flex"; left.style.alignItems = "center"; left.style.gap = "7px"; left.style.flexWrap = "wrap";
      const idEl = el("span", "mono", it.id); idEl.style.fontSize = "19px"; idEl.style.fontWeight = "800";
      left.appendChild(idEl);
      left.appendChild(makePill(it.status));
      left.appendChild(el("span", it.crashes > 0 ? "pill fatal" : "pill caught", it.crashes > 0 ? "fatal" : "caught"));
      if (it.sigs.length > 1) left.appendChild(el("span", "pill merged", `${it.sigs.length} merged sigs`));
      if (ratioOf(it) >= 10) left.appendChild(el("span", "pill loop", `${Math.round(ratioOf(it))}×/user loop`));
      top.appendChild(left);

      const copy = el("button", "btn-ghost", "Copy Markdown");
      copy.type = "button";
      copy.onclick = () => {
        const md = [
          `### [${it.id}] ${it.title}`,
          `- Status: \`${it.status}\` | Score: \`${it.score}\``,
          `- Reports: ${it.reports} (crashes: ${it.crashes}, caught: ${it.caught}) | Users: ${it.users} (${ratioOf(it).toFixed(1)}×/u)`,
          `- Releases: ${(it.releases || []).map(([r, c]) => `${r} (${c})`).join(", ")}`,
        ].join("\n");
        copyText(md, `Copied ${it.id} markdown`);
      };
      top.appendChild(copy);
      s1.appendChild(top);

      const title = el("h2", "", it.title);
      title.style.margin = "10px 0 0"; title.style.fontSize = "15.5px"; title.style.fontWeight = "700"; title.style.lineHeight = "1.38"; title.style.wordBreak = "break-word";
      s1.appendChild(title);

      buildInsightBanners(it).forEach((bn) => {
        const box = el("div", `insight-banner ${bn.cls}`);
        box.appendChild(el("span", "insight-icon", bn.icon));
        const body = el("div", "insight-body");
        body.appendChild(el("strong", "", bn.title + " "));
        body.appendChild(document.createTextNode(bn.text));
        box.appendChild(body);
        s1.appendChild(box);
      });

      const d = wowDelta(it);
      const sr = el("div", "stat-row");
      [
        ["Priority score", String(it.score), it.status === "quiet" ? "inactive / quiet" : (it.crashes > 0 ? "fatal weighting" : "caught weighting")],
        ["Total reports", it.reports.toLocaleString(), `${it.curReports.toLocaleString()} in latest run`],
        ["Unique users", it.users.toLocaleString(), `${ratioOf(it).toFixed(1)}× reports / user`],
        ["Active window", `${fmtShortDate(it.firstSeen)} → ${fmtShortDate(it.lastSeen)}`, d ? `WoW trend: ${d.label}` : `${it.releases.length} releases`],
      ].forEach(([k, v, sub]) => {
        const b = el("div", "stat");
        b.appendChild(el("div", "stat-k", k));
        const valEl = el("div", "stat-v num", v);
        if (k === "Active window") valEl.style.fontSize = "15px";
        b.appendChild(valEl);
        b.appendChild(el("div", "stat-sub num", sub));
        sr.appendChild(b);
      });
      s1.appendChild(sr);
      pane.appendChild(s1);

      // Weekly Trend
      if (it.weekly && it.weekly.length) {
        const sw = el("div", "sec");
        const wh = el("div", "card-head"); wh.style.marginBottom = "8px";
        wh.appendChild(el("div", "card-title", "Weekly Trend"));
        const totalW = it.weekly.reduce((s, [, c]) => s + c, 0);
        wh.appendChild(el("span", "card-sub mono", `${totalW.toLocaleString()} across ${it.weekly.length} wks`));
        sw.appendChild(wh);

        const box = el("div");
        box.id = "detailTrend";
        box.style.width = "100%";
        box.style.height = "178px";
        sw.appendChild(box);
        pane.appendChild(sw);

        requestAnimationFrame(() => {
          if (token !== detailRenderToken || currentView !== "triage") return;
          const tLabels = it.weekly.map(([w]) => `Wk ${w}`);
          const tVals = it.weekly.map(([, c]) => c);
          const col = statusColor(it.status);
          const ch = initChart("detailTrend");
          if (!ch) {
            if (typeof echarts === "undefined") renderSvgLineFallback(box, tLabels, tVals, col);
            return;
          }
          ch.setOption({
            animationDuration: ANIM_MS,
            tooltip: {
              trigger: "axis",
              confine: true,
              backgroundColor: cssVar("--card-solid"),
              borderColor: cssVar("--border-hi"),
              borderWidth: 1,
              textStyle: { color: cssVar("--text"), fontFamily: "JetBrains Mono, monospace", fontSize: 11.5 },
              formatter: (ps) => {
                const p = ps && ps[0];
                return p ? `${p.name}: ${Number(p.value).toLocaleString()} reports` : "";
              },
            },
            grid: { left: 46, right: 20, top: 26, bottom: 26 },
            xAxis: {
              type: "category", data: tLabels,
              axisLabel: { color: cssVar("--chart-text"), fontSize: 11 },
              axisLine: { lineStyle: { color: cssVar("--chart-split") } },
            },
            yAxis: {
              type: "value", min: 0,
              axisLabel: { color: cssVar("--chart-text"), fontSize: 10.5 },
              splitLine: { lineStyle: { color: cssVar("--chart-split"), type: "dashed" } },
            },
            series: [{
              type: "line",
              smooth: 0.32,
              smoothMonotone: "x",
              symbol: "circle",
              symbolSize: 8,
              data: tVals,
              label: {
                show: true, position: "top", distance: 6,
                color: cssVar("--text"), fontFamily: "JetBrains Mono, monospace", fontSize: 10, fontWeight: 700,
                formatter: (p) => Number(p.value).toLocaleString(),
              },
              lineStyle: { width: 2.6, color: col },
              itemStyle: { color: col, borderColor: cssVar("--card-solid"), borderWidth: 2 },
              areaStyle: {
                color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                  { offset: 0, color: withAlpha(col, 0.34) },
                  { offset: 1, color: withAlpha(col, 0.01) },
                ]),
              },
            }],
          });
        });
      }

      // Releases & Devices
      const s2 = el("div", "sec two-col");
      s2.appendChild(barSection("By release", it.releases, "--accent"));
      s2.appendChild(barSection("Top devices", it.devices, "--green"));
      pane.appendChild(s2);

      // Merged signatures
      if (it.sigs.length > 1) {
        const ss = el("div", "sec");
        const sh = el("div", "card-title", `Linked signatures (${it.sigs.length} merged into ${it.id})`);
        sh.style.marginBottom = "10px";
        ss.appendChild(sh);
        it.sigs.forEach((sig, i) => {
          const box = el("div", "sig-box mono");
          box.appendChild(el("span", "pill merged", i === 0 ? "primary" : `alias ${i}`));
          box.appendChild(el("span", "", sig));
          ss.appendChild(box);
        });
        pane.appendChild(ss);
      }

      // Stack trace
      const st = el("div", "sec");
      const win = el("div", "trace-win");
      const chr = el("div", "trace-chrome");
      const dts = el("div", "dots");
      ["#fb7185", "#f5b44c", "#34d399"].forEach((c) => {
        const sp = el("span"); sp.style.background = c; dts.appendChild(sp);
      });
      chr.appendChild(dts);
      const appCount = (it.trace || []).filter((l, i) => i > 0 && l.app).length;
      chr.appendChild(el("span", "mono", `${it.id}.stacktrace · ${appCount} app frames`));

      const acts = el("div", "trace-actions");
      const wrapBtn = el("button", "btn-ghost", wrapTrace ? "No wrap" : "Wrap lines");
      wrapBtn.type = "button";
      wrapBtn.style.padding = "3px 9px"; wrapBtn.style.fontSize = "10.5px";
      wrapBtn.onclick = () => { wrapTrace = !wrapTrace; renderDetail(false); };
      const cpTrace = el("button", "btn-ghost", "Copy trace");
      cpTrace.type = "button";
      cpTrace.style.padding = "3px 9px"; cpTrace.style.fontSize = "10.5px";
      cpTrace.onclick = () => copyText((it.trace || []).map((l) => l.text).join("\n"), `Copied ${it.id} trace`);
      const fwBtn = el("button", "btn-ghost", collapseFw ? "Show all frames" : "App frames only");
      fwBtn.type = "button";
      fwBtn.style.padding = "3px 9px"; fwBtn.style.fontSize = "10.5px";
      fwBtn.onclick = () => { collapseFw = !collapseFw; renderDetail(false); };
      acts.appendChild(wrapBtn);
      acts.appendChild(cpTrace);
      acts.appendChild(fwBtn);
      chr.appendChild(acts);
      win.appendChild(chr);

      const tbody = el("div", "trace-body mono" + (wrapTrace ? " wrap" : ""));
      if (!it.trace || !it.trace.length) {
        tbody.appendChild(el("div", "tl", "No stack trace captured."));
      } else {
        it.trace.forEach((ln, idx) => {
          const isExc = idx === 0;
          const isApp = !isExc && !!ln.app;
          const row = el("div", "tl" + (isExc ? " exc" : isApp ? " app" : (" fw" + (collapseFw ? " hide" : ""))));
          row.appendChild(el("span", "ln", String(idx + 1)));
          row.appendChild(renderTraceLineContent(ln.text, isExc, isApp));
          tbody.appendChild(row);
        });
      }
      win.appendChild(tbody);
      st.appendChild(win);
      pane.appendChild(st);

      // Samples table
      const smp = el("div", "sec");
      const smpTitle = el("div", "card-title", `Recent sample reports (${it.samples.length} of ${it.reports.toLocaleString()})`);
      smpTitle.style.marginBottom = "9px";
      smp.appendChild(smpTitle);
      const wrap = el("div", "sample-scroll");
      const tbl = el("table", "mono");
      const th = el("thead");
      const htr = el("tr");
      ["Report", "Time", "Release", "User", "Device", "Type"].forEach((t) => htr.appendChild(el("th", "", t)));
      th.appendChild(htr); tbl.appendChild(th);
      const tb = el("tbody");
      (it.samples || []).forEach((r) => {
        const tr = el("tr");
        const rId = el("td", "", r.id); rId.style.fontWeight = "600";
        tr.appendChild(rId);
        const rTs = el("td", "", fmtShortDate(r.ts)); rTs.style.color = "var(--muted)"; rTs.style.whiteSpace = "nowrap";
        tr.appendChild(rTs);
        tr.appendChild(el("td", "", r.rel));
        const rU = el("td", "", r.user); rU.style.color = "var(--muted)";
        tr.appendChild(rU);
        tr.appendChild(el("td", "", r.dev));
        const td = el("td");
        td.appendChild(el("span", r.crash ? "pill fatal" : "pill caught", r.crash ? "crash" : "caught"));
        tr.appendChild(td);
        tb.appendChild(tr);
      });
      tbl.appendChild(tb); wrap.appendChild(tbl); smp.appendChild(wrap);
      pane.appendChild(smp);
    }

    // --- Lifecycle Matrix ---
    function renderMatrix() {
      const wrap = document.getElementById("matrixWrap");
      wrap.replaceChildren();
      if (!DATA.runs.length || !DATA.issues.length) {
        wrap.appendChild(el("div", "empty-state", "No lifecycle data available."));
        return;
      }
      const q = matrixSearch.trim().toLowerCase();
      const rows = DATA.issues.filter((it) => {
        if (matrixFilter === "active" && it.status === "quiet") return false;
        if (matrixFilter === "quiet" && it.status !== "quiet") return false;
        if (matrixFilter === "merged" && it.sigs.length < 2) return false;
        if (matrixFilter === "rising") {
          const d = wowDelta(it);
          if (!d || d.dir !== "up" || it.status === "quiet") return false;
        }
        if (!q) return true;
        return it.id.toLowerCase().includes(q) || it.title.toLowerCase().includes(q);
      });
      if (!rows.length) {
        wrap.appendChild(el("div", "empty-state", "No issues match your matrix filter."));
        return;
      }

      const maxCell = Math.max(1, ...DATA.issues.flatMap((i) => (i.weekly || []).map(([, c]) => c)));
      const tbl = el("table", "matrix");
      const thead = el("thead");
      const htr = el("tr");
      htr.appendChild(el("th", "col-issue", `Issue (${rows.length})`));
      DATA.runs.forEach((r) => htr.appendChild(el("th", "wk", `Week ${r.id}`)));
      htr.appendChild(el("th", "wk", "WoW Δ"));
      htr.appendChild(el("th", "wk", "Status"));
      thead.appendChild(htr);
      tbl.appendChild(thead);

      const tb = el("tbody");
      rows.forEach((it) => {
        const tr = el("tr", "mrow");
        tr.onclick = () => openIssue(it.id);
        const nm = el("td", "m-name");
        nm.title = `${it.id} — ${it.title}`;
        const idS = el("span", "mono", `${it.id} `); idS.style.fontWeight = "700"; idS.style.color = "var(--text)";
        nm.appendChild(idS);
        nm.appendChild(document.createTextNode(it.title));
        tr.appendChild(nm);

        let seen = false, prev = false;
        (it.weekly || []).forEach(([wk, cnt]) => {
          const td = el("td", "m-cell-wrap");
          let cls = "empty", txt = "—", bg = "", fg = "", bc = "";
          if (cnt > 0) {
            const state = !seen ? "new" : (prev ? "ongoing" : "back");
            const intensity = 0.12 + (Math.log10(cnt + 1) / Math.log10(maxCell + 1)) * 0.34;
            const baseCol = state === "new" ? cssVar("--green") : (state === "ongoing" ? cssVar("--accent-2") : cssVar("--amber"));
            cls = `c-${state}`;
            txt = cnt.toLocaleString();
            bg = withAlpha(baseCol, intensity);
            bc = withAlpha(baseCol, Math.min(0.65, intensity + 0.2));
            fg = cssVar("--text");
            td.title = `${it.id} · Week ${wk}: ${cnt.toLocaleString()} reports (${state})`;
          } else if (seen) {
            cls = "c-quiet";
            txt = "quiet";
            td.title = `${it.id} · Week ${wk}: 0 reports (quiet)`;
          } else {
            td.title = `${it.id} · Week ${wk}: not yet seen`;
          }
          seen = seen || cnt > 0;
          prev = cnt > 0;
          const cell = el("div", `m-cell ${cls}`, txt);
          if (bg) { cell.style.background = bg; cell.style.borderColor = bc; cell.style.color = fg; }
          td.appendChild(cell);
          tr.appendChild(td);
        });

        const d = wowDelta(it);
        const dt = el("td", "m-cell-wrap");
        if (d && d.label !== "—") {
          const p = el("span", d.dir === "up" ? "pill delta-up" : (d.dir === "dn" ? "pill delta-dn" : "pill quiet"), d.label);
          dt.appendChild(p);
        } else {
          const dash = el("span", "", "—"); dash.style.color = "var(--muted)";
          dt.appendChild(dash);
        }
        tr.appendChild(dt);

        const nt = el("td", "m-cell-wrap");
        nt.appendChild(makePill(it.status));
        tr.appendChild(nt);
        tb.appendChild(tr);
      });
      tbl.appendChild(tb);
      wrap.appendChild(tbl);
    }

    // --- Ingestion Runs ---
    function renderRuns() {
      const banner = document.getElementById("pipelineBanner");
      const compBar = document.getElementById("compBar");
      const compLegend = document.getElementById("compLegend");
      const compSub = document.getElementById("compSub");
      const tb = document.getElementById("runsTable");
      banner.replaceChildren(); compBar.replaceChildren(); compLegend.replaceChildren(); tb.replaceChildren();

      const totalSeen = DATA.totalReports + DATA.totalDups + DATA.totalInvalid;
      const noiseTotal = DATA.totalDups + DATA.totalInvalid;
      const validPct = totalSeen ? ((DATA.totalReports / totalSeen) * 100).toFixed(2) : "0.00";
      const dupPct = totalSeen ? ((DATA.totalDups / totalSeen) * 100).toFixed(2) : "0.00";
      const invPct = totalSeen ? ((DATA.totalInvalid / totalSeen) * 100).toFixed(2) : "0.00";
      const noisePct = totalSeen ? ((noiseTotal / totalSeen) * 100).toFixed(2) : "0.00";

      [
        ["Raw Entries Seen", totalSeen.toLocaleString(), `Across ${DATA.runs.length} weekly imports`, "var(--text)"],
        ["Valid Ingested", DATA.totalReports.toLocaleString(), `${validPct}% retained`, "var(--green)"],
        ["Duplicates Dropped", DATA.totalDups.toLocaleString(), `${dupPct}% already seen`, "var(--violet)"],
        ["Invalid Rejected", DATA.totalInvalid.toLocaleString(), `${invPct}% malformed`, "var(--amber)"],
        ["Overall Noise Rate", `${noisePct}%`, `${noiseTotal.toLocaleString()} entries filtered`, "var(--rose)"],
      ].forEach(([lbl, val, sub, col]) => {
        const c = el("div", "pb-stat");
        c.appendChild(el("div", "kpi-label", lbl));
        const v = el("div", "pb-v num", val); v.style.color = col;
        c.appendChild(v);
        c.appendChild(el("div", "pb-sub", sub));
        banner.appendChild(c);
      });

      compSub.textContent = totalSeen
        ? `${noiseTotal.toLocaleString()} of ${totalSeen.toLocaleString()} raw entries filtered out before ranking (${noisePct}% noise dropped)`
        : "No raw entries processed yet";

      if (totalSeen > 0) {
        [
          ["Valid reports", DATA.totalReports, validPct, "--green"],
          ["Duplicates", DATA.totalDups, dupPct, "--violet"],
          ["Invalid", DATA.totalInvalid, invPct, "--amber"],
        ].forEach(([name, count, pct, cv]) => {
          if (count > 0) {
            const seg = el("div", "comp-seg");
            seg.style.flexGrow = String(Math.max(1, count));
            seg.style.background = `var(${cv})`;
            seg.title = `${name}: ${count.toLocaleString()} (${pct}%)`;
            compBar.appendChild(seg);
          }
          const li = el("span", "lg-item");
          const dot = el("span", "lg-dot"); dot.style.background = `var(${cv})`;
          li.appendChild(dot);
          li.appendChild(document.createTextNode(`${name}: ${count.toLocaleString()} (${pct}%)`));
          compLegend.appendChild(li);
        });
      }

      if (!DATA.runs.length) {
        const tr = el("tr");
        const td = el("td", "empty-state", "No ingestion runs recorded yet.");
        td.colSpan = 8;
        tr.appendChild(td); tb.appendChild(tr);
        return;
      }

      DATA.runs.forEach((r, idx) => {
        const tot = r.added + r.dup + r.invalid;
        const prev = idx > 0 ? DATA.runs[idx - 1].added : null;
        const wowPct = prev ? Math.round(((r.added - prev) / prev) * 100) : null;
        const dedupRate = tot ? (r.dup / tot) * 100 : 0;
        const nRate = tot ? ((r.dup + r.invalid) / tot) * 100 : 0;

        const tr = el("tr");
        const rid = el("td", "mono", `#${r.id}`); rid.style.fontWeight = "800";
        tr.appendChild(rid);
        tr.appendChild(el("td", "mono", r.file));
        const addTd = el("td", "mono num", r.added.toLocaleString()); addTd.style.fontWeight = "700";
        tr.appendChild(addTd);

        const wowTd = el("td");
        if (wowPct === null) {
          const b = el("span", "", "baseline"); b.style.color = "var(--muted)"; b.style.fontSize = "11px";
          wowTd.appendChild(b);
        } else {
          wowTd.appendChild(el("span", wowPct > 0 ? "pill delta-up" : (wowPct < 0 ? "pill delta-dn" : "pill quiet"), `${wowPct > 0 ? "+" : ""}${wowPct}%`));
        }
        tr.appendChild(wowTd);

        tr.appendChild(el("td", "mono num", r.dup.toLocaleString())).style.color = "var(--violet)";
        tr.appendChild(el("td", "mono num", r.invalid.toLocaleString())).style.color = r.invalid ? "var(--amber)" : "var(--muted)";
        tr.appendChild(el("td", "mono num", `${dedupRate.toFixed(2)}%`));

        const nrTd = el("td", "mono num");
        nrTd.appendChild(document.createTextNode(`${nRate.toFixed(2)}%`));
        const track = el("span", "noise-mini-track");
        const fill = el("span", "noise-mini-fill");
        fill.style.display = "block";
        fill.style.width = `${Math.min(100, Math.max(8, nRate * 32))}%`;
        track.appendChild(fill);
        nrTd.appendChild(track);
        tr.appendChild(nrTd);
        tb.appendChild(tr);
      });
    }

    function renderRunsCharts() {
      const volDom = document.getElementById("runsVolumeChart");
      const noiseDom = document.getElementById("runsNoiseChart");
      if (!DATA.runs.length) {
        disposeChart("runsVolumeChart");
        disposeChart("runsNoiseChart");
        volDom.replaceChildren(el("div", "empty-state", "No run data."));
        noiseDom.replaceChildren(el("div", "empty-state", "No run data."));
        return;
      }
      const labels = DATA.runs.map((r) => `Week ${r.id}`);
      const added = DATA.runs.map((r) => r.added);
      const dups = DATA.runs.map((r) => r.dup);
      const invalids = DATA.runs.map((r) => r.invalid);
      const textCol = cssVar("--chart-text");
      const splitCol = cssVar("--chart-split");

      const c1 = initChart("runsVolumeChart");
      if (!c1) {
        if (typeof echarts === "undefined") renderSvgBarsFallback(volDom, labels, added, cssVar("--green"));
      } else {
        c1.setOption({
          animationDuration: ANIM_MS,
          tooltip: { trigger: "axis", confine: true, backgroundColor: cssVar("--card-solid"), borderColor: cssVar("--border-hi"), textStyle: { color: cssVar("--text") } },
          grid: { left: 50, right: 20, top: 26, bottom: 26 },
          xAxis: { type: "category", data: labels, axisLabel: { color: textCol, fontSize: 11 }, axisLine: { lineStyle: { color: splitCol } } },
          yAxis: {
            type: "value",
            min: (v) => Math.max(0, Math.floor((v.min * 0.85) / 500) * 500),
            axisLabel: { color: textCol, fontSize: 10.5 },
            splitLine: { lineStyle: { color: splitCol, type: "dashed" } },
          },
          series: [{
            name: "Valid Reports", type: "bar", barMaxWidth: 46, data: added,
            label: { show: true, position: "top", color: cssVar("--text"), fontFamily: "JetBrains Mono, monospace", fontSize: 10.5, fontWeight: 700, formatter: (p) => Number(p.value).toLocaleString() },
            itemStyle: {
              borderRadius: [8, 8, 0, 0],
              color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                { offset: 0, color: cssVar("--green") },
                { offset: 1, color: withAlpha(cssVar("--accent-2"), 0.72) },
              ]),
            },
          }],
        });
      }

      const c2 = initChart("runsNoiseChart");
      if (!c2) {
        if (typeof echarts === "undefined") renderSvgBarsFallback(noiseDom, labels, dups.map((d, i) => d + invalids[i]), cssVar("--amber"));
      } else {
        c2.setOption({
          animationDuration: ANIM_MS,
          tooltip: { trigger: "axis", confine: true, backgroundColor: cssVar("--card-solid"), borderColor: cssVar("--border-hi"), textStyle: { color: cssVar("--text") } },
          legend: { top: 0, right: 0, textStyle: { color: textCol, fontSize: 11 }, itemWidth: 10, itemHeight: 10 },
          grid: { left: 42, right: 16, top: 34, bottom: 26 },
          xAxis: { type: "category", data: labels, axisLabel: { color: textCol, fontSize: 11 }, axisLine: { lineStyle: { color: splitCol } } },
          yAxis: { type: "value", min: 0, axisLabel: { color: textCol, fontSize: 10.5 }, splitLine: { lineStyle: { color: splitCol, type: "dashed" } } },
          series: [
            {
              name: "Duplicates", type: "bar", barMaxWidth: 30, data: dups,
              label: { show: true, position: "top", color: cssVar("--violet"), fontFamily: "JetBrains Mono, monospace", fontSize: 10, fontWeight: 700 },
              itemStyle: { color: cssVar("--violet"), borderRadius: [6, 6, 0, 0] },
            },
            {
              name: "Invalid", type: "bar", barMaxWidth: 30, data: invalids,
              label: { show: true, position: "top", color: cssVar("--amber"), fontFamily: "JetBrains Mono, monospace", fontSize: 10, fontWeight: 700 },
              itemStyle: { color: cssVar("--amber"), borderRadius: [6, 6, 0, 0] },
            },
          ],
        });
      }
    }

    // --- Event Wiring ---
    document.querySelectorAll("[data-view]").forEach((b) => { b.onclick = () => setView(b.dataset.view); });
    document.getElementById("jumpTriageBtn").onclick = () => setView("triage");
    document.getElementById("jumpMatrixBtn").onclick = () => setView("matrix");
    document.getElementById("viewAllIssuesBtn").onclick = () => setView("triage");

    document.querySelectorAll("[data-set-theme]").forEach((b) => { b.onclick = () => setTheme(b.dataset.setTheme); });
    document.getElementById("themeBtn").onclick = () => {
      const cur = document.documentElement.getAttribute("data-theme");
      setTheme(THEMES[(THEMES.indexOf(cur) + 1) % THEMES.length]);
    };

    document.querySelectorAll("[data-scatter-mode]").forEach((b) => {
      b.onclick = () => {
        scatterMode = b.dataset.scatterMode;
        document.querySelectorAll("[data-scatter-mode]").forEach((x) => x.classList.toggle("active", x === b));
        renderScatter();
      };
    });
    document.querySelectorAll("[data-donut-mode]").forEach((b) => {
      b.onclick = () => {
        donutMode = b.dataset.donutMode;
        document.querySelectorAll("[data-donut-mode]").forEach((x) => x.classList.toggle("active", x === b));
        renderStatusDonut();
      };
    });
    document.querySelectorAll("[data-matrix-filter]").forEach((b) => {
      b.onclick = () => {
        matrixFilter = b.dataset.matrixFilter;
        document.querySelectorAll("[data-matrix-filter]").forEach((x) => x.classList.toggle("active", x === b));
        renderMatrix();
      };
    });

    document.getElementById("searchBox").addEventListener("input", (e) => { searchTerm = e.target.value; renderChips(); renderList(); });
    document.getElementById("sortSelect").addEventListener("change", (e) => { sortBy = e.target.value; renderList(); });
    document.getElementById("matrixSearch").addEventListener("input", (e) => { matrixSearch = e.target.value; renderMatrix(); });

    window.addEventListener("resize", () => resizeVisibleCharts());

    document.addEventListener("keydown", (e) => {
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      const tag = e.target && e.target.tagName;
      if (tag === "INPUT" || tag === "SELECT" || tag === "TEXTAREA") {
        if (e.key === "Escape") e.target.blur();
        return;
      }
      if (e.key === "1") setView("overview");
      else if (e.key === "2") setView("triage");
      else if (e.key === "3") setView("matrix");
      else if (e.key === "4") setView("runs");
      else if (e.key === "/") {
        e.preventDefault();
        setView("triage");
        requestAnimationFrame(() => document.getElementById("searchBox").focus());
      } else if (e.key === "t" || e.key === "T") {
        document.getElementById("themeBtn").click();
      } else if ((e.key === "j" || e.key === "k") && currentView === "triage") {
        const items = filteredIssues();
        if (!items.length) return;
        const idx = items.findIndex((i) => i.id === selectedId);
        const next = e.key === "j" ? Math.min(items.length - 1, idx + 1) : Math.max(0, idx - 1);
        selectedId = items[next].id;
        mobileDetailOpen = true;
        syncMobileTriageVisibility();
        renderList();
        renderDetail(true);
        scrollSelectedRow();
      }
    });

    // Boot
    renderStoryStrip();
    renderKpis();
    renderSpots();
    renderLeaderboard();
    renderRuns();
    const saved = (() => { try { return localStorage.getItem("crashpulse-v2-theme"); } catch (_) { return null; } })();
    setTheme(THEMES.includes(saved) ? saved : "dark");
  </script>
</body>
</html>
"""


def _safe_json_for_script(payload: dict) -> str:
    raw = json.dumps(payload, separators=(",", ":"))
    # Prevent closing </script> tags or line-separator chars inside crash messages from breaking the page.
    return (
        raw.replace("</", "<\\/")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def write_html_report(payload: dict, out_path: Path) -> int:
    html = _HTML_TEMPLATE.replace("__PAYLOAD_JSON__", _safe_json_for_script(payload))
    out_path.write_text(html, encoding="utf-8")
    return out_path.stat().st_size
