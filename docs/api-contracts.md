# Saathi API & Database Contracts (`/api/v1`)

## Phase 1 Implemented Endpoints

### `GET /api/v1/health`
Returns service status, SQLite connectivity, application version, and active AI/Speech provider modes.
```json
{
  "status": "ok",
  "database": "connected",
  "version": "0.1.0",
  "ai_provider_mode": "mock",
  "speech_provider_mode": "mock",
  "timestamp_ist": "2026-12-17T19:00:00+05:30"
}
```

### `POST /api/v1/demo/reset`
Requires the insurance demo bearer token and clears only the signed-in rider's simulation.

### `POST /api/v1/demo/persona/reset`
Idempotently restores the fictional **Ramesh Kumar** demo persona and initial simulated sample records (1 loan offer, 1 accident claim, 1 fraud complaint).

---

## Database Schema Documentation (Full Plan)

### Monetary & Time Conventions
- **Amounts:** Stored as integer **paise** (`amount_paise`, e.g., `₹2,700` = `270000` paise) to avoid floating-point rounding errors.
- **Timestamps:** Stored in UTC in SQLite; presented in **IST (`Asia/Kolkata`, `+05:30`)** in API responses and UI.

### Phase 1 Implemented Tables
1. `demo_users`: `id` (PK), `name`, `age`, `location`, `occupation`, `preferred_language`, `avg_daily_earnings_paise`, `weekly_earnings_paise`, `upcoming_emi_paise`, `is_simulated`, `created_at`, `updated_at`.
2. `cases`: `id` (PK), `user_id` (FK -> `demo_users.id`), `module_type` (`loan` | `insurance` | `fraud`), `title`, `status`, `ticket_ref` (unique), `amount_paise`, `is_simulated`, `revision`, `idempotency_key` (unique nullable), `created_at`, `updated_at`.
3. `case_timeline_events`: `id` (PK), `case_id` (FK -> `cases.id`), `event_type`, `description`, `is_simulated`, `created_at`.

### Planned Feature-Specific Tables (Phases 2–4)
- `sessions`: `id` (PK), `user_id` (FK), `language`, `started_at`, `last_active_at`.
- `loan_assessments`: `id` (PK), `case_id` (FK), `principal_paise`, `apr_bps`, `tenure_months`, `emi_paise`, `shortfall_paise`, `teachback_score`, `revision`, `created_at`.
- `insurance_claims`: `id` (PK), `case_id` (FK), `incident_at`, `incident_summary`, `missing_fields_json`, `checklist_json`, `state` (`DRAFT` | `SUBMITTED_SIMULATED`), `idempotency_key`, `revision`, `created_at`.
- `fraud_complaints`: `id` (PK), `case_id` (FK), `risk_tier` (`HIGH_RISK` | `SUSPICIOUS` | `NO_OBVIOUS_INDICATORS` | `INSUFFICIENT_INFORMATION`), `incident_category`, `channel`, `amount_paise`, `complaint_text`, `state` (`DRAFT` | `SUBMITTED_SIMULATED` | `ESCALATED_SIMULATED`), `idempotency_key`, `revision`, `deadline_at`, `escalation_triggered`.
- `evidence_metadata`: `id` (PK), `case_id` (FK), `evidence_type`, `label`, `is_synthetic`, `created_at`.
- `escalation_events`: `id` (PK), `complaint_id` (FK -> `fraud_complaints.id`, unique constraint per escalation stage to prevent duplicate escalation), `triggered_at`, `reason`, `is_simulated`.


---

## AI/ML Service Endpoints (`/api/v1/ai/...`)

All AI endpoints return a `meta` object (`provider`, `model`, `approach`, `degraded`, `is_mock`, `latency_ms`, `config_hash`, `redactions`) and set `is_simulated=true` on simulation outputs.

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/v1/ai/capabilities` | Active provider modes, models, supported languages, selected approaches, benchmark config hash |
| `POST` | `/api/v1/ai/intent/route` | Multilingual intent classification + immediate offline emergency trigger check |
| `POST` | `/api/v1/ai/speech/transcribe` | Multipart audio ASR (Sarvam Saaras / Mock) + domain post-processing + amount normalization |
| `POST` | `/api/v1/ai/speech/synthesize` | Localized TTS synthesis (Sarvam Bulbul / Mock) returning base64 audio |
| `POST` | `/api/v1/ai/loan/kfs/extract` | KFS structured extraction with evidence spans and reducing-balance arithmetic check |
| `POST` | `/api/v1/ai/loan/explain` | Plain-language localized loan explanation with numeric post-verification + glossary |
| `POST` | `/api/v1/ai/loan/whatif` | Dated EMI projection using rider-confirmed funds and pending earnings, costs and bills. Incomplete plans return a clarification. |
| `POST` | `/api/v1/ai/loan/teachback/question` | Generates localized comprehension check question from verified KFS facts |
| `POST` | `/api/v1/ai/loan/teachback/grade` | Grades user teach-back response (`UNDERSTOOD` / `PARTIAL` / `MISCONCEPTION`) |
| `POST` | `/api/v1/ai/verify/question` | Generic optional comprehension check across pillars (never blocks emergency flows) |
| `POST` | `/api/v1/ai/insurance/intake` | Stateless multi-turn accident claim extractor (capped at 3 turns, `null` for unmentioned fields) |
| `POST` | `/api/v1/ai/insurance/checklist` | Policy-grounded document checklist (`policy_sim.json`) |
| `POST` | `/api/v1/ai/insurance/summary` | Plain-language claim summary with date/number verification |
| `GET` | `/api/v1/ai/fraud/emergency-content` | Static offline-mirrored emergency guidance (1930, `cybercrime.gov.in`) |
| `POST` | `/api/v1/ai/fraud/analyze` | Scam checker with red-flag spans, prompt-injection defense, and escalate-only tier floor |
| `POST` | `/api/v1/ai/fraud/screenshot` | Multipart screenshot OCR (`eng+hin+mar`) / multimodal scam analysis |
| `POST` | `/api/v1/ai/fraud/complaint/extract` | Incident timeline & complaint field extraction (never asks for OTP/PIN/CVV/password) |
| `POST` | `/api/v1/ai/fraud/complaint/draft` | Localized + English complaint draft with dynamic evidence checklist |
| `GET`/`POST` | `/api/v1/ai/fraud/quiz` | Localized scam-awareness micro-quiz |
| `POST` | `/api/v1/ai/twin/impact` | Requires consent, the same dated budget, missed planned workdays and confirmation of whether the balance already reflects a loss. |

## v2.0 Additive Contract Notes
- `GET /health` is mounted alongside `GET /api/v1/health` with identical `HealthResponse`.
- `GET /api/v1/ai/capabilities` includes additive field `independent_hard_set_summary` (per-task hard-set sample count, selected offline/live approaches, and headline metric).
- `POST /api/v1/ai/fraud/analyze` offline default approach is `F_ENSEMBLE` (live preferred: `F6`); `POST /api/v1/ai/intent/route` offline fallback is `tfidf_svd_lr` (live preferred: `hybrid_rules_llm`).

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
