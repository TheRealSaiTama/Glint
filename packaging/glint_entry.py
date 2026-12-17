"""PyInstaller entry point for the windowed Glint executable."""
from __future__ import annotations

import sys
from pathlib import Path


def _write_crash_log() -> None:
    try:
        import traceback

        log_path = Path(sys.executable).resolve().with_name("glint-crash.log")
        log_path.write_text(traceback.format_exc(), encoding="utf-8")
    except Exception:
        pass


def main() -> int:
    from glint.__main__ import main as glint_main

    return glint_main()


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except BaseException:
        _write_crash_log()
        raise
