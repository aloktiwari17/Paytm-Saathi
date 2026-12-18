# Saathi Development Plan & Checklist

- [x] **Phase 0:** Environment verification & approved architecture plan
- [x] **Phase 1:** Runnable Foundation (Backend `/health`, SQLite + Ramesh Kumar seed, Flutter Design System, 4-tab + Central Speak shell, ARB localization, Chrome + Android verification)
- [ ] **Phase 2:** Shared Cases Hub, Offline Emergency Assistance (1930/banks), Voice Input Shell
- [ ] **Phase 3:** Saathi Suraksha (9-category Hybrid Scam Checker, Incident Reconstruction, Complaint Draft/Submit/Escalation)
- [ ] **Phase 4:** Loan Comprehension (Dev 1) & Accident Insurance Claims (Dev 2) in parallel
- [ ] **Phase 5:** Live AI Providers (Gemini / OpenAI / Sarvam AI) + Multimodal Screenshot Analysis
- [ ] **Phase 6:** Integration Testing, Polish, Demo Script & Final APK Build


---

## AI/ML Layer Completion Status
- Shared AI/Speech provider factory (`Mock`, `Gemini`, `OpenAI`, `Sarvam`) with circuit breaker, bounded retries, PII redaction, and evaluation disk cache: **Complete**
- Multilingual language toolkit (`en`, `hi`, `mr`, `hinglish`, `romanized_mr`), Indian currency/paise normalizer, IST relative datetime resolver, ASR post-processor: **Complete**
- All 3 pillars (Loan KFS/Explain/What-If/Teach-Back, Accident Insurance Intake/Checklist/Summary, Fraud Suraksha Text/Screenshot/Emergency/Complaint/Quiz) + Digital Twin + Intent Router under `/api/v1/ai/...`: **Complete**
- Flutter data layer (`frontend/lib/features/ai_services/`) + offline emergency assets (`frontend/assets/data/`): **Complete**
- Benchmark harness (`backend/ai_eval/`), automatic selection (`backend/app/ai/selected_config.json`), and 357 offline tests (`backend/tests/test_ai_*.py`): **Complete**

## AI/ML Completion Status
- Modular AI routes (`backend/app/ai/routes/`), self-healing versioned ML artifacts (`backend/app/ai/models/loader.py`), multilingual embedding models (`fastembed` MiniLM-L12-v2), independent hard-set evaluation (`backend/ai_eval/hard_runner.py`), HTTP provider replay tests, and 13 dual-mode golden demo tests are complete and passing (`441 passed, 3 skipped`).
