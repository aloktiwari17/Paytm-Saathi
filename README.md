# Paytm Saathi

## Unified backend

Both Flutter projects use the same API at `http://127.0.0.1:8000/api/v1`.
Run these commands from `backend/` with the backend virtual environment active.

```powershell
python -m pip install -r requirements.txt
python setup_env.py
python fetch_ocr.py
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

See the [interactive API](http://127.0.0.1:8000/docs), [insurance setup](backend/README.md),
[team client](README.team.md) and [OCR results](backend/evaluation/ocr.md).
`app.team_main:app` is a compatibility import for the same server.

- Use `POST /auth/demo` and a bearer token for advanced insurance sessions, extraction and claims. The stateless `/ai/insurance/*` endpoints remain available to existing clients.
- Use `/ai/loan/*` and `/ai/fraud/*` for team workflows. The team Flutter client in `frontend/` accepts `--dart-define=API_BASE_URL=http://127.0.0.1:8000/api/v1`.
- Insurance uses `backend/.env` and `DATABASE_URL` (default `saathi.db`). Team providers default to mock and take their settings from `backend/.env.team` or process variables. Use `TEAM_DATABASE_URL` for the persona database (default `saathi_dev.db`). Keep both URLs distinct. Older team configurations using `DATABASE_URL` should rename that key.
- Run `python -m pytest tests team_tests` from the backend. Paid team tests require an explicit `RUN_LIVE_TESTS=1` and the relevant key. Train missing optional local fraud and intent weights with `python -m app.ai.models.train_models` on a fresh checkout. This regenerates the model card and held-out split.

## Insurance client

Responsive Flutter client for the simulated accident-insurance claim journey.
The generated project targets Android and web, including mobile and desktop
browser layouts.

## Local setup

1. Start the [insurance backend](backend/README.md).
2. Use http://localhost:8000/api/v1 for the local API.
3. Run `flutter pub get`.
4. Run `flutter run -d chrome` for web or select an Android device.

The Flutter SDK used to initialize this project is located at:

`E:\DOWNLOADS\WEB-DOWNLOADS\Applications\flutter-3.50.0`

The Flutter starter has no API wiring yet. Flutter does not bundle the root
`.env`. Keep provider credentials exclusively in `backend/.env`.

## AI/ML Benchmarks & Verification
```bash
cd backend
python3 -m pytest -q
python3 -m ai_eval.hard_runner && python3 -m ai_eval.select && python3 -m ai_eval.report
```
See `docs/ai-benchmark-report.md` and `docs/ai-integration.md` for independent hard-set results, `selected_config.json` (v2.0), and provider setup.

<!-- BEGIN_SELECTED_CONFIG_SYNC -->
<!-- Auto-generated from backend/app/ai/selected_config.json (v2.0, hash=f68a32f0f28d50ed) by backend/scripts/sync_docs_from_config.py -->

**Selected AI Approaches (`selected_config.json` v2.0, hash `f68a32f0f28d50ed`)**

> **Live Benchmark Status:** 11 live-only `preferred_when_live` entries are currently marked `"benchmarked": false` (`NOT_RUN` — no live API keys in container). Export `GEMINI_API_KEY` (and optionally `SARVAM_API_KEY`) and run `./backend/scripts/run_live_benchmark.sh` to benchmark live candidates and regenerate this table.

| Task | Preferred (Live) | Live Benchmarked | Verified Offline Fallback |
|---|---|---|---|
| `asr` | `S1` | No (`NOT_RUN`) | `S1` |
| `intent` | `hybrid_rules_llm` | No (`NOT_RUN`) | `tfidf_svd_lr` |
| `kfs` | `K3` | No (`NOT_RUN`) | `K1` |
| `explain` | `E2` | No (`NOT_RUN`) | `E1` |
| `whatif` | `W3` | No (`NOT_RUN`) | `W1` |
| `teachback` | `T3` | No (`NOT_RUN`) | `T1` |
| `insurance` | `I4` | No (`NOT_RUN`) | `I1` |
| `fraud_text` | `F6` | No (`NOT_RUN`) | `F_ENSEMBLE` |
| `fraud_screenshot` | `X3` | No (`NOT_RUN`) | `X1` |
| `complaint_extract` | `C3` | No (`NOT_RUN`) | `C1` |
| `complaint_draft` | `D2` | No (`NOT_RUN`) | `D1` |
| `emergency` | `rules_offline` | Yes | `rules_offline` |

<!-- END_SELECTED_CONFIG_SYNC -->
