#!/usr/bin/env bash
# Run the full Saathi AI/ML live benchmark suite once GEMINI_API_KEY and/or SARVAM_API_KEY are set.
# Usage:
#   export GEMINI_API_KEY="..."
#   export SARVAM_API_KEY="..."   # optional, enables S1_live_sarvam ASR benchmark
#   ./scripts/run_live_benchmark.sh [max_cost_usd]
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
MAX_COST_USD="${1:-2.00}"

cd "${BACKEND_DIR}"

if [[ -z "${GEMINI_API_KEY:-}" && -z "${OPENAI_API_KEY:-}" && -z "${SARVAM_API_KEY:-}" ]]; then
  echo "ERROR: No live API key found in environment (set GEMINI_API_KEY and/or SARVAM_API_KEY)." >&2
  echo "Offline-only benchmark can still be run with:" >&2
  echo "  python3 -m ai_eval.hard_runner && python3 -m ai_eval.select" >&2
  exit 1
fi

echo "==> Running Saathi hard + blind benchmarks (AI_PROVIDER_MODE=live, max_cost_usd=${MAX_COST_USD})"
AI_PROVIDER_MODE=live python3 -m ai_eval.run --split hard --max-cost-usd "${MAX_COST_USD}"
python3 -m ai_eval.hard_runner
python3 -m ai_eval.select
python3 scripts/sync_docs_from_config.py
python3 -m pytest -q

echo "==> Done! Updated app/ai/selected_config.json, docs/ai-benchmark-report.md, and synced docs."
