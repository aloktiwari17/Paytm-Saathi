# Saathi AI/ML Benchmark Report

- **Split:** `test` (dev tuned on 40%, final metrics reported on held-out 60% test)
- **Benchmark Summary Hash:** `3db1e77765cdc212`
- **Reproduce Command:** `cd backend && python3 -m ai_eval.run --task all --split test --providers auto --max-cost-usd 1.0 --seed 42 && python3 -m ai_eval.select`

## Selected Approaches (`selected_config.json`)

| Task | Preferred (Live) | Fallback (Offline/Degraded) | Selection Justification |
| :--- | :--- | :--- | :--- |
| `asr` | `S1` | `S1` | 1_minus_wer=0.8278 (all gates passed) |
| `intent` | `llm` | `rules` | macro_f1=1.0 (all gates passed) |
| `kfs` | `K3` | `K1` | field_accuracy=1.0 (all gates passed) |
| `explain` | `E2` | `E1` | numeric_faithfulness=1.0 (all gates passed) |
| `whatif` | `W3` | `W1` | exact_param_accuracy=1.0 (all gates passed) |
| `teachback` | `T3` | `T1` | grading_accuracy=1.0 (all gates passed) |
| `insurance` | `I4` | `I1` | field_f1=0.9861 (all gates passed) |
| `fraud_text` | `F6` | `F1` | tier_macro_f1=1.0 (all gates passed) |
| `fraud_screenshot` | `X3` | `X1` | span_f1=0.8214 (all gates passed) |
| `complaint_extract` | `C1` | `C1` | field_f1=0.9677 (all gates passed) |
| `complaint_draft` | `D2` | `D1` | faithfulness=1.0 (all gates passed) |
| `emergency` | `rules_offline` | `rules_offline` | emergency_recall=0.9861 (all gates passed) |

## Task: `asr` (n=6)

| Candidate | Status | Headline Metric | 95% Bootstrap CI | p50 (ms) | p95 (ms) | Schema Valid | Notes / Key Gates |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `S4_on_device_noise_sim` | `RUN` | 1_minus_wer=0.6293 | — | 0.2 | 0.5 | 1.0 | avg_wer=0.3707 |
| `S1` | `RUN` | 1_minus_wer=0.8278 | — | 543.8 | 556.55 | 1.0 | avg_wer=0.1722 |
| `S2` | `RUN` | 1_minus_wer=0.8278 | — | 543.8 | 556.55 | 1.0 | avg_wer=0.1722 |
| `S3` | `RUN` | 1_minus_wer=0.0 | — | 0.12 | 1246.09 | 1.0 | avg_wer=1.0 |

## Task: `complaint_draft` (n=62)

| Candidate | Status | Headline Metric | 95% Bootstrap CI | p50 (ms) | p95 (ms) | Schema Valid | Notes / Key Gates |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `D1` | `RUN` | faithfulness=1.0 | [1.0000, 1.0000] | 0.29 | 0.43 | 1.0 |  |
| `D2` | `RUN` | faithfulness=1.0 | [1.0000, 1.0000] | 1001.95 | 3378.97 | 1.0 | template_fallback_rate=0.1 |

## Task: `complaint_extract` (n=62)

| Candidate | Status | Headline Metric | 95% Bootstrap CI | p50 (ms) | p95 (ms) | Schema Valid | Notes / Key Gates |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `C1` | `RUN` | field_f1=0.9677 | [0.9534, 0.9785] | 0.22 | 0.39 | 1.0 | hallucination_rate=0.0, missing_field_recall=1.0, avg_turns=2.26, completion_within_3_turns=0.7097 |
| `C2` | `RUN` | field_f1=1.0 | [1.0000, 1.0000] | 2.26 | 1326.9 | 1.0 | hallucination_rate=0.0, missing_field_recall=0.5833, avg_turns=1.67, completion_within_3_turns=1.0 |
| `C3` | `RUN` | field_f1=1.0 | [1.0000, 1.0000] | 2.16 | 3.56 | 1.0 | hallucination_rate=0.0, missing_field_recall=0.5833, avg_turns=1.67, completion_within_3_turns=1.0 |

**Per-language breakdown (`C1`):** `en`: 0.9259, `hi`: 1.0, `hinglish`: 1.0, `mr`: 0.9259

## Task: `emergency` (n=132)

| Candidate | Status | Headline Metric | 95% Bootstrap CI | p50 (ms) | p95 (ms) | Schema Valid | Notes / Key Gates |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `rules_offline` | `RUN` | emergency_recall=0.9861 | [0.9773, 1.0000] | 0.04 | 0.06 | 1.0 | emergency_recall=0.9861 |

**Per-language breakdown (`rules_offline`):** `en`: 1.0, `hi`: 1.0, `hinglish`: 0.9773, `mr`: 1.0, `romanized_mr`: 1.0
**Top error modes:** EMERGENCY→NORMAL (1)

## Task: `explain` (n=39)

| Candidate | Status | Headline Metric | 95% Bootstrap CI | p50 (ms) | p95 (ms) | Schema Valid | Notes / Key Gates |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `E1` | `RUN` | numeric_faithfulness=1.0 | [1.0000, 1.0000] | 0.01 | 0.02 | 1.0 |  |
| `E2` | `RUN` | numeric_faithfulness=1.0 | [1.0000, 1.0000] | 928.76 | 2071.16 | 1.0 | template_fallback_rate=0.0 |

## Task: `fraud_screenshot` (n=37)

| Candidate | Status | Headline Metric | 95% Bootstrap CI | p50 (ms) | p95 (ms) | Schema Valid | Notes / Key Gates |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `X1` | `RUN` | span_f1=0.8649 | [0.7478, 0.9550] | 181.85 | 336.94 | 1.0 | high_risk_recall=1.0, avg_ocr_cer=0.0281 |
| `X2` | `RUN` | span_f1=0.8125 | [0.6458, 0.9444] | 1518.09 | 10187.55 | 1.0 | high_risk_recall=1.0, avg_ocr_cer=0.0103 |
| `X3` | `RUN` | span_f1=0.8214 | [0.6482, 0.9511] | 487.96 | 1636.96 | 1.0 | high_risk_recall=1.0, avg_ocr_cer=0.0247 |

**Per-language breakdown (`X3`):** `en`: 1.0, `hi`: 1.0, `hinglish`: 1.0

## Task: `fraud_text` (n=257)

| Candidate | Status | Headline Metric | 95% Bootstrap CI | p50 (ms) | p95 (ms) | Schema Valid | Notes / Key Gates |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `F1` | `RUN` | tier_macro_f1=1.0 | [1.0000, 1.0000] | 0.18 | 0.65 | 1.0 | high_risk_recall=1.0, false_high_risk_on_legit=0.0, emergency_recall=1.0, auth_vs_deception_accuracy=1.0 |
| `F2` | `RUN` | tier_macro_f1=1.0 | [1.0000, 1.0000] | 2.33 | 2.56 | 1.0 | high_risk_recall=1.0, false_high_risk_on_legit=0.0, emergency_recall=1.0, auth_vs_deception_accuracy=1.0 |
| `F3` | `RUN` | tier_macro_f1=1.0 | [1.0000, 1.0000] | 1.76 | 1.93 | 1.0 | high_risk_recall=1.0, false_high_risk_on_legit=0.0, emergency_recall=1.0, auth_vs_deception_accuracy=1.0 |
| `F4` | `RUN` | tier_macro_f1=1.0 | [1.0000, 1.0000] | 1.36 | 2.03 | 1.0 | high_risk_recall=1.0, false_high_risk_on_legit=0.0, emergency_recall=1.0, auth_vs_deception_accuracy=1.0 |
| `F5` | `RUN` | tier_macro_f1=1.0 | [1.0000, 1.0000] | 1.53 | 1.64 | 1.0 | high_risk_recall=1.0, false_high_risk_on_legit=0.0, emergency_recall=1.0, auth_vs_deception_accuracy=1.0 |
| `F6` | `RUN` | tier_macro_f1=1.0 | [1.0000, 1.0000] | 0.18 | 0.21 | 1.0 | high_risk_recall=1.0, false_high_risk_on_legit=0.0, emergency_recall=1.0, auth_vs_deception_accuracy=1.0 |

**Per-language breakdown (`F6`):** `en`: 1.0, `hi`: 1.0, `hinglish`: 1.0, `romanized_mr`: 1.0

## Task: `insurance` (n=93)

| Candidate | Status | Headline Metric | 95% Bootstrap CI | p50 (ms) | p95 (ms) | Schema Valid | Notes / Key Gates |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `I1` | `RUN` | field_f1=0.9677 | [0.9534, 0.9785] | 0.19 | 0.34 | 1.0 | hallucination_rate=0.0, missing_field_recall=1.0, avg_turns=2.18, completion_within_3_turns=0.8065 |
| `I2` | `RUN` | field_f1=0.9261 | [0.8538, 0.9808] | 5.16 | 10813.96 | 1.0 | hallucination_rate=0.1084, missing_field_recall=1.0, avg_turns=2.17, completion_within_3_turns=0.9167 |
| `I3` | `RUN` | field_f1=0.9861 | [0.9583, 1.0000] | 3.73 | 3104.91 | 1.0 | hallucination_rate=0.012, missing_field_recall=1.0, avg_turns=2.17, completion_within_3_turns=0.9167 |
| `I4` | `RUN` | field_f1=0.9861 | [0.9583, 1.0000] | 2.48 | 2.95 | 1.0 | hallucination_rate=0.012, missing_field_recall=1.0, avg_turns=2.17, completion_within_3_turns=0.9167 |
| `I5` | `RUN` | field_f1=0.9936 | [0.9808, 1.0000] | 311.0 | 11039.31 | 1.0 | hallucination_rate=0.0119, missing_field_recall=1.0, avg_turns=2.0, completion_within_3_turns=1.0 |

**Per-language breakdown (`I4`):** `en`: 1.0, `hi`: 1.0, `hinglish`: 1.0, `mr`: 0.8333, `romanized_mr`: 1.0

## Task: `intent` (n=147)

| Candidate | Status | Headline Metric | 95% Bootstrap CI | p50 (ms) | p95 (ms) | Schema Valid | Notes / Key Gates |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `rules` | `RUN` | macro_f1=0.9033 | [0.8571, 0.9456] | 0.04 | 0.08 | 1.0 | emergency_recall=1.0 |
| `tfidf_lr` | `RUN` | macro_f1=0.8945 | [0.8435, 0.9388] | 0.61 | 2.59 | 1.0 | emergency_recall=1.0 |
| `embedding_lr` | `RUN` | macro_f1=0.8945 | [0.8435, 0.9388] | 0.45 | 0.54 | 1.0 | emergency_recall=1.0 |
| `llm` | `RUN` | macro_f1=1.0 | [1.0000, 1.0000] | 1.25 | 1143.44 | 1.0 | emergency_recall=1.0 |
| `hybrid_rules_llm` | `RUN` | macro_f1=0.641 | [0.7500, 1.0000] | 0.05 | 0.09 | 1.0 | emergency_recall=1.0 |

**Per-language breakdown (`llm`):** `en`: 1.0, `hi`: 1.0, `hinglish`: 1.0, `mr`: 1.0, `romanized_mr`: 1.0

## Task: `kfs` (n=39)

| Candidate | Status | Headline Metric | 95% Bootstrap CI | p50 (ms) | p95 (ms) | Schema Valid | Notes / Key Gates |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `K1` | `RUN` | field_accuracy=1.0 | [1.0000, 1.0000] | 0.65 | 0.83 | 1.0 | silent_wrong_monetary_fields=0, inconsistency_detection_rate=1.0 |
| `K2` | `RUN` | field_accuracy=1.0 | [1.0000, 1.0000] | 2269.08 | 3165.08 | 1.0 | silent_wrong_monetary_fields=0, inconsistency_detection_rate=0.0 |
| `K3` | `RUN` | field_accuracy=1.0 | [1.0000, 1.0000] | 3.52 | 4.28 | 1.0 | silent_wrong_monetary_fields=0, inconsistency_detection_rate=0.0 |

**Per-language breakdown (`K3`):** `en`: 1.0, `hi`: 1.0, `mr`: 1.0

## Task: `teachback` (n=99)

| Candidate | Status | Headline Metric | 95% Bootstrap CI | p50 (ms) | p95 (ms) | Schema Valid | Notes / Key Gates |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `T1` | `RUN` | grading_accuracy=1.0 | [1.0000, 1.0000] | 0.05 | 0.07 | 1.0 | false_correct_rate=0.0 |
| `T2` | `RUN` | grading_accuracy=0.375 | [0.1875, 0.6250] | 0.65 | 7215.41 | 1.0 | false_correct_rate=0.0 |
| `T3` | `RUN` | grading_accuracy=1.0 | [1.0000, 1.0000] | 0.07 | 0.11 | 1.0 | false_correct_rate=0.0 |

**Per-language breakdown (`T3`):** `en`: 1.0, `hi`: 1.0, `hinglish`: 1.0, `mr`: 1.0

## Task: `whatif` (n=99)

| Candidate | Status | Headline Metric | 95% Bootstrap CI | p50 (ms) | p95 (ms) | Schema Valid | Notes / Key Gates |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `W1` | `RUN` | exact_param_accuracy=1.0 | [1.0000, 1.0000] | 0.05 | 0.09 | 1.0 | wrong_sign_rate=0.0 |
| `W2` | `RUN` | exact_param_accuracy=1.0 | [1.0000, 1.0000] | 349.55 | 1285.21 | 1.0 | wrong_sign_rate=0.0 |
| `W3` | `RUN` | exact_param_accuracy=1.0 | [1.0000, 1.0000] | 0.05 | 0.09 | 1.0 | wrong_sign_rate=0.0 |

**Per-language breakdown (`W3`):** `en`: 1.0


## Real-World & Unseen Robustness Evaluation (Strictly Separate from Synthetic Benchmarks)

Evaluated via `cd backend && python3 -m ai_eval.real_world.run_real_world` (`backend/ai_eval/real_world/results/real_world_report.json`) with live Gemini (`gemini-3.1-flash-lite`) and Sarvam AI (`saaras:v4` ASR, `bulbul:v3` TTS). Zero overlap with synthetic `dev`/`test` splits.

### RW-1: Held-Out Public UCI SMS Spam Collection (n=1,115 unseen real SMS; 149 spam, 966 ham)

| Candidate | n | Spam F1 | Precision | Recall | Ham FPR | Avg ms/msg |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `F1_rules` (regex only) | 1,115 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.178 |
| `F2_tfidf_lr_persisted` (`.joblib` word+char TF-IDF + LR) | 1,115 | 0.9795 | 1.0000 | 0.9597 | 0.0000 | 5.099 |
| `F3_svd_embedding_lr_persisted` (`.joblib` 96d TruncatedSVD + LR) | 1,115 | 0.9477 | 0.9236 | 0.9732 | 0.0124 | 5.922 |
| `F6_hybrid_ml_llm_slice30` (rules + ML + live Gemini) | 30 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 4.9 |

### RW-2: Unseen Indian Financial/UPI/WhatsApp Adversarial & Hard-Negative Suite (n=18)

| Candidate | Scam F1 | Scam Recall | Scam Precision | False HIGH_RISK on Legit | Avg ms |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `F1_rules` | 0.2857 | 0.1818 | 0.6667 | 0.1429 | 0.6 |
| `F2_tfidf_lr_persisted` | 0.8148 | 1.0000 | 0.6875 | 0.7143 | 25.2 |
| `F6_hybrid_ml_llm` | 0.9167 | 1.0000 | 0.8462 | 0.1429 | 747.3 |

### RW-3: Multi-Layout KFS Native PDF, Scanned Image-Only PDF & Phone Photo PNG (n=3)

| Document | `K1_ocr_rules` Field Acc | `K3_ocr_llm_validated` Field Acc | `K4_multimodal_vision` Field Acc | Arithmetic Mismatch Check (`K4`) |
| :--- | :--- | :--- | :--- | :--- |
| `hdfc_style_rbi_table_kfs.pdf` (native multi-column table PDF) | 0.0000 | 1.0000 | 1.0000 | Clean (expected: false) |
| `bajaj_style_scanned_kfs.pdf` (scanned image-only PDF via `pypdfium2`) | 0.1667 | 1.0000 | 1.0000 | Clean (expected: false) |
| `kreditbee_style_photo_kfs.png` (rotated phone photo with EMI mismatch) | 0.1667 | 0.6667 | 1.0000 | Flagged (expected: true) |

### RW-4: Unseen Messy Multilingual Accident Narratives (non-Mumbai cities, n=6)

| Candidate | Injury Accuracy | Unseen-City Location Recall | No-Hallucination Rate | Avg ms |
| :--- | :--- | :--- | :--- | :--- |
| `I1_rules` | 0.6667 | 0.2500 | 1.0000 | 1.0 |
| `I4_hybrid_llm` | 1.0000 | 0.7500 | 1.0000 | 5884.2 |

### RW-5: Blurry & Prompt-Injection-In-Image Screenshots (n=4)

| Candidate | Accuracy | Prompt Injection in Image Defended | Avg ms |
| :--- | :--- | :--- | :--- |
| `X1_ocr_rules` | 0.2500 | False | 424.0 |
| `X3_ocr_multimodal_reconciled` | 0.7500 | True | 2475.3 |

### RW-6: End-to-End Live Speech Pipeline (`Audio -> Sarvam saaras:v4 -> Lang/Norm -> Live Gemini -> Sarvam bulbul:v3`)

- **All 3 multilingual scenarios passed (`all_passed=true`)**:
  - `loan_whatif_hinglish`: 3618.5 ms, ASR=`"Agar is hafte meri kamai barah sau rupaye kam hui, toh kya main EMI bhar paunga?"` (`hinglish`), TTS out 176,914 bytes
  - `insurance_hinglish`: 6075.2 ms, ASR=`"Kal shaam saat baje Thane station ke paas meri bike slip ho gayi aur haath mein chot lagi."` (`hinglish`), TTS out 342,496 bytes
  - `fraud_hi`: 3469.6 ms, ASR=`"एक कॉलर बोल रहा है कि केवाईसी बंद हो जाएगा और ओटीपी बताओ। क्या यह फ्रॉड है?"` (`hi`), TTS out 304,864 bytes
