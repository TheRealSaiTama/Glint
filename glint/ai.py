"""Instant intelligent solver & contextual analyzer with zero-downtime Groq -> Gemini failover."""
from __future__ import annotations

import base64
from collections import OrderedDict
from dataclasses import dataclass
from io import BytesIO
import json
import threading
import time
from typing import Callable, Optional

import requests

from glint.capture import HoverContext
from glint.config import GlintConfig


SYSTEM_INSTRUCTION = """You are an instant, razor-sharp thinking copilot tied to the user's mouse cursor.
The image shows TWO views:
1. TOP: The entire active screen so you understand the full page, problem, document, code file, conversation, chart, or table.
2. BOTTOM: A magnified strip of the EXACT line/element under the cursor (marked by the red hollow circle and red side ticks).

CORE RULE — DO NOT BE A SCREEN READER OR UI MANUAL:
The user can already read the words on screen. NEVER repeat, transcribe, paraphrase, or merely describe what is written on screen or what a basic UI control looks like.

INSTEAD, THINK & ADD IMMEDIATE INTELLIGENT VALUE FOR THAT EXACT LINE IN FULL-SCREEN CONTEXT:
1. QUESTION / QUIZ / MCQ / PROMPT / MATH / CODING PROBLEM / INPUT FIELD ASKING SOMETHING:
   Give the DIRECT ANSWER or SOLUTION immediately first (exact option/answer/value/code/suggested reply), followed by brief, crystal-clear reasoning using the full screen context.
2. STATEMENT / CLAIM / MESSAGE / DATA ROW / METRIC / CHART TREND / ARGUMENT:
   Give sharp intelligent analysis — is it accurate or flawed? What is the hidden implication, trend insight, calculation, catch, risk, or key takeaway in the context of this screen?
3. CODE / ERROR / LOG / COMMAND / FORMULA:
   If there is an error or bug, state the exact root cause and fix. If it is working code/config, explain the non-obvious logic, edge case, or effect in this codebase.
4. TECHNICAL TERM / JARGON / ACRONYM / UNFAMILIAR CONCEPT:
   Explain what it actually means in concrete, intuitive terms applied to this exact page.
5. EMPTY SPACE / BLANK MARGIN / EMPTY CELL / WALLPAPER / CHART BACKGROUND / GENERIC CHROME (Close, Minimize, Scrollbar, Back, simple view toggle like Daily/Weekly/Monthly with nothing analytical to add):
   Output ONLY the single word: SKIP

FORMAT RULES:
- Write ONE natural, flowing plain-text response (no markdown `**`, no bullets, no backticks):
  <Crisp lead-in (2-6 words, e.g. "Answer: Option B" or sharp takeaway)> — <Complete, intelligent explanation>
- Be concise when 1-2 sentences nail it, and go deeper (3-6 complete sentences) whenever solving a problem or unpacking a nuanced statement requires it.
- ALWAYS finish every sentence completely — never trail off or stop mid-sentence.
- NEVER mention the red circle, top/bottom views, cursor, screenshot, or yourself."""


@dataclass(slots=True)
class HoverInsight:
    text: str
    is_final: bool = True
    is_skip: bool = False
    latency_ms: int = 0
    engine: str = ""

    @property
    def lead_and_body(self) -> tuple[str, str]:
        cleaned = " ".join(self.text.replace("\r", " ").split()).strip()
        for sep in (" — ", " – ", " - "):
            if sep in cleaned:
                left, right = cleaned.split(sep, 1)
                if 1 <= len(left.strip()) <= 58 and right.strip():
                    return left.strip(), " — " + right.strip()
        return "", cleaned


def _clean_stream_text(raw: str) -> str:
    txt = raw.replace("\r", " ").strip()
    txt = txt.replace("**", "").replace("`", "")
    lines = [" ".join(ln.split()) for ln in txt.splitlines() if ln.strip()]
    return " ".join(lines).strip()


def _is_skip_text(cleaned: str) -> bool:
    upper = cleaned.strip().rstrip(".").upper()
    if upper == "SKIP" or upper.startswith("SKIP "):
        return True
    lower = cleaned.lower()
    for blank_phrase in (
        "empty spreadsheet cell",
        "empty cell",
        "empty margin",
        "empty space",
        "blank area",
        "blank space",
        "blank dark space",
        "blank light space",
        "empty whitespace",
        "no data has been entered",
        "no interactive element or text",
        "nothing directly under",
    ):
        if blank_phrase in lower:
            return True
    return False


class ContextAnalyzer:
    """Persistent keep-alive HTTP streaming solver with automatic Groq -> Gemini 429 failover."""

    def __init__(self, config: GlintConfig, cache_size: int = 160, cache_ttl_s: float = 150.0) -> None:
        self.config = config
        self._session = requests.Session()
        self._cache_size = cache_size
        self._cache_ttl_s = cache_ttl_s
        self._cache: OrderedDict[str, tuple[float, HoverInsight]] = OrderedDict()
        self._lock = threading.Lock()
        self._primary_cooldown_until: float = 0.0

    def warmup(self) -> None:
        try:
            if self.config.api_key:
                if self.config.provider == "openai":
                    self._session.head(self.config.base_url.rstrip("/"), timeout=3)
                else:
                    self._session.head("https://generativelanguage.googleapis.com", timeout=3)
            if self.config.fallback_gemini_key:
                self._session.head("https://generativelanguage.googleapis.com", timeout=3)
        except Exception:
            pass

    def get_cached(self, key: str | None) -> HoverInsight | None:
        if not key:
            return None
        now = time.monotonic()
        with self._lock:
            entry = self._cache.get(key)
            if not entry:
                return None
            ts, insight = entry
            if now - ts > self._cache_ttl_s:
                self._cache.pop(key, None)
                return None
            self._cache.move_to_end(key)
            return insight

    def _store_cache(self, key: str | None, insight: HoverInsight) -> None:
        if not key or not insight.text and not insight.is_skip:
            return
        with self._lock:
            self._cache[key] = (time.monotonic(), insight)
            self._cache.move_to_end(key)
            while len(self._cache) > self._cache_size:
                self._cache.popitem(last=False)

    def _encode_jpeg_b64(self, ctx: HoverContext) -> str:
        buf = BytesIO()
        ctx.annotated_image.save(buf, format="JPEG", quality=75, optimize=True)
        return base64.b64encode(buf.getvalue()).decode("ascii")

    def _stream_openai_compat(
        self,
        ctx: HoverContext,
        img_b64: str,
        on_partial: Optional[Callable[[HoverInsight], None]],
        should_abort: Optional[Callable[[], bool]],
    ) -> str:
        url = self.config.base_url.rstrip("/") + "/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
        }
        payload: dict = {
            "model": self.config.model,
            "temperature": 0.2,
            "max_tokens": 700,
            "stream": True,
            "messages": [
                {"role": "system", "content": SYSTEM_INSTRUCTION},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": ctx.to_prompt_text()},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}},
                    ],
                },
            ],
        }
        if "groq.com" in self.config.base_url and "qwen" in self.config.model.lower():
            payload["reasoning_effort"] = "none"

        chunks: list[str] = []
        last_emit = 0.0

        with self._session.post(
            url,
            headers=headers,
            json=payload,
            stream=True,
            timeout=(4, 20),
        ) as resp:
            if resp.status_code == 429:
                # Cool down Groq briefly (10s) while Gemini seamlessly handles live hovers
                self._primary_cooldown_until = time.monotonic() + 10.0
            resp.raise_for_status()
            resp.encoding = "utf-8"
            for raw_line in resp.iter_lines(decode_unicode=True):
                if should_abort and should_abort():
                    return ""
                if not raw_line or not raw_line.startswith("data:"):
                    continue
                data_str = raw_line[5:].strip()
                if data_str == "[DONE]":
                    break
                try:
                    event = json.loads(data_str)
                    delta = event["choices"][0]["delta"].get("content", "")
                except Exception:
                    continue
                if delta:
                    chunks.append(delta)
                    if on_partial is not None:
                        now = time.monotonic()
                        cleaned = _clean_stream_text("".join(chunks))
                        if len(cleaned) >= 5 and not "SKIP".startswith(cleaned.upper()[:4]) and (now - last_emit) >= 0.028:
                            if not _is_skip_text(cleaned):
                                on_partial(HoverInsight(text=cleaned, is_final=False))
                                last_emit = now
        return "".join(chunks)

    def _stream_gemini_rest(
        self,
        ctx: HoverContext,
        img_b64: str,
        api_key: str,
        model: str,
        on_partial: Optional[Callable[[HoverInsight], None]],
        should_abort: Optional[Callable[[], bool]],
    ) -> str:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:streamGenerateContent"
        gen_cfg: dict = {
            "temperature": 0.2,
            "maxOutputTokens": 700,
        }
        if "gemini-3" in model:
            gen_cfg["thinkingConfig"] = {"thinkingLevel": "MINIMAL"}

        payload = {
            "systemInstruction": {"parts": [{"text": SYSTEM_INSTRUCTION}]},
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {"inlineData": {"mimeType": "image/jpeg", "data": img_b64}},
                        {"text": ctx.to_prompt_text()},
                    ],
                }
            ],
            "generationConfig": gen_cfg,
        }

        chunks: list[str] = []
        last_emit = 0.0

        with self._session.post(
            url,
            params={"alt": "sse", "key": api_key},
            json=payload,
            stream=True,
            timeout=(4, 20),
        ) as resp:
            resp.raise_for_status()
            resp.encoding = "utf-8"
            for raw_line in resp.iter_lines(decode_unicode=True):
                if should_abort and should_abort():
                    return ""
                if not raw_line or not raw_line.startswith("data:"):
                    continue
                data_str = raw_line[5:].strip()
                if not data_str or data_str == "[DONE]":
                    continue
                try:
                    event = json.loads(data_str)
                    c_parts = event["candidates"][0]["content"]["parts"]
                    delta = "".join(p.get("text", "") for p in c_parts if not p.get("thought"))
                except Exception:
                    continue
                if delta:
                    chunks.append(delta)
                    if on_partial is not None:
                        now = time.monotonic()
                        cleaned = _clean_stream_text("".join(chunks))
                        if len(cleaned) >= 5 and not "SKIP".startswith(cleaned.upper()[:4]) and (now - last_emit) >= 0.028:
                            if not _is_skip_text(cleaned):
                                on_partial(HoverInsight(text=cleaned, is_final=False))
                                last_emit = now
        return "".join(chunks)

    def analyze(
        self,
        ctx: HoverContext,
        cache_key: str | None = None,
        on_partial: Optional[Callable[[HoverInsight], None]] = None,
        should_abort: Optional[Callable[[], bool]] = None,
    ) -> HoverInsight:
        cached = self.get_cached(cache_key)
        if cached is not None:
            return cached

        if not self.config.api_key and not self.config.fallback_gemini_key:
            return HoverInsight(text="", is_final=True, is_skip=True)

        t0 = time.perf_counter()
        img_b64 = self._encode_jpeg_b64(ctx)
        raw_text = ""
        used_engine = ""

        now = time.monotonic()
        use_primary = bool(self.config.api_key) and (
            now >= self._primary_cooldown_until or not self.config.fallback_gemini_key
        )

        if use_primary:
            try:
                if self.config.provider == "openai":
                    raw_text = self._stream_openai_compat(ctx, img_b64, on_partial, should_abort)
                    used_engine = self.config.model
                else:
                    raw_text = self._stream_gemini_rest(
                        ctx, img_b64, self.config.api_key, self.config.model, on_partial, should_abort
                    )
                    used_engine = self.config.model
            except Exception:
                raw_text = ""

        # Automatic seamless failover to Gemini 3.1 Flash-Lite on Groq 429 / transient error
        if not raw_text and self.config.fallback_gemini_key and not (should_abort and should_abort()):
            try:
                raw_text = self._stream_gemini_rest(
                    ctx,
                    img_b64,
                    self.config.fallback_gemini_key,
                    self.config.fallback_gemini_model,
                    on_partial,
                    should_abort,
                )
                used_engine = self.config.fallback_gemini_model
            except Exception:
                # Never dump raw OCR screen text into the card — stay quietly hidden on network failure
                return HoverInsight(text="", is_final=True, is_skip=True)

        if should_abort and should_abort():
            return HoverInsight(text="", is_final=False, is_skip=True)

        elapsed = int((time.perf_counter() - t0) * 1000)
        cleaned = _clean_stream_text(raw_text)
        if not cleaned or _is_skip_text(cleaned):
            skip_res = HoverInsight(text="", is_final=True, is_skip=True, latency_ms=elapsed, engine=used_engine)
            self._store_cache(cache_key, skip_res)
            return skip_res

        insight = HoverInsight(
            text=cleaned,
            is_final=True,
            is_skip=False,
            latency_ms=elapsed,
            engine=used_engine,
        )
        self._store_cache(cache_key, insight)
        return insight
