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
