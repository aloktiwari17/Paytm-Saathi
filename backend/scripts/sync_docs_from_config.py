#!/usr/bin/env python3
"""Synchronize selected_config.json tables and benchmark hashes across README.md and docs/.

Usage:
    python3 scripts/sync_docs_from_config.py          # update docs in place
    python3 scripts/sync_docs_from_config.py --check  # exit 1 if any doc drifted
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
CONFIG_PATH = BACKEND_DIR / "app" / "ai" / "selected_config.json"

BEGIN_MARKER = "<!-- BEGIN_SELECTED_CONFIG_SYNC -->"
END_MARKER = "<!-- END_SELECTED_CONFIG_SYNC -->"

TARGETS = [
    REPO_ROOT / "README.md",
    REPO_ROOT / "docs" / "ai-integration.md",
    REPO_ROOT / "docs" / "api-contracts.md",
]


def render_sync_block() -> str:
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    bhash = cfg.get("benchmark_summary_hash", "")
    version = cfg.get("schema_version", "2.0")
    tasks = cfg.get("tasks", {})
    unbenchmarked_live = [name for name, sel in tasks.items() if not sel.get("benchmarked", False)]

    lines = [
        BEGIN_MARKER,
        f"<!-- Auto-generated from backend/app/ai/selected_config.json (v{version}, hash={bhash}) by backend/scripts/sync_docs_from_config.py -->",
        "",
        f"**Selected AI Approaches (`selected_config.json` v{version}, hash `{bhash}`)**",
        "",
    ]
    if unbenchmarked_live:
        lines.append(
            f'> **Live Benchmark Status:** {len(unbenchmarked_live)} live-only `preferred_when_live` entries are currently marked `"benchmarked": false` (`NOT_RUN` — no live API keys in container). '
            "Export `GEMINI_API_KEY` (and optionally `SARVAM_API_KEY`) and run `./backend/scripts/run_live_benchmark.sh` to benchmark live candidates and regenerate this table."
        )
        lines.append("")

    lines.extend(
        [
            "| Task | Preferred (Live) | Live Benchmarked | Verified Offline Fallback |",
            "|---|---|---|---|",
        ]
    )
    for task_name, sel in tasks.items():
        bm = "Yes" if sel.get("benchmarked", False) else "No (`NOT_RUN`)"
        lines.append(
            f"| `{task_name}` | `{sel['preferred_when_live']}` | {bm} | `{sel['fallback']}` |"
        )
    lines.extend(["", END_MARKER])
    return "\n".join(lines)


def _replace_or_append(text: str, block: str) -> str:
    pattern = re.compile(
        re.escape(BEGIN_MARKER) + r".*?" + re.escape(END_MARKER),
        flags=re.DOTALL,
    )
    if pattern.search(text):
        return pattern.sub(block, text, count=1)
    return text.rstrip() + "\n\n" + block + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Fail if any doc is out of sync.")
    args = parser.parse_args()

    block = render_sync_block()
    drifted: list[str] = []

    for target in TARGETS:
        if not target.exists():
            continue
        current = target.read_text(encoding="utf-8")
        updated = _replace_or_append(current, block)
        if current != updated:
            drifted.append(str(target.relative_to(REPO_ROOT)))
            if not args.check:
                target.write_text(updated, encoding="utf-8")

    if args.check:
        if drifted:
            print(f"DRIFT DETECTED in: {', '.join(drifted)}", file=sys.stderr)
            return 1
        print("All docs are in sync with selected_config.json.")
        return 0

    print(f"Synced {len(TARGETS)} docs ({len(drifted)} updated).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
