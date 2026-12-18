# Saathi — Multilingual AI Financial Companion for Indian Gig Workers

**Team:** Bit Logger  
**Current Phase:** Phase 1 — Runnable Foundation

Saathi is a standalone, mobile-first financial assistance simulation designed for Indian gig workers (delivery partners, ride-hailing drivers, and irregular-income earners). It supports **English**, **Hindi**, **Marathi**, and **Hinglish** across three pillars:

1. **Loan Comprehension** (Developer 1)
2. **Accident Insurance Claims** (Developer 2)
3. **Saathi Suraksha — Fraud Detection, Offline Emergency & Complaint Management** (Developer 3 — Alok)

> **Safety & Simulation Notice:** Saathi is a standalone educational and workflow simulation. It never moves real money, never collects OTPs/UPI PINs/passwords, never approves loans or decides insurance claims, and never submits real police or regulatory complaints.

---

## Quick Start

### 1. Backend (FastAPI + SQLite on Python 3.14)

```bash
cd /Volumes/MacProjects/Hackathons/Saathi/backend
.venv/bin/uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Verify health:
```bash
curl http://127.0.0.1:8000/api/v1/health
```

Run backend tests:
```bash
cd /Volumes/MacProjects/Hackathons/Saathi/backend
.venv/bin/pytest -v
```

### 2. Frontend (Flutter 3.50.3)

```bash
cd /Volumes/MacProjects/Hackathons/Saathi/frontend
flutter pub get
flutter run -d chrome
```

For Android Emulator (uses `10.0.2.2:8000` by default on Android):
```bash
flutter run -d android
```

For a physical Android device on the same Wi-Fi:
```bash
flutter run -d android --dart-define=API_BASE_URL=http://<YOUR_MAC_LAN_IP>:8000/api/v1
```

---

## Documentation

- [Architecture Overview](docs/architecture.md)
- [Design System](docs/design-system.md)
- [API & Database Contracts](docs/api-contracts.md)
- [Team Integration Guide](docs/team-integration.md)
- [Development Plan](docs/development-plan.md)


## AI/ML Layer Quickstart
- **Run backend (offline mock mode):**
  ```bash
  cd backend
  AI_PROVIDER_MODE=mock SPEECH_PROVIDER_MODE=mock uvicorn app.main:app --reload --port 8000
  ```
- **Run all tests (357 tests, 100% offline):**
  ```bash
  cd backend
  AI_PROVIDER_MODE=mock SPEECH_PROVIDER_MODE=mock python3 -m pytest -v
  ```
- **Run benchmarks & automatic approach selection:**
  ```bash
  cd backend
  python3 -m ai_eval.datasets.generate
  python3 -m ai_eval.run --split test --providers offline --seed 42   # or --providers auto with API keys
  python3 -m ai_eval.select
  python3 -m ai_eval.report
  ```
- See `docs/ai-integration.md` and `docs/ai-benchmark-report.md` for full architecture, safety guarantees, and benchmark tables.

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
