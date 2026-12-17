"""Configuration and .env loader for Glint (supports primary Groq + automatic Gemini 429 failover)."""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path


def _load_dotenv() -> None:
    candidates = [
        Path.cwd() / ".env",
        Path(__file__).resolve().parent.parent / ".env",
    ]
    # Frozen builds ship .env beside Glint.exe; load it even when launched from
    # another working directory (for example the HKCU Run startup entry).
    if getattr(sys, "frozen", False):
        candidates.insert(0, Path(sys.executable).resolve().parent / ".env")
    seen: set[Path] = set()
    for env_path in candidates:
        resolved = env_path.resolve()
        if resolved in seen or not resolved.is_file():
            continue
        seen.add(resolved)
        for raw_line in resolved.read_text(encoding="utf-8-sig").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value


@dataclass(slots=True)
class GlintConfig:
    provider: str = "openai"
    api_key: str = ""
    base_url: str = "https://api.groq.com/openai/v1"
    model: str = "qwen/qwen3.8-27b"
    fallback_gemini_key: str = ""
    fallback_gemini_model: str = "gemini-3.1-flash-lite"
    toggle_hotkey: str = "alt+g"
    pin_hotkey: str = "alt+s"
    dwell_ms: int = 210

    @classmethod
    def load(cls) -> "GlintConfig":
        _load_dotenv()
        provider = os.environ.get("GLINT_PROVIDER", "groq").strip().lower() or "groq"
        base_url = os.environ.get("GLINT_BASE_URL", "").strip()
        gemini_key = (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip()
        if gemini_key.startswith("your_"):
            gemini_key = ""

        if provider in ("groq", "openai", "openrouter", "openai_compat"):
            if provider == "groq":
                api_key = (os.environ.get("GROQ_API_KEY") or os.environ.get("GLINT_API_KEY") or "").strip()
                base_url = base_url or "https://api.groq.com/openai/v1"
                default_model = "qwen/qwen3.8-27b"
            elif provider == "openrouter":
                api_key = (os.environ.get("OPENROUTER_API_KEY") or os.environ.get("GLINT_API_KEY") or "").strip()
                base_url = base_url or "https://openrouter.ai/api/v1"
                default_model = "openai/gpt-5-nano"
            else:
                api_key = (os.environ.get("OPENAI_API_KEY") or os.environ.get("GLINT_API_KEY") or "").strip()
                base_url = base_url or "https://api.openai.com/v1"
                default_model = "gpt-5-nano"
            model = os.environ.get("GLINT_MODEL", default_model).strip() or default_model
            api_kind = "openai"
        else:
            api_key = (gemini_key or os.environ.get("GLINT_API_KEY") or "").strip()
            model = os.environ.get("GLINT_MODEL", "gemini-3.1-flash-lite").strip() or "gemini-3.1-flash-lite"
            api_kind = "gemini"

        if api_key.startswith("your_"):
            api_key = ""

        toggle_hotkey = os.environ.get("GLINT_HOTKEY", "alt+g").strip().lower() or "alt+g"
        pin_hotkey = os.environ.get("GLINT_PIN_HOTKEY", "alt+s").strip().lower() or "alt+s"
        return cls(
            provider=api_kind,
            api_key=api_key,
            base_url=base_url,
            model=model,
            fallback_gemini_key=gemini_key if api_kind != "gemini" else "",
            toggle_hotkey=toggle_hotkey,
            pin_hotkey=pin_hotkey,
        )
