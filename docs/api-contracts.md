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

### `POST /api/v1/demo/reset` *(Phase 1 Controlled Reset)*
Idempotently restores the fictional **Ramesh Kumar** demo persona and initial simulated sample records (1 loan offer, 1 accident claim, 1 fraud complaint).

---

## Database Schema Documentation (Full Plan)

### Monetary & Time Conventions
- **Amounts:** Stored as integer **paise** (`amount_paise`, e.g., `₹2,700` = `270000` paise) to avoid floating-point rounding errors.
- **Timestamps:** Stored in UTC in SQLite; presented in **IST (`Asia/Kolkata`, `+05:30`)** in API responses and UI.

### Phase 1 Implemented Tables
1. `demo_users`: `id` (PK), `name`, `age`, `location`, `occupation`, `preferred_language`, `avg_daily_earnings_paise`, `weekly_earnings_paise`, `upcoming_emi_paise`, `cash_before_emi_paise`, `is_simulated`, `created_at`, `updated_at`.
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
| `POST` | `/api/v1/ai/loan/whatif` | Deterministic income-drop EMI shortfall simulator (reads seeded persona if overrides omitted) |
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
| `POST` | `/api/v1/ai/twin/impact` | Consented deterministic financial digital-twin impact calculator |
