<div align="center">

<a href="https://github.com/TheRealSaiTama/Glint/releases/tag/v0.1.0">
  <img src="docs/assets/hero-banner.png" alt="Glint — Point anywhere. Understand everything in a blink." width="100%" />
</a>

<br /><br />

<a href="https://github.com/TheRealSaiTama/Glint/releases/download/v0.1.0/GlintSetup-0.1.0.exe">
  <img src="https://img.shields.io/badge/Download_Windows_Installer-GlintSetup--0.1.0.exe-D97336?style=for-the-badge&logo=windows&logoColor=white" alt="Download GlintSetup-0.1.0.exe" />
</a>
&nbsp;
<a href="https://github.com/TheRealSaiTama/Glint/releases/download/v0.1.0/Glint.exe">
  <img src="https://img.shields.io/badge/Portable_Executable-Glint.exe-261E17?style=for-the-badge&logo=windows&logoColor=FAF7F1" alt="Download Portable Glint.exe" />
</a>
&nbsp;
<a href="https://github.com/TheRealSaiTama/Glint/releases/download/v0.1.0/glint-promo.mp4">
  <img src="https://img.shields.io/badge/Promo_Film-Watch_HD_MP4-9E4B19?style=for-the-badge&logo=youtube&logoColor=white" alt="Watch Glint Promo Film" />
</a>

</div>

---

<div align="center">
  <h3>Watch Glint in Action</h3>
  <a href="https://github.com/TheRealSaiTama/Glint/releases/download/v0.1.0/glint-promo.mp4" title="Watch the Glint Promo Film">
    <img src="docs/assets/promo-preview.png" alt="Watch Glint Promo Film" width="94%" />
  </a>
</div>

---

<div align="center">
  <img src="docs/assets/feature-bento.png" alt="Glint Core Capabilities — Dual Vision, Groq LPU Speed, Soft Pearl 120fps Popover, Direct Solver Engine" width="100%" />
</div>

<br />

<div align="center">
  <img src="docs/assets/architecture-flow.png" alt="Glint End-to-End Latency Pipeline" width="100%" />
</div>

---

<div align="center">
  <h3>Boutique Warm Windows Installer</h3>
  <p><sub>Always-warm light theme, built-in Groq & Gemini key setup, zero admin UAC prompt, and optional Windows sign-in autostart.</sub></p>
</div>

<table>
  <tr>
    <td align="center" width="50%">
      <img src="docs/assets/setup-welcome.png" alt="Glint Setup Welcome" width="100%" />
      <br />
      <sub><b>Warm Sunlit Welcome</b> — Installs cleanly into <code>%LOCALAPPDATA%\Programs\Glint</code></sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/assets/setup-personalize.png" alt="Glint Setup Personalize" width="100%" />
      <br />
      <sub><b>Personalize & Connect Keys</b> — Auto-detects existing local keys + shortcuts card</sub>
    </td>
  </tr>
</table>

---

<div align="center">
  <h3>Global Keyboard Shortcuts</h3>
  <img src="docs/assets/shortcuts-card.png" alt="Glint Global Shortcuts — Alt+G or Ctrl+Shift+Space to toggle, Alt+S to pin" width="600" />
</div>

---

<details>
<summary><b>Quick Start, Configuration & Build From Source</b></summary>

<br />

### Option 1 — Windows Installer (Recommended)
1. Download **[GlintSetup-0.1.0.exe](https://github.com/TheRealSaiTama/Glint/releases/download/v0.1.0/GlintSetup-0.1.0.exe)** from [Release v0.1.0](https://github.com/TheRealSaiTama/Glint/releases/tag/v0.1.0).
2. Paste your free [Groq API Key](https://console.groq.com/keys) (plus an optional [Gemini backup key](https://aistudio.google.com/app/apikey)) inside the setup wizard.
3. Click **Finish** — rest your cursor on any question, code line, or metric for `~0.2s` and watch Glint glide in.

### Option 2 — Portable `.exe`
1. Download **[Glint.exe](https://github.com/TheRealSaiTama/Glint/releases/download/v0.1.0/Glint.exe)**.
2. Place a `.env` file beside `Glint.exe` (see `.env.example`) and run `Glint.exe`.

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

### Rebuild Binaries & Installer
```powershell
.venv\Scripts\python.exe packaging\make_assets.py
.venv\Scripts\python.exe packaging\make_readme_visuals.py
.venv\Scripts\pyinstaller.exe --noconfirm --distpath dist --workpath build\pyinstaller build\pyinstaller\Glint.spec
& "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" packaging\glint.iss
```

### CLI Single-Shot Mode
```powershell
.venv\Scripts\python.exe -m glint --once
```

</details>

---

<div align="center">
  <sub>Built for speed, clarity, and calm software.</sub>
</div>
