# Saathi — Multilingual AI Financial Companion for Indian Gig Workers

**Team:** Bit Logger  
This is the original team overview. Follow the [current setup and verification steps](README.md) for the integrated application.

Saathi is a standalone, mobile-first financial assistance simulation designed for Indian gig workers (delivery partners, ride-hailing drivers, and irregular-income earners). It supports **English**, **Hindi**, **Marathi**, and **Hinglish** across three pillars:

1. **Loan Comprehension** (Developer 1)
2. **Accident Insurance Claims** (Developer 2)
3. **Saathi Suraksha — Fraud Detection, Offline Emergency & Complaint Management** (Developer 3 — Alok)

> **Safety & Simulation Notice:** Saathi is a standalone educational and workflow simulation. It never moves real money, never collects OTPs/UPI PINs/passwords, never approves loans or decides insurance claims, and never submits real police or regulatory complaints.

---

## Quick Start

### 1. Shared backend (FastAPI + SQLite)

Follow the [unified setup](README.md) first. Both clients use the same process.

```bash
cd backend
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Verify health:
```bash
curl http://127.0.0.1:8000/api/v1/health
```

Run backend tests:
```bash
cd backend
python -m pytest team_tests -v -k "not test_live_"
```

### 2. Frontend (Flutter 3.50.3)

```bash
cd frontend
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
- **Run both offline suites:**
  ```bash
  cd backend
  AI_PROVIDER_MODE=mock SPEECH_PROVIDER_MODE=mock RUN_LIVE_TESTS=0 python3 -m pytest tests team_tests -v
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
