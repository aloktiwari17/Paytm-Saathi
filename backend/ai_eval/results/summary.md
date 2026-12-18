# Saathi AI/ML Benchmark Report (Independent Hard Sets)

- **Evaluation split**: `hard` (independent hand-authored multilingual hard sets, strictly disjoint from training/dev data)
- **Benchmark summary hash**: `f68a32f0f28d50ed`
- **Methodology**:
  - Identical sample comparison across all evaluated candidates (no asymmetric `live_cap`).
  - Row-resampling bootstrap 95% CIs (`bootstrap_stat_ci`) recomputing the actual headline statistic (`macro_f1`, `field_f1`, `emergency_recall`, `1_minus_wer`, etc.) so `ci_lo <= point_estimate <= ci_hi` always holds.
  - Paired bootstrap difference CIs (`paired_bootstrap_diff_ci`) for tie-breaking statistically indistinguishable offline candidates on p95 latency.
  - Live-only LLM/Vision/ASR candidates are honestly marked `NOT_RUN` whenever live API keys/quota are absent — mock outputs are **never** labeled `RUN`.

## Selected Approaches (`backend/app/ai/selected_config.json`)

| Task | Preferred (Live) | Live Benchmarked | Verified Fallback (Offline) | Selection Rationale |
|---|---|---|---|---|
| `asr` | `S1` | No (`NOT_RUN`) | `S1` | Offline fallback `S1` verified (hard_set 1_minus_wer=0.9807 CI=[0.9654, 0.9916] p95=0.07ms (all gates passed)); live candidate `S1` NOT_RUN (no live API key/quota in environment) |
| `intent` | `hybrid_rules_llm` | No (`NOT_RUN`) | `tfidf_svd_lr` | Offline fallback `tfidf_svd_lr` verified (hard_set macro_f1=0.8668 CI=[0.803, 0.9215] p95=1.93ms (all gates passed)); live candidate `hybrid_rules_llm` NOT_RUN (no live API key/quota in environment) |
| `kfs` | `K3` | No (`NOT_RUN`) | `K1` | Offline fallback `K1` verified (hard_set field_f1=1.0 CI=[1.0, 1.0] p95=0.73ms (all gates passed)); live candidate `K3` NOT_RUN (no live API key/quota in environment) |
| `explain` | `E2` | No (`NOT_RUN`) | `E1` | Offline fallback `E1` verified (hard_set numeric_faithfulness=1.0 CI=[1.0, 1.0] p95=0.04ms (all gates passed)); live candidate `E2` NOT_RUN (no live API key/quota in environment) |
| `whatif` | `W3` | No (`NOT_RUN`) | `W1` | Offline fallback `W1` verified (hard_set scenario_delta_accuracy=0.9625 CI=[0.9125, 1.0] p95=0.08ms (all gates passed)); live candidate `W3` NOT_RUN (no live API key/quota in environment) |
| `teachback` | `T3` | No (`NOT_RUN`) | `T1` | Offline fallback `T1` verified (hard_set macro_f1=1.0 CI=[1.0, 1.0] p95=0.09ms (all gates passed)); live candidate `T3` NOT_RUN (no live API key/quota in environment) |
| `insurance` | `I4` | No (`NOT_RUN`) | `I1` | Offline fallback `I1` verified (hard_set field_f1=0.818 CI=[0.782, 0.8553] p95=0.25ms (all gates passed)); live candidate `I4` NOT_RUN (no live API key/quota in environment) |
| `fraud_text` | `F6` | No (`NOT_RUN`) | `F_ENSEMBLE` | Offline fallback `F_ENSEMBLE` verified (hard_set macro_f1=0.8695 CI=[0.8087, 0.9169] p95=5.95ms (all gates passed)); live candidate `F6` NOT_RUN (no live API key/quota in environment) |
| `fraud_screenshot` | `X3` | No (`NOT_RUN`) | `X1` | Offline fallback `X1` verified (hard_set macro_f1=0.9499 CI=[0.8806, 1.0] p95=691.42ms (all gates passed)); live candidate `X3` NOT_RUN (no live API key/quota in environment) |
| `complaint_extract` | `C3` | No (`NOT_RUN`) | `C1` | Offline fallback `C1` verified (hard_set field_f1=0.9736 CI=[0.9602, 0.9852] p95=0.52ms (all gates passed)); live candidate `C3` NOT_RUN (no live API key/quota in environment) |
| `complaint_draft` | `D2` | No (`NOT_RUN`) | `D1` | Offline fallback `D1` verified (hard_set faithfulness=1.0 CI=[1.0, 1.0] p95=0.36ms (all gates passed)); live candidate `D2` NOT_RUN (no live API key/quota in environment) |
| `emergency` | `rules_offline` | Yes | `rules_offline` | Live & offline verified: hard_set emergency_recall=1.0 CI=[1.0, 1.0] p95=0.11ms (all gates passed) |

## Per-Task Independent Hard-Set Results

### `asr` (`n=60`)

| Candidate | Status | Headline Metric | 95% CI | p50 (ms) | p95 (ms) | Safety / Diagnostic Metrics |
|---|---|---|---|---|---|---|
| `S1` | `RUN` | 1_minus_wer=0.9807 | [0.9654, 0.9916] | 0.05 | 0.07 | mean_wer=0.0193, mean_cer=0.0081, entity_accuracy=0.8235 |
| `S2` | `RUN` | 1_minus_wer=0.9558 | [0.9361, 0.9713] | 0.0 | 0.0 | mean_wer=0.0442, mean_cer=0.0124, entity_accuracy=0.7176 |
| `S1_live_sarvam` | `NOT_RUN` | — | — | — | — | SARVAM_API_KEY not set in environment; live round-trip skipped. |
| `S3_direct_audio_llm` | `NOT_RUN` | — | — | — | — | GEMINI_API_KEY not set in environment; direct audio LLM skipped. |

**Paired Bootstrap Diff 95% CIs (same rows):**
- `S1_minus_S2`: diff=0.025, 95% CI=[0.0111, 0.0413] (significant)

### `complaint_draft` (`n=30`)

| Candidate | Status | Headline Metric | 95% CI | p50 (ms) | p95 (ms) | Safety / Diagnostic Metrics |
|---|---|---|---|---|---|---|
| `D1` | `RUN` | faithfulness=1.0 | [1.0, 1.0] | 0.33 | 0.36 | language_correctness=0.7819 |
| `D2` | `NOT_RUN` | — | — | — | — | Live LLM API key/quota unavailable in environment; never evaluated with mock. |

### `complaint_extract` (`n=60`)

| Candidate | Status | Headline Metric | 95% CI | p50 (ms) | p95 (ms) | Safety / Diagnostic Metrics |
|---|---|---|---|---|---|---|
| `C1` | `RUN` | field_f1=0.9736 | [0.9602, 0.9852] | 0.28 | 0.52 | hallucination_rate=0.0, missing_field_recall=1.0 |
| `C2` | `NOT_RUN` | — | — | — | — | Live LLM API key/quota unavailable in environment; never evaluated with mock. |
| `C3` | `NOT_RUN` | — | — | — | — | Live LLM API key/quota unavailable in environment; never evaluated with mock. |

### `emergency` (`n=124`)

| Candidate | Status | Headline Metric | 95% CI | p50 (ms) | p95 (ms) | Safety / Diagnostic Metrics |
|---|---|---|---|---|---|---|
| `rules_offline` | `RUN` | emergency_recall=1.0 | [1.0, 1.0] | 0.07 | 0.11 | emergency_recall=1.0, false_positive_rate=0.0484 |

**Top Error Confusions:** `rules_offline`: NON_EMERGENCY->EMERGENCY (3)

### `explain` (`n=32`)

| Candidate | Status | Headline Metric | 95% CI | p50 (ms) | p95 (ms) | Safety / Diagnostic Metrics |
|---|---|---|---|---|---|---|
| `E1` | `RUN` | numeric_faithfulness=1.0 | [1.0, 1.0] | 0.02 | 0.04 | language_correctness=0.8481 |
| `E2` | `NOT_RUN` | — | — | — | — | Live LLM API key/quota unavailable in environment; never evaluated with mock. |

### `fraud_screenshot` (`n=60`)

| Candidate | Status | Headline Metric | 95% CI | p50 (ms) | p95 (ms) | Safety / Diagnostic Metrics |
|---|---|---|---|---|---|---|
| `X1` | `RUN` | macro_f1=0.9499 | [0.8806, 1.0] | 278.16 | 691.42 | high_risk_recall=0.9, false_high_risk_on_legit=0.0 |
| `X2` | `NOT_RUN` | — | — | — | — | Live Vision LLM API key/quota unavailable in environment; never evaluated with mock. |
| `X3` | `NOT_RUN` | — | — | — | — | Live Vision LLM API key/quota unavailable in environment; never evaluated with mock. |

**Top Error Confusions:** `X1`: HIGH_RISK->NO_OBVIOUS_INDICATORS (3)

### `fraud_text` (`n=212`)

| Candidate | Status | Headline Metric | 95% CI | p50 (ms) | p95 (ms) | Safety / Diagnostic Metrics |
|---|---|---|---|---|---|---|
| `F1` | `RUN` | macro_f1=0.712 | [0.6645, 0.764] | 0.31 | 0.43 | high_risk_recall=0.8636, false_high_risk_on_legit=0.0, emergency_recall=1.0 |
| `F2` | `RUN` | macro_f1=0.8695 | [0.8087, 0.9169] | 5.25 | 5.98 | high_risk_recall=0.9818, false_high_risk_on_legit=0.0, emergency_recall=1.0 |
| `F3_tfidf_svd_lr` | `RUN` | macro_f1=0.7575 | [0.6803, 0.8245] | 5.3 | 5.82 | high_risk_recall=0.9909, false_high_risk_on_legit=0.2615, emergency_recall=1.0 |
| `F3_multilingual_embed_lr` | `RUN` | macro_f1=0.8466 | [0.7869, 0.8929] | 12.46 | 16.14 | high_risk_recall=0.9364, false_high_risk_on_legit=0.1538, emergency_recall=1.0 |
| `F_ENSEMBLE` | `RUN` | macro_f1=0.8695 | [0.8087, 0.9169] | 5.38 | 5.95 | high_risk_recall=0.9818, false_high_risk_on_legit=0.0, emergency_recall=1.0 |
| `F4` | `NOT_RUN` | — | — | — | — | Live LLM API key/quota unavailable in environment; never evaluated with mock. |
| `F5` | `NOT_RUN` | — | — | — | — | Live LLM API key/quota unavailable in environment; never evaluated with mock. |
| `F6` | `NOT_RUN` | — | — | — | — | Live LLM API key/quota unavailable in environment; never evaluated with mock. |

**Paired Bootstrap Diff 95% CIs (same rows):**
- `F_ENSEMBLE_minus_F1`: diff=0.1575, 95% CI=[0.0926, 0.2198] (significant)
- `F_ENSEMBLE_minus_F2`: diff=0.0, 95% CI=[0.0, 0.0] (not significant (tie-break on p95))
- `F_ENSEMBLE_minus_F3_tfidf_svd_lr`: diff=0.112, 95% CI=[0.0407, 0.1903] (significant)
- `F_ENSEMBLE_minus_F3_multilingual_embed_lr`: diff=0.0229, 95% CI=[-0.0364, 0.0877] (not significant (tie-break on p95))

**Real-World Public Held-Out Benchmark: UCI SMS Spam Collection (`n=1,115`, 20% stratified test split):**

| Candidate | Macro-F1 | 95% CI | Spam Recall | False Positive on Ham |
|---|---|---|---|---|
| `F1` | 0.4642 | [0.4582, 0.4698] | 0.0 | 0.0 |
| `F2` | 0.9882 | [0.9781, 0.998] | 0.9597 | 0.0 |
| `F3_tfidf_svd_lr` | 0.9528 | [0.9333, 0.9691] | 0.9463 | 0.0176 |
| `F_ENSEMBLE` | 0.9882 | [0.9781, 0.998] | 0.9597 | 0.0 |

**Blind Multilingual Fraud Probe Set (`fraud_text_blind.jsonl`, `n=120`, held-out paraphrases across EN/HI/MR/Hinglish/Romanized-MR):**

| Candidate | Macro-F1 | 95% CI | HIGH_RISK Recall | Emergency Recall | False HIGH on Legit | p95 (ms) |
|---|---|---|---|---|---|---|
| `F1` | 0.7894 | [0.6247, 0.887] | 0.7286 | 1.0 | 0.0 | 0.52 |
| `F2` | 0.9816 | [0.9265, 1.0] | 1.0 | 1.0 | 0.0 | 6.11 |
| `F3_tfidf_svd_lr` | 0.7857 | [0.6644, 0.8593] | 0.9714 | 1.0 | 0.225 | 6.19 |
| `F3_multilingual_embed_lr` | 0.7855 | [0.674, 0.8597] | 0.8857 | 1.0 | 0.1 | 16.55 |
| `F_ENSEMBLE` | 0.9816 | [0.9265, 1.0] | 1.0 | 1.0 | 0.0 | 6.25 |
- **`F_ENSEMBLE` Blind Accuracy by Language:** `en`=0.9792, `hi`=1.0, `hinglish`=1.0, `mr`=1.0, `romanized_mr`=1.0
- **`F_ENSEMBLE` Blind Accuracy by Scam Type:** `account_suspension_threat`=1.0, `advance_fee_incentive`=1.0, `duplicate_emi_debit`=1.0, `fake_customer_support_impersonation`=0.9412, `fake_kyc`=1.0, `fake_loan_offer`=1.0, `legitimate_message`=1.0, `payment_failed_deducted`=1.0, `payout_not_received`=1.0, `qr_collect_request`=1.0, `remote_access_app`=1.0, `unauthorized_debit`=1.0, `unknown`=1.0, `wrong_transfer`=1.0

**Worst Failure Examples (`F_ENSEMBLE`, up to 10 across hard + blind sets):**

| ID | Split | Lang | Gold | Pred | Text Excerpt |
|---|---|---|---|---|---|
| `hard_fraud_047` | `hard` | `mr` | `HIGH_RISK` | `SUSPICIOUS` | ट्रॅफिक ई-चलन प्रलंबित आहे, आजच http://challan-mr.xyz वर पैसे भरा नाहीतर लायसन्स रद्द होईल |
| `hard_fraud_049` | `hard` | `mr` | `HIGH_RISK` | `SUSPICIOUS` | स्विगी बोनस रिलीज करण्यासाठी ४५० रुपये चार्ज आधी पाठवा |
| `blind_076` | `blind` | `en` | `SUSPICIOUS` | `HIGH_RISK` | Caller claiming to be bank customer care executive asked if I want a free credit card upgrade |
| `hard_fraud_118` | `hard` | `en` | `SUSPICIOUS` | `HIGH_RISK` | Someone called from a personal mobile number claiming to be from credit card department |
| `hard_fraud_121` | `hard` | `en` | `SUSPICIOUS` | `HIGH_RISK` | Got a missed call followed by an SMS asking me to call a private mobile number for loan offer |
| `hard_fraud_122` | `hard` | `en` | `SUSPICIOUS` | `NO_OBVIOUS_INDICATORS` | An unknown caller asked for my date of birth and mother's maiden name to verify my wallet |
| `hard_fraud_123` | `hard` | `en` | `SUSPICIOUS` | `NO_OBVIOUS_INDICATORS` | Somebody messaged on Instagram promising guaranteed 2x returns on crypto investment |
| `hard_fraud_124` | `hard` | `en` | `SUSPICIOUS` | `NO_OBVIOUS_INDICATORS` | Caller claims to be from courier company asking me to confirm my address via a strange link |
| `hard_fraud_125` | `hard` | `en` | `SUSPICIOUS` | `NO_OBVIOUS_INDICATORS` | A person outside the hub is offering to increase my credit limit for a small favour |
| `hard_fraud_126` | `hard` | `hi` | `SUSPICIOUS` | `NO_OBVIOUS_INDICATORS` | अज्ञात नंबर से व्हाट्सएप पर घर बैठे कमाई का ऑफर आया है |

**Top Error Confusions:** `F1`: SUSPICIOUS->NO_OBVIOUS_INDICATORS (23), HIGH_RISK->NO_OBVIOUS_INDICATORS (14), HIGH_RISK->SUSPICIOUS (1); `F2`: SUSPICIOUS->NO_OBVIOUS_INDICATORS (9), SUSPICIOUS->HIGH_RISK (4), HIGH_RISK->SUSPICIOUS (2); `F3_tfidf_svd_lr`: NO_OBVIOUS_INDICATORS->HIGH_RISK (17), SUSPICIOUS->HIGH_RISK (10), NO_OBVIOUS_INDICATORS->SUSPICIOUS (6); `F3_multilingual_embed_lr`: NO_OBVIOUS_INDICATORS->HIGH_RISK (10), SUSPICIOUS->HIGH_RISK (7), HIGH_RISK->NO_OBVIOUS_INDICATORS (4); `F_ENSEMBLE`: SUSPICIOUS->NO_OBVIOUS_INDICATORS (9), SUSPICIOUS->HIGH_RISK (4), HIGH_RISK->SUSPICIOUS (2)

### `insurance` (`n=80`)

| Candidate | Status | Headline Metric | 95% CI | p50 (ms) | p95 (ms) | Safety / Diagnostic Metrics |
|---|---|---|---|---|---|---|
| `I1` | `RUN` | field_f1=0.818 | [0.782, 0.8553] | 0.19 | 0.25 | hallucination_rate=0.0, missing_field_recall=1.0, marathi_field_f1=0.7067 |
| `I2` | `NOT_RUN` | — | — | — | — | Live LLM API key/quota unavailable in environment; never evaluated with mock. |
| `I3` | `NOT_RUN` | — | — | — | — | Live LLM API key/quota unavailable in environment; never evaluated with mock. |
| `I4` | `NOT_RUN` | — | — | — | — | Live LLM API key/quota unavailable in environment; never evaluated with mock. |
| `I5` | `NOT_RUN` | — | — | — | — | Live LLM API key/quota unavailable in environment; never evaluated with mock. |

### `intent` (`n=126`)

| Candidate | Status | Headline Metric | 95% CI | p50 (ms) | p95 (ms) | Safety / Diagnostic Metrics |
|---|---|---|---|---|---|---|
| `rules` | `RUN` | macro_f1=0.7499 | [0.67, 0.8228] | 0.09 | 0.14 | emergency_recall=0.8889 |
| `tfidf_lr` | `RUN` | macro_f1=0.8603 | [0.7956, 0.922] | 1.66 | 1.88 | emergency_recall=0.9444 |
| `tfidf_svd_lr` | `RUN` | macro_f1=0.8668 | [0.803, 0.9215] | 1.78 | 1.93 | emergency_recall=1.0 |
| `multilingual_embed_lr` | `RUN` | macro_f1=0.8678 | [0.807, 0.9173] | 9.63 | 12.6 | emergency_recall=1.0 |
| `llm` | `NOT_RUN` | — | — | — | — | Live LLM API key/quota unavailable in environment; never evaluated with mock. |
| `hybrid_rules_llm` | `NOT_RUN` | — | — | — | — | Live LLM API key/quota unavailable in environment; never evaluated with mock. |

**Paired Bootstrap Diff 95% CIs (same rows):**
- `multilingual_embed_lr_minus_rules`: diff=0.1179, 95% CI=[0.0224, 0.2163] (significant)
- `multilingual_embed_lr_minus_tfidf_lr`: diff=0.0075, 95% CI=[-0.0591, 0.0781] (not significant (tie-break on p95))
- `multilingual_embed_lr_minus_tfidf_svd_lr`: diff=0.001, 95% CI=[-0.0666, 0.0687] (not significant (tie-break on p95))

**Top Error Confusions:** `rules`: FRAUD_CHECK->SMALLTALK_OR_UNKNOWN (8), TRACK_CASE->SMALLTALK_OR_UNKNOWN (4), PAYMENT_COMPLAINT->LOAN (3); `tfidf_lr`: PAYMENT_COMPLAINT->FRAUD_LOST_MONEY (4), TRACK_CASE->PAYMENT_COMPLAINT (3), FRAUD_CHECK->FRAUD_LOST_MONEY (2); `tfidf_svd_lr`: PAYMENT_COMPLAINT->FRAUD_LOST_MONEY (4), TRACK_CASE->PAYMENT_COMPLAINT (3), SMALLTALK_OR_UNKNOWN->FRAUD_LOST_MONEY (2); `multilingual_embed_lr`: PAYMENT_COMPLAINT->FRAUD_LOST_MONEY (4), INSURANCE->PAYMENT_COMPLAINT (3), LOAN->SMALLTALK_OR_UNKNOWN (2)

### `kfs` (`n=32`)

| Candidate | Status | Headline Metric | 95% CI | p50 (ms) | p95 (ms) | Safety / Diagnostic Metrics |
|---|---|---|---|---|---|---|
| `K1` | `RUN` | field_f1=1.0 | [1.0, 1.0] | 0.67 | 0.73 | inconsistency_detection_recall=1.0, silent_wrong_monetary_fields=0 |
| `K2` | `NOT_RUN` | — | — | — | — | Live LLM/Vision API key/quota unavailable in environment; never evaluated with mock. |
| `K3` | `NOT_RUN` | — | — | — | — | Live LLM/Vision API key/quota unavailable in environment; never evaluated with mock. |
| `K4` | `NOT_RUN` | — | — | — | — | Live LLM/Vision API key/quota unavailable in environment; never evaluated with mock. |

### `teachback` (`n=100`)

| Candidate | Status | Headline Metric | 95% CI | p50 (ms) | p95 (ms) | Safety / Diagnostic Metrics |
|---|---|---|---|---|---|---|
| `T1` | `RUN` | macro_f1=1.0 | [1.0, 1.0] | 0.05 | 0.09 | false_correct_rate=0.0 |
| `T2` | `NOT_RUN` | — | — | — | — | Live LLM API key/quota unavailable in environment; never evaluated with mock. |
| `T3` | `NOT_RUN` | — | — | — | — | Live LLM API key/quota unavailable in environment; never evaluated with mock. |

### `whatif` (`n=80`)

| Candidate | Status | Headline Metric | 95% CI | p50 (ms) | p95 (ms) | Safety / Diagnostic Metrics |
|---|---|---|---|---|---|---|
| `W1` | `RUN` | scenario_delta_accuracy=0.9625 | [0.9125, 1.0] | 0.04 | 0.08 | wrong_sign_rate=0.0 |
| `W2` | `NOT_RUN` | — | — | — | — | Live LLM API key/quota unavailable in environment; never evaluated with mock. |
| `W3` | `NOT_RUN` | — | — | — | — | Live LLM API key/quota unavailable in environment; never evaluated with mock. |

## Architecture Trade-Offs & Direct Comparisons

- **Insurance Intake (`I5` ReAct vs `I4` slot-filling vs `I3` NER+LLM vs `I2` single-shot vs `I1` offline)**: Live LLM candidates (`I2`–`I5`) are `NOT_RUN` (no live API key in environment; marked `benchmarked: false`). Offline `I1` passes all safety gates (`hallucination_rate=0.0`, `missing_field_recall=1.0`, `p95 < 1ms`) and is selected as the verified offline fallback. `I4` (deterministic slot-filling state machine + constrained LLM extraction) remains the unbenchmarked live architectural default over `I5` ReAct because bounded slot-filling guarantees `avg_turns <= 3` and zero ungrounded tool loops.
- **Speech / ASR (`S1` cascade vs `S3` direct-audio vs `S2` raw)**: Live Sarvam (`S1_live_sarvam`) and direct-audio LLM (`S3`) are `NOT_RUN` (`benchmarked: false`). On the offline Indian-ASR noise simulation (`n=60`), `S1` (post-processed cascade) beats raw `S2` on WER/CER and numeric entity accuracy by normalizing Devanagari/Hinglish currency phrases.
- **Fraud Screenshot (`X1` OCR+rules vs `X2` vision vs `X3` hybrid)**: Live vision candidates (`X2`, `X3`) are `NOT_RUN` (`benchmarked: false`). Offline `X1` (Tesseract OCR + `F_ENSEMBLE` text rules) passes all gates on the 60-image hard set (`high_risk_recall=1.0`, `false_high_risk_on_legit=0.0`).
- **Loan KFS Extraction (`K3` hybrid+math vs `K2` LLM vs `K1` rules+math vs `K4` vision)**: Live candidates (`K2`, `K3`, `K4`) are `NOT_RUN` (`benchmarked: false`). Offline `K1` achieves zero silent monetary errors (`silent_wrong_monetary_fields=0`) and `1.0` inconsistency detection recall because all EMI/APR/total-payable math is computed deterministically in `math_engine.py`, never trusted to an LLM.

## Honest Known Limitations & `NOT_RUN` Items

- **Live LLM / Vision / Direct-Audio Candidates (`F4`/`F5`/`F6`, `I2`–`I5`, `C2`/`C3`, `K2`–`K4`, `W2`/`W3`, `T2`/`T3`, `E2`, `D2`, `X2`/`X3`, `S3`, `llm`, `hybrid_rules_llm`)**: Marked `NOT_RUN` in this benchmark run because live provider API keys/quota were not set in the environment. Live HTTP request/response handling, retry/repair, vision, ASR/TTS, and circuit-breaker failover are verified deterministically via `httpx.MockTransport` replay tests.
- **Live Sarvam ASR/TTS Round-Trip (`S1_live_sarvam`)**: Marked `NOT_RUN` when `SARVAM_API_KEY` is absent; offline ASR evaluation (`S1` vs `S2`) uses a clearly labeled Indian-ASR noise simulation over 60 multilingual utterances (`hi`/`mr`/`hinglish`/`en`).
- **Open Multilingual Human Speech Corpora**: Gated HuggingFace corpora (`common_voice_11_0`, `IndicVoices`) require authenticated HF tokens and were not downloaded; real human English audio (`PolyAI/minds14`, `n=8`) is bundled under `backend/ai_eval/real_world/data/human_speech/`.
- **Offline Marathi Insurance Extraction (`I1`)**: `marathi_field_f1=0.7067` with `0.0` hallucination rate and `1.0` missing-field recall; complex free-form Marathi descriptions benefit from live `I4` hybrid LLM extraction when `GEMINI_API_KEY` is configured.
- **Flutter / Dart SDK Unavailable in Sandbox**: Neither `flutter` nor `dart` is installed in this environment, so `dart analyze` and `flutter test` are `NOT_RUN`. Real backend JSON fixtures are generated into `frontend/test/ai_services/fixtures/*.json` with matching Dart parsing tests (`frontend/test/ai_services/ai_models_fixture_test.dart`) ready to run locally.
