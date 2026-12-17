# Saathi Architecture Overview

## 1. System Architecture
Saathi uses a **monorepo** (`frontend/`, `backend/`, `docs/`) with a **feature-first modular Flutter client** and a **modular monolith FastAPI backend**.

### Frontend (`frontend/`)
- **State Management:** Riverpod (`NotifierProvider` / `AsyncNotifierProvider`, manual providers without `build_runner` codegen).
- **Routing:** `GoRouter` with `StatefulShellRoute.indexedStack` for the 4 primary tabs (`Home`, `My Cases`, `Suraksha`, `Profile`), plus a central **Speak** action that opens a modal voice/text sheet without acting as a route tab.
- **Networking:** `Dio` client with configurable `API_BASE_URL` (`--dart-define` or platform-aware default: `10.0.2.2:8000` on Android, `127.0.0.1:8000` on Chrome/macOS/iOS).
- **Local Storage Abstraction:**
  - `LocalPreferences`: `shared_preferences` for language, onboarding status, theme preference, and non-sensitive settings.
  - `LocalDatabase`: Platform-independent interface (`LocalDatabase`) with `SqfliteLocalDatabase` for Android/iOS/macOS and `InMemoryLocalDatabase` for Web/Chrome (clearly labeled as session-scoped in-memory on web).

### Backend (`backend/`)
- **Framework:** FastAPI + Pydantic v2 + SQLAlchemy 2.0 + SQLite.
- **Python Runtime:** Isolated `.venv` using `/opt/homebrew/bin/python3.14`.
- **AI Provider Abstraction:** `AIProvider` & `SpeechProvider` interfaces in `backend/app/services/ai/base.py`, defaulting to `MockAIProvider` in Phase 1–4. Live providers (Gemini, OpenAI, Sarvam AI) plug in without changing domain routers or frontend code, and failed live calls never silently fabricate mock outputs.

## 2. Fraud Risk Classification Contract (Saathi Suraksha)
- **Risk Tiers:** `HIGH_RISK`, `SUSPICIOUS`, `NO_OBVIOUS_INDICATORS`, `INSUFFICIENT_INFORMATION`.
- **Safety Rule:** Never output unvalidated fraud probability percentages or unconditional guarantees of safety.
- **Categories Distinguished:** Attempted scams, unauthorized transactions, payments made under deception, ordinary payment disputes, and ambiguous situations.
- **Offline Emergency:** Emergency assistance (1930 helpline, `cybercrime.gov.in`, bank freeze steps) will operate independently of backend, AI, login, and network availability.
