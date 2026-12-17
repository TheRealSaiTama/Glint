"""CLI entrypoint for Glint (`python -m glint`)."""
from __future__ import annotations

import argparse
import json
import sys

from glint.ai import ContextAnalyzer
from glint.app import GlintApp
from glint.capture import capture_hover_context
from glint.config import GlintConfig


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    parser = argparse.ArgumentParser(
        prog="glint",
        description="Instant full-screen + cursor-line intelligent copilot.",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Inspect the current cursor position once and print JSON output to stdout.",
    )
    parser.add_argument("--x", type=int, default=None, help="Explicit physical X coordinate (with --once).")
    parser.add_argument("--y", type=int, default=None, help="Explicit physical Y coordinate (with --once).")
    parser.add_argument(
        "--hotkey",
        type=str,
        default=None,
        help="Override ON/OFF global hotkey (default: alt+g).",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help="Override vision model (default: qwen/qwen3.8-27b on Groq).",
    )
    parser.add_argument(
        "--save-crop",
        type=str,
        default=None,
        help="Save the full-screen + line composite sent to the model (with --once).",
    )
    args = parser.parse_args(argv)

    config = GlintConfig.load()
    if args.hotkey:
        config.toggle_hotkey = args.hotkey.strip().lower()
    if args.model:
        config.model = args.model.strip()

    if args.once:
        ctx = capture_hover_context(x=args.x, y=args.y)
        if args.save_crop:
            ctx.annotated_image.save(args.save_crop)

        analyzer = ContextAnalyzer(config)
        insight = analyzer.analyze(ctx)
        payload = {
            "cursor": [ctx.x, ctx.y],
            "window_title": ctx.window_title,
            "app_name": ctx.app_name,
            "uia_tight": ctx.uia.is_tight_control(),
            "insight": {
                "text": insight.text,
                "is_skip": insight.is_skip,
                "latency_ms": insight.latency_ms,
                "engine": insight.engine,
            },
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    app = GlintApp(config)
    app.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
