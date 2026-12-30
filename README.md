# Paytm Saathi

Saathi is a multilingual Flutter demo for gig workers. A rider can review earnings and an EMI plan, compare loan scenarios, save a simulated insurance claim, check a suspicious message and follow a support ticket. The interface supports English, Hindi, Marathi and Hinglish.

Use fictional details and documents. This demo does not initiate payments, approve credit, settle claims or file complaints. Never enter real credentials, OTPs or payment PINs.

## Run the backend

Use Python 3.13 and a virtual environment. From the repository root, run the following in PowerShell.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python setup_env.py
python fetch_ocr.py
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

On macOS or Linux, activate the environment with `source .venv/bin/activate`. The setup script generates a local JWT secret in `backend/.env`. It can also move an existing Sarvam key from the root `.env` into the private backend file. Keep keys out of Git. The OCR setup downloads and checks the model files used for local image extraction. You can skip it for text-only development.

[Health](http://127.0.0.1:8000/api/v1/health) and [interactive API docs](http://127.0.0.1:8000/docs) are available once startup finishes. AI and speech default to mock mode. The server applies numbered migrations on startup. Keep `DATABASE_URL` for rider sessions and `TEAM_DATABASE_URL` for the sample persona on separate SQLite files. Their defaults are `backend/saathi.db` and `backend/saathi_dev.db` when launched as shown.

## Run Flutter

In a second terminal at the repository root, use a Flutter SDK compatible with [pubspec.yaml](frontend/pubspec.yaml).

```sh
cd frontend
flutter pub get
flutter run -d chrome --dart-define=API_BASE_URL=http://127.0.0.1:8000/api/v1
```

The [client configuration](frontend/lib/core/config/env_config.dart) uses the same URL for web by default and 10.0.2.2 for the Android emulator. Start in [frontend/lib/main.dart](frontend/lib/main.dart). The [React preview](saathi-react/README.md) is an independent design study with local sample data.

## Verify the checkout

- From `backend`, run `python -m pytest -q`. Tests use temporary databases. Live-provider tests require explicit opt-in and credentials. Use `python export_frontend_routes.py` after route changes.
- From `frontend`, run `flutter test` and `flutter build web --no-web-resources-cdn`.
- For a manual smoke check, open Home, review and save a sample EMI plan, reload it, then open My cases. Keep today's confirmed balance separate from estimates. A missed shift removes estimated pay from the projection without debiting confirmed funds.

## Implementation guides

- [Flutter design](docs/design.md), [component studies](docs/component-reference.md) and [earlier control inventory](docs/ui-audit/controls.md)
- [Screen workflows](docs/Frontend_API.md), [HTTP route index](docs/Frontend_Routes.md) and [database map](docs/Flutter_Backend_Database_Map.md)
- [Backend setup and extraction](backend/README.md), [document and push configuration](docs/Documents_and_Push.md) and [AI integration](docs/ai-integration.md)
- [Training and evaluation](training/README.md) and [GRPO plan](GRPO_Implementation_Plan.md). Training is optional and runs separately from the application.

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
