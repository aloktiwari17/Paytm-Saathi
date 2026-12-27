# Saathi AI/ML Layer Integration Guide

## 1. Ownership & Package Layout
All AI/ML backend code lives in `backend/app/ai/` and `backend/app/services/ai/`. Module owners (`loan`, `insurance`, `fraud`) can either import service functions directly or call the HTTP endpoints mounted under `/api/v1/ai/...` via the single `app.include_router(build_ai_router(...), prefix=settings.api_v1_prefix)` line in `backend/app/main.py`.

Frontend integration lives exclusively in `frontend/lib/features/ai_services/` (no edits to `lib/core/`, `lib/shared/`, `lib/l10n/`, or `router.dart`) plus offline emergency JSON assets in `frontend/assets/data/`.

## 2. Provider Configuration & Live Degradation Policy
Team providers read process variables or `backend/.env.team` as described by `backend/team.env.example`.
The advanced insurance routes use `backend/.env`. See the [unified setup](../README.md).
- `AI_PROVIDER_MODE=mock|gemini|openai` (default: `mock`)
- `SPEECH_PROVIDER_MODE=mock|sarvam` (default: `mock`)
- `GEMINI_MODEL=gemini-3.1-flash-lite` (verified live on Gemini REST v1beta; `gemini-2.5-flash` and `gemini-2.0-flash` returned 404 deprecated for new projects)
- `OPENAI_MODEL=gpt-4o-mini`
- `SARVAM_ASR_MODEL=saaras:v4` (mode `codemix`), `SARVAM_TTS_MODEL=bulbul:v3` (speaker `shubh`)

**No silent mock fallback:** When `AI_PROVIDER_MODE` is `gemini` or `openai`, upstream failures never fall back to `MockAIProvider`. Instead, hybrid/LLM pipelines degrade to their real deterministic/classical ML counterparts with `degraded=true` and `is_mock=false`, or raise `AI_PROVIDER_UNAVAILABLE` (`retryable=true`) in the standard error envelope.

## 3. Hard Safety & Simulation Invariants
1. **PII/Sensitive Redaction (`app/ai/safety/redact.py`)**: Redacts OTPs, UPI PINs, Luhn-valid card numbers, 12-digit Aadhaar (Roman + Devanagari), PAN, IFSC, bank account numbers, and phone numbers (keeping last 2 digits) before any external LLM call, in logs (`PIIRedactingLogFilter`), and in responses, while preserving ₹ amounts and dates.
2. **Fraud Tier Policy**: Never outputs fraud probability percentages or claims anything is "safe" or "guaranteed". Uses only `FraudRiskTier` (`HIGH_RISK`, `SUSPICIOUS`, `NO_OBVIOUS_INDICATORS`, `INSUFFICIENT_INFORMATION`) and `FraudIncidentCategory`.
3. **Deterministic Arithmetic & Numeric Post-Check**: All EMI, shortfall, total, and date arithmetic runs in Python (integer paise, injected IST clock). LLM-generated explanations are post-verified by `verify_numbers_in_text`; failures fall back to deterministic localized templates.
4. **Evidence Grounding**: Extracted fields carry `evidence` spans verified against the user utterance via `verify_evidence_span`; unmentioned fields stay `null` and appear in `missing_fields`. Relative dates (`kal`, `parso`, `yesterday`, `2 days ago`, `3 din pehle`) resolve against IST `now` with `needs_confirmation=true`.
5. **Prompt-Injection Defense**: Untrusted text and OCR output are wrapped in `<untrusted_user_data>...</untrusted_user_data>`, scanned by `detect_injection_attempt`, and guarded by the escalate-only `enforce_tier_floor` policy.
6. **100% Offline Emergency Guidance**: `emergency_triggers.json` and `emergency_guidance.json` (mirrored into `frontend/assets/data/`) trigger 1930 / `cybercrime.gov.in` guidance purely via local regex rules with zero LLM or network dependency.
7. **Simulation Labeling**: All simulated case/pillar responses carry `is_simulated=true`.

## 4. Ambiguity Decisions Recorded
- **Gemini Default Model**: Probed live `v1beta/models` endpoint and selected `gemini-3.1-flash-lite` as default because `gemini-2.5-flash` and `gemini-2.0-flash` returned HTTP 404 for new API projects.
- **Flutter Data Layer & Core Isolation**: Built `AiApiClient` with its own `Dio` instance (45s `receiveTimeout`, multipart support) reading `EnvConfig.apiBaseUrl` and throwing `ApiException.fromDio`, avoiding any modifications to the frozen `lib/core/` foundation.
- **Selected Production Approaches**: Driven by `backend/app/ai/selected_config.json`, generated automatically by `python3 -m ai_eval.select` from held-out `test` split metrics. Re-running `python3 -m ai_eval.run --split test --providers auto` with live API keys in env and `python3 -m ai_eval.select` seamlessly updates `selected_config.json`.
- **Stateless Multi-Turn Intake**: Insurance and fraud complaint extraction endpoints accept `current_form` and `turn_index` in the request body so every call is stateless and idempotent, terminating follow-up questions after `max_turns=3`.

## 5. Flutter Data Layer Usage (`frontend/lib/features/ai_services/`)
- `aiRepositoryProvider` exposes typed methods for all `/api/v1/ai/...` endpoints (`routeIntent`, `transcribeAudio`, `synthesizeSpeech`, `extractLoanKfs`, `explainLoan`, `simulateLoanWhatIf`, `getTeachbackQuestion`, `gradeLoanTeachback`, `verifyComprehension`, `runInsuranceIntake`, `getInsuranceChecklist`, `getInsuranceSummary`, `analyzeFraudText`, `analyzeFraudScreenshot`, `getEmergencyContent`, `extractFraudComplaint`, `draftFraudComplaint`, `getFraudQuiz`, `submitFraudQuiz`, `simulateTwinImpact`).
- `offlineEmergencyServiceProvider` evaluates `assets/data/emergency_triggers.json` and returns localized steps from `assets/data/emergency_guidance.json` with zero network calls.


## Persisted Classical ML Models & Real-World Generalization

- Real scikit-learn models are trained via `cd backend && python3 -m app.ai.models.train_models` and persisted under `backend/app/ai/models/artifacts/` (`fraud_tfidf_lr.joblib`, `fraud_svd_embedding_lr.joblib`, `intent_tfidf_lr.joblib`, `intent_svd_embedding_lr.joblib`, `model_card.json`).
- Scanned/image-only PDFs are rendered to PNG pages via `pypdfium2` before Tesseract OCR (`eng+hin+mar`) and Gemini Vision (`K4_multimodal`).
- `selected_config.json` (v2.0, synced below via `backend/scripts/sync_docs_from_config.py`) routes live requests to hybrid/LLM/multimodal approaches when live keys are configured (marked `"benchmarked": false` until live benchmarks are run via `./backend/scripts/run_live_benchmark.sh`) while retaining verified offline fallbacks (`F_ENSEMBLE`, `tfidf_svd_lr`, `K1`, `E1`, `W1`, `T1`, `I1`, `X1`, `C1`, `D1`, `S1`) and offline-only `emergency` (`rules_offline`).

## 6. Modular Route Architecture, Self-Healing ML Artifacts & Independent Hard-Set Evaluation (v2.0)

- **Modular Routers (`backend/app/ai/routes/`)**: `backend/app/ai/router.py` is a thin assembler (`build_ai_router`) registering domain routers from `routes/{intent,speech,loan,insurance,fraud,twin}.py` with shared `AIRouteContext` in `routes/_helpers.py`.
- **Root & Versioned Health Endpoints**: Both `GET /health` and `GET /api/v1/health` return `HealthResponse`; `GET /api/v1/ai/capabilities` exposes `benchmark_summary_hash`, `selected_approaches`, and `independent_hard_set_summary`.
- **Artifact Versioning & Self-Heal (`backend/app/ai/models/loader.py`)**: All `.joblib` artifacts (including `fraud_multilingual_embed_lr.joblib` and `intent_multilingual_embed_lr.joblib` trained on 384-d `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, plus `fraud_tfidf_lr.joblib`, `fraud_svd_embedding_lr.joblib`, `intent_tfidf_lr.joblib`, `intent_svd_embedding_lr.joblib`) are committed and tracked in `model_card.json` with `sklearn_version` and `sha256_prefix`. If an artifact is missing or mismatched on a fresh clone, `load_verified_artifact()` automatically retrains and regenerates all artifacts via `train_and_save_all()`.
- **Offline Fraud Ensemble (`F_ENSEMBLE`)**: Selected offline fallback for `fraud_text` combines calibrated TF-IDF+LR (`F2`), multilingual rules (`F1`), and 100% offline emergency triggers (`emergency_triggers.json` v1.5) to meet all three safety gates on the 212-item independent multilingual hard set (`HIGH_RISK recall = 0.9818 >= 0.95`, `emergency recall = 1.0000 >= 0.98`, `false HIGH_RISK on legitimate = 0.0000 <= 0.03` on both the 212-row hard set and 120-row blind probe set).
- **Same-Sample Independent Hard-Set Benchmarks (`backend/ai_eval/hard_runner.py`)**: Run `python3 -m ai_eval.hard_runner && python3 -m ai_eval.select && python3 -m ai_eval.report` to evaluate all 12 tasks on identical disjoint multilingual hard-set rows (`backend/ai_eval/datasets/hard/*.jsonl`), compute row-resampled bootstrap CIs (`ci_lo <= point_estimate <= ci_hi`), and regenerate `selected_config.json` (v2.0) and `docs/ai-benchmark-report.md`.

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
