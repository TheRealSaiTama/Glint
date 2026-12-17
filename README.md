# Glint

Instant, cursor-following thinking copilot for Windows. Point anywhere on screen and Glint understands the **entire active screen** plus the **exact line under your cursor** in a blink — solving questions directly, analyzing statements & data critically, and explaining code or errors inside a native macOS-inspired Soft Pearl popover.

## Highlights

- **Full-Screen + Exact-Line Dual Vision:** Captures the active monitor (`768px` overview) paired with a `1.3x` close-up strip of the exact line under your pointer so answers always reflect the whole page context instead of echoing raw screen text.
- **Direct Solver & Critical Analyzer (Zero Truncation):** Immediately solves questions/MCQs/prompts, analyzes claims/metrics/code, stays silent on blank space, and wraps cleanly up to 28 lines (`max_tokens=700`) with zero mid-sentence cutoffs.
- **macOS Soft Pearl Micro-Popover:** Native Win32 per-pixel alpha (`UpdateLayeredWindow`), 2x supersampled rounded geometry, dual-layer Gaussian drop shadow, and smooth adaptive typewriter reveal (`likhte hue`) — 120fps click-through (`WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_NOACTIVATE`) and excluded from screenshots (`WDA_EXCLUDEFROMCAPTURE`).
- **Groq LPU Speed + Zero-Downtime Failover:** Streams via **`qwen/qwen3.8-27b`** on Groq (`reasoning_effort="none"`) with automatic instant failover to **`gemini-3.1-flash-lite`** (`MINIMAL` thinking) if Groq hits rate limits.

## Keyboard Shortcuts

- **`Alt+G`** or **`Ctrl+Shift+Space`** — Turn Glint **ON / OFF** (shows an on-screen `Glint · On` / `Glint · Off` pill).
- **`Alt+S`** — **Pin / Unpin** (freeze) the current answer card on screen so you can move your mouse freely while reading or typing.

## Setup & Run

1. Copy `.env.example` to `.env` and add your `GROQ_API_KEY` (and optional backup `GEMINI_API_KEY`).
2. Start Glint:
   ```powershell
   .venv\Scripts\python.exe -m glint
   ```

## CLI Test Mode

- Inspect a specific or current cursor coordinate once as JSON:
  ```powershell
  .venv\Scripts\python.exe -m glint --once
  ```
