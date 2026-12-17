<div align="center">

<img src="docs/assets/glint-mark.png" alt="Glint" width="112" height="112" />

# Glint

**Point anywhere. Understand everything. In a blink.**

*An ultra-fast, cursor-following thinking copilot for Windows — built in a warm macOS Soft Pearl aesthetic with zero dark-AI clutter.*

[![Download Installer](https://img.shields.io/badge/Download-GlintSetup--0.1.0.exe-D97336?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/TheRealSaiTama/Glint/releases/download/v0.1.0/GlintSetup-0.1.0.exe)
[![Portable EXE](https://img.shields.io/badge/Portable-Glint.exe-261E17?style=for-the-badge&logo=windows&logoColor=FAF7F1)](https://github.com/TheRealSaiTama/Glint/releases/download/v0.1.0/Glint.exe)
[![Watch Promo](https://img.shields.io/badge/Promo_Film-Watch_MP4-8C5A32?style=for-the-badge&logo=youtube&logoColor=white)](https://github.com/TheRealSaiTama/Glint/releases/download/v0.1.0/glint-promo.mp4)

<p>
  <img src="https://img.shields.io/badge/Platform-Windows_11_x64-F2EBE1?style=flat-square&labelColor=261E17&color=D97336" alt="Windows 11 x64" />
  <img src="https://img.shields.io/badge/Primary_Engine-Groq_qwen3.8--27b-F2EBE1?style=flat-square&labelColor=261E17&color=B8591E" alt="Groq LPU" />
  <img src="https://img.shields.io/badge/Failover-Gemini_3.1_Flash--Lite-F2EBE1?style=flat-square&labelColor=261E17&color=8C5A32" alt="Gemini Failover" />
  <img src="https://img.shields.io/badge/Renderer-Win32_120fps_Per--Pixel_Alpha-F2EBE1?style=flat-square&labelColor=261E17&color=54483C" alt="Win32 120fps" />
</p>

</div>

---

## Promo Film

<div align="center">
  <a href="https://github.com/TheRealSaiTama/Glint/releases/download/v0.1.0/glint-promo.mp4" title="Watch the Glint Promo Film">
    <img src="docs/assets/promo-preview.png" alt="Watch Glint in Action — Promo Film" width="860" />
  </a>
  <br />
  <sub>
    Click the card above to watch the HD promo film directly, or download <a href="docs/assets/glint-promo.mp4"><code>docs/assets/glint-promo.mp4</code></a>.
  </sub>
</div>

---

## What Makes Glint Different

Most screen-AI tools either open a giant dark chat sidebar or blindly read back whatever text is under your mouse. **Glint does neither.**

| Capability | How Glint Works |
| :--- | :--- |
| **Full-Screen + Exact-Line Dual Vision** | Captures your active monitor (`768px` overview) paired with a `1.3x` close-up strip of the exact line under your cursor — so answers reflect the *entire page context* while staying locked to what you are pointing at. |
| **Direct Solver & Critical Analyzer** | Hover over a question, MCQ, or prompt → get the **direct solution**. Hover over a claim, metric, code block, or error → get a **sharp breakdown**. Hover over blank space or chrome → Glint stays **completely silent**. |
| **Zero Mid-Sentence Cutoffs** | Adaptive multi-line Soft Pearl layout wraps cleanly up to 28 lines (`max_tokens=700`) with smooth, live typewriter streaming — never chopping off an answer mid-thought. |
| **Native 120fps Soft Pearl Popover** | Built with Win32 `UpdateLayeredWindow`, 2× supersampled rounded geometry, and dual-layer Gaussian shadows. 100% click-through (`WS_EX_TRANSPARENT | WS_EX_NOACTIVATE`) and invisible to screen recordings (`WDA_EXCLUDEFROMCAPTURE`). |
| **Groq LPU Speed + Instant Failover** | Streams over **`qwen/qwen3.8-27b`** on Groq (`reasoning_effort="none"`) for sub-second first-token feel, with automatic zero-downtime failover to **`gemini-3.1-flash-lite`** if Groq hits rate limits. |
| **Rock-Solid Hotkeys & Single Instance** | Enforces a Win32 single-instance mutex and pairs `RegisterHotKey` with an automatic `WH_KEYBOARD_LL` fallback so your ON/OFF shortcuts never get hijacked by another app. |

---

## How It Works Under the Hood

```mermaid
flowchart LR
    A["Cursor Dwell (~200ms)"] --> B["Dual-Vision Capture<br/>Full Screen + 1.3x Line Strip"]
    B --> C{"Groq LPU<br/>qwen/qwen3.8-27b"}
    C -- "429 / Rate Limit" --> D["Instant Failover<br/>gemini-3.1-flash-lite"]
    C -- "Token Stream" --> E["Soft Pearl Renderer<br/>2x Supersampled RGBA"]
    D -- "Token Stream" --> E
    E --> F["Win32 UpdateLayeredWindow<br/>120fps Click-Through Popover"]
```

---

## Boutique Warm Windows Installer

No dark terminal setup, no admin UAC prompt, no manual `.env` hunting. Run **`GlintSetup-0.1.0.exe`** to install cleanly into `%LOCALAPPDATA%\Programs\Glint`, drop in your API key right inside the wizard, and optionally enable Windows sign-in autostart.

<table>
  <tr>
    <td align="center" width="50%">
      <img src="docs/assets/setup-welcome.png" alt="Glint Setup Welcome" width="100%" />
      <br />
      <sub><b>Warm Sunlit Welcome</b> — Always-warm light theme, even on dark-mode Windows 11.</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/assets/setup-personalize.png" alt="Glint Setup Personalize" width="100%" />
      <br />
      <sub><b>Personalize & Connect Keys</b> — Auto-detects existing local keys + built-in shortcuts card.</sub>
    </td>
  </tr>
</table>

---

## Global Keyboard Shortcuts

<div align="center">
  <img src="docs/assets/shortcuts-card.png" alt="Glint Global Shortcuts" width="560" />
</div>

| Shortcut | Action |
| :--- | :--- |
| **`Alt + G`** or **`Ctrl + Shift + Space`** | Toggle Glint **ON / OFF** anywhere (shows a floating `Glint · On` / `Glint · Off` pill). |
| **`Alt + S`** | **Pin / Unpin** the current answer card in place so you can move your mouse freely while reading or typing. |

---

## Quick Start

### Option 1 — Windows Installer (Recommended)
1. Download **[GlintSetup-0.1.0.exe](https://github.com/TheRealSaiTama/Glint/releases/download/v0.1.0/GlintSetup-0.1.0.exe)** from the [v0.1.0 Release](https://github.com/TheRealSaiTama/Glint/releases/tag/v0.1.0).
2. Run the installer and paste your free [Groq API Key](https://console.groq.com/keys) (plus an optional [Gemini backup key](https://aistudio.google.com/app/apikey)).
3. Click **Finish** — rest your cursor on any question, code line, or metric for `~0.2s` and watch Glint glide in.

### Option 2 — Portable `.exe`
1. Download **[Glint.exe](https://github.com/TheRealSaiTama/Glint/releases/download/v0.1.0/Glint.exe)**.
2. Place a `.env` file beside `Glint.exe` (see `.env.example`) and double-click `Glint.exe`.

### Option 3 — Run From Source
```powershell
git clone https://github.com/TheRealSaiTama/Glint.git
cd Glint
python -m venv .venv
.venv\Scripts\pip.exe install -r requirements.txt
copy .env.example .env   # add your GROQ_API_KEY
.venv\Scripts\python.exe -m glint
```

### Configuration (`.env`)
```env
GLINT_PROVIDER=groq
GROQ_API_KEY=your_groq_key_here
GLINT_MODEL=qwen/qwen3.8-27b

# Optional zero-downtime failover if Groq hits rate limits
GEMINI_API_KEY=your_gemini_key_here

GLINT_HOTKEY=alt+g
GLINT_PIN_HOTKEY=alt+s
```

---

## Build Installer & Executable From Source

```powershell
# 1. Generate warm icon & setup wizard artwork
.venv\Scripts\python.exe packaging\make_assets.py

# 2. Build standalone windowed Glint.exe (PyInstaller)
.venv\Scripts\pyinstaller.exe --noconfirm --distpath dist --workpath build\pyinstaller build\pyinstaller\Glint.spec

# 3. Compile warm Windows installer (Inno Setup 6.7+)
& "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" packaging\glint.iss
```

### CLI Single-Shot Inspection Mode
```powershell
.venv\Scripts\python.exe -m glint --once
```

---

<div align="center">
  <sub>Built for speed, clarity, and calm software.</sub>
</div>
