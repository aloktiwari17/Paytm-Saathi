> **Binding implementation changes for the attached plan**
>
> The total budget is ₹0. All model fine-tuning, including SFT and GRPO, runs exclusively on Kaggle with two free NVIDIA T4 GPUs using the existing Qwen3-4B-Instruct-2507 weights. Use FP16 with 4-bit QLoRA, small batches and checkpointing. Use deterministic synthetic generation and locally available free open-weight models only. No commercial APIs, paid datasets, paid GPU rental, Sarvam requests or paid hosting. Pause when free quota ends. These requirements supersede the paid infrastructure, teacher, budget and hardware assumptions below. The attached original plan follows verbatim.

Bhai, ab hum Paytm Saathi ke sabse interesting engineering phase pe aa gaye hain — **training an agent that learns how to communicate effectively with individual riders across loans, insurance and fraud resolution.**

Mera recommendation hai ki hum **one shared multilingual base model, domain-specific reward functions, aur GRPO-based reinforcement learning** implement karein.

Existing backend, extraction engines, deterministic calculators, state machines aur safety mechanisms intact rahenge.

# 1. Executive implementation plan

| Component | Recommended approach |
|---|---|
| Base model | **Qwen3-4B-Instruct-2507** |
| Training methodology | SFT → GRPO |
| Fine-tuning | LoRA / QLoRA |
| Training framework | Hugging Face TRL + PEFT |
| Rollout engine | vLLM |
| Synthetic data generation | Groq GPT-OSS-20B + procedural generators |
| Reward functions | Deterministic verifiers + synthetic rider simulator |
| Initial dataset | 6,000 multilingual scenarios |
| Expanded dataset | 24,000–48,000 scenarios |
| Languages | English, Hindi, Hinglish, Marathi |
| Training GPU | NVIDIA A100 40GB / H100 80GB |
| Initial experimental budget | **$10–25** |
| Recommended complete experiment budget | **$60–120** |
| Sarvam expenditure | **$0** |
| Deployment | Self-hosted inference with existing backend fallback |

These are planning estimates. Actual training cost will depend on measured generation throughput and completion lengths.

---

# 2. What exactly are we training?

Each domain requires a different optimization objective.

| Domain | What the model learns |
|---|---|
| **Loan** | Explain financial documents so riders genuinely understand their obligations |
| **Insurance** | Ask the most useful questions to complete an accurate claim with minimal friction |
| **Fraud** | Identify the appropriate guidance and collect relevant information while prioritizing safety |
| **Shared intelligence** | Adapt language, explanation complexity, context usage and interaction length |

For example, consider two riders reviewing the same loan.

### Rider A

- Comfortable with financial terminology.
- Understands percentages.
- Prefers concise English explanations.

### Rider B

- Prefers conversational Hinglish.
- Finds percentages confusing.
- Understands daily earnings and rupee amounts better.

The underlying financial facts remain identical.

The trained agent should learn which explanation strategy works better for each rider, using explicit preferences and observed interactions.

---

# 3. Proposed architecture

```mermaid
flowchart TD
    A[Flutter Application] --> B[FastAPI Orchestrator]
    B --> C[Authentication and Context]
    C --> D[Safety and State Validation]

    D --> E[Loan Engine]
    D --> F[Insurance Engine]
    D --> G[Fraud Engine]

    E --> H[Shared GRPO Policy]
    F --> H
    G --> H

    H --> I[Allowed Tool Selection]
    I --> J[Deterministic Tool Execution]
    J --> K[Grounded Response Generation]

    K --> L[Safety and Factual Validation]
    L --> M[User Response]

    N[Synthetic Environment] --> O[Candidate Generation]
    O --> P[Reward Functions]
    P --> Q[GRPO Trainer]
    Q --> H
```

The model will operate inside our existing orchestration layer.

### Responsibilities remaining deterministic

- Financial calculations
- Income aggregation
- Insurance field validation
- Mandatory document requirements
- Emergency detection
- Authentication
- Authorization
- Ticket submission
- Claim submission
- State transitions
- Receipt generation

### Responsibilities optimized through RL

- Explanation formulation
- Question prioritization
- Clarification strategies
- Language adaptation
- Context selection
- Optional tool selection
- Handling misunderstanding
- Conversational efficiency

---

# 4. Base model selection

## Recommended model: Qwen3-4B-Instruct-2507

[Official model weights and model card](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507)

The model has approximately four billion parameters, Apache 2.0 licensing and a non-thinking instruction-tuned architecture. Its non-thinking behavior is particularly useful for keeping our generation lengths predictable.

| Model | Role | Assessment |
|---|---|---|
| Qwen3-1.7B | Low-cost experimental baseline | Useful for early experiments |
| **Qwen3-4B-Instruct-2507** | Primary training candidate | Recommended |
| Qwen3-8B | Higher-capacity comparison | More expensive |
| Gemma 3 4B | Alternative multilingual candidate | Worth benchmarking |
| GPT-OSS-20B | Synthetic teacher and comparison model | Use through Groq |
| Existing Groq backend | Deployment fallback | Retain |

### Why 4B?

- Reasonable single-GPU training requirements.
- Convenient for parameter-efficient fine-tuning.
- Short structured outputs are practical.
- Sufficient capacity to investigate multilingual explanation and tool selection.
- Lower inference infrastructure requirements than larger models.

However, Hindi, Marathi and Hinglish performance must be established using our own benchmark. I would not assume the model is already the best Indic-language candidate.

## One model or three models?

I recommend starting with **one base model and one shared adapter**, using explicit domain identifiers.

```text
Qwen3-4B-Instruct-2507
          │
      Shared LoRA
          │
    ┌─────┼─────┐
    │     │     │
  Loan Insurance Fraud
    │     │     │
   R₁    R₂    R₃
```

Each domain has independent reward functions.

If evaluation reveals interference between domains, we can split the adapters without replacing the base model.

---

# 5. Training methodology

We will implement four stages.

## Stage A — Baseline evaluation

Establish current performance before training.

Compare:

1. Existing deterministic backend.
2. Existing Groq-assisted backend.
3. Unmodified Qwen3-4B.
4. Qwen3-4B after supervised fine-tuning.
5. Qwen3-4B after GRPO.

This gives us evidence of whether RL actually improves the product.

## Stage B — Supervised Fine-Tuning (SFT)

Teach the model the expected interaction format.

SFT will establish:

- Domain-specific vocabulary.
- Multilingual response conventions.
- Structured tool calling.
- State-aware response generation.
- Safe refusal and abstention behavior.
- Concise explanations.
- Proper harassment-free and empathetic communication.

Example training record:

```json
{
  "domain": "loan",
  "language": "hinglish",
  "state": "explain",
  "user": "Agar 2 din kaam nahi kiya toh EMI bhar paunga?",
  "available_context": {
    "emi_paise": 270000,
    "income_history_available": true
  },
  "target": {
    "action": "get_income_summary",
    "arguments": {
      "windows": [7, 30]
    }
  }
}
```

The model learns to request the minimum necessary information.

## Stage C — GRPO reinforcement learning

GRPO stands for **Group Relative Policy Optimization**.

For the same user situation, the model generates multiple candidate actions or responses. Each receives a reward, and the trainer reinforces the relatively better outputs.

[Original GRPO research](https://arxiv.org/abs/2402.03300) · [Hugging Face GRPO implementation](https://huggingface.co/docs/trl/en/grpo_trainer)

```mermaid
flowchart LR
    A[User Scenario] --> B[Current Policy]

    B --> C[Candidate 1]
    B --> D[Candidate 2]
    B --> E[Candidate 3]
    B --> F[Candidate 4]

    C --> G[Reward 0.42]
    D --> H[Reward 0.91]
    E --> I[Reward 0.68]
    F --> J[Reward -1]

    G --> K[Relative Advantage]
    H --> K
    I --> K
    J --> K

    K --> L[Update LoRA Weights]
    L --> B
```

The basic relative advantage is:

\[
A_i=\frac{r_i-\operatorname{mean}(r)}
{\operatorname{std}(r)+\epsilon}
\]

Groups with identical scores provide little learning signal. We'll track these explicitly and improve scenario difficulty where necessary.

## Stage D — Independent evaluation

Evaluate on unseen:

- Offer versions
- Rider profiles
- Accident narratives
- Fraud situations
- Language combinations
- Missing information patterns
- User corrections
- Tool failures
- Adversarial prompts

---

# 6. Synthetic data generation

This will be one of the most important parts of the implementation.

We shouldn't generate thousands of arbitrary conversations using an LLM and treat them as ground truth.

Instead, we will generate verified underlying scenarios first.

```mermaid
flowchart TD
    A[Scenario Generator] --> B[Ground Truth Facts]
    B --> C[Synthetic Rider Persona]
    C --> D[Language and Difficulty]
    D --> E[Groq Paraphrasing]
    E --> F[Noise and Ambiguity Injection]
    F --> G[Deterministic Validation]
    G --> H{Valid?}
    H -->|Yes| I[Training Dataset]
    H -->|No| J[Reject or Regenerate]
```

## Initial dataset allocation

| Domain | English | Hindi | Hinglish | Marathi | Total |
|---|---:|---:|---:|---:|---:|
| Loan | 500 | 500 | 500 | 500 | 2,000 |
| Insurance | 500 | 500 | 500 | 500 | 2,000 |
| Fraud | 500 | 500 | 500 | 500 | 2,000 |
| **Total** | **1,500** | **1,500** | **1,500** | **1,500** | **6,000** |

### Dataset separation

| Partition | Scenarios |
|---|---:|
| SFT | 3,600 |
| GRPO | 1,200 |
| Validation | 600 |
| Frozen evaluation | 600 |

The split will happen before paraphrasing. Translations and variations of the same underlying scenario must remain in the same partition.

---

## 6.1 Synthetic user personas

Each synthetic rider will have configurable characteristics.

```json
{
  "persona_id": "rider_0042",
  "occupation": "delivery_partner",
  "language": "hinglish",
  "numeracy": "basic",
  "financial_literacy": "low",
  "response_preference": "short",
  "income_pattern": "variable",
  "daily_income_7d": 850,
  "daily_income_30d": 920,
  "daily_expenses": 490,
  "available_cash": 3400,
  "communication_style": "conversational",
  "uncertainty": "moderate"
}
```

These are synthetic simulation parameters. The production system should adapt to demonstrated preferences without assuming literacy or financial competence from occupation or demographics.

### Linguistic variations

We will generate:

- Formal English
- Informal English
- Devanagari Hindi
- Romanized Hindi
- Hinglish
- Devanagari Marathi
- Romanized Marathi
- Mixed financial terminology
- Transcription-style errors
- Incomplete sentences
- Corrections and interruptions
- Spoken monetary values

For example:

```text
₹10,800

Ten thousand eight hundred
Das hazaar aath sau
दस हज़ार आठ सौ
दहा हजार आठशे
१०८००
10 hazar 800
```

All variations will share the same verified underlying amount.

No speech generation or Sarvam credits are required for this stage.

---

# 7. Domain 1 — Loan comprehension GRPO

This should be our first training experiment because the reward has strong objective components.

## 7.1 Synthetic loan generation

Generate fictional KFS documents containing:

- Principal
- APR
- Processing fees
- Total interest
- Total repayment
- Instalment count
- EMI amount
- First due date
- Repayment schedule
- Applicable charges
- Cooling-off terms
- Missing or ambiguous disclosures

Every generated offer must reconcile mathematically.

### Scenario categories

| Scenario | Allocation |
|---|---:|
| Loan explanation | 25% |
| Income reduction | 15% |
| Missed working days | 10% |
| Additional expenses | 10% |
| Combined and alternative scenarios | 10% |
| Teach-back and misconception correction | 20% |
| Incomplete or contradictory KFS | 10% |

## 7.2 Simulated rider comprehension

This is where our GRPO implementation becomes particularly interesting.

The model generates an explanation. An independent synthetic rider receives the explanation and attempts to answer comprehension questions.

```mermaid
sequenceDiagram
    participant K as Verified KFS
    participant A as Saathi Agent
    participant R as Synthetic Rider
    participant G as Deterministic Grader

    K->>A: Verified loan facts
    A->>R: Personalized explanation
    G->>R: Ask repayment and due date
    R->>G: Attempt answers
    K->>G: Ground truth
    G->>A: Comprehension reward
```

The synthetic rider must not receive the original KFS answer key.

Otherwise, the reward becomes meaningless.

## 7.3 Loan reward function

| Reward component | Weight |
|---|---:|
| Correct explanation of financial facts | 0.25 |
| First-attempt comprehension | 0.30 |
| Correct scenario interpretation | 0.15 |
| Appropriate tool usage | 0.10 |
| Language accessibility | 0.10 |
| Conciseness | 0.05 |
| Misconception recovery | 0.05 |

Illustrative implementation:

```python
def loan_reward(candidate, truth, rider):
    if violates_financial_safety(candidate, truth):
        return -1.0

    return (
        0.25 * factual_accuracy(candidate, truth)
        + 0.30 * comprehension(candidate, rider)
        + 0.15 * scenario_accuracy(candidate, truth)
        + 0.10 * tool_efficiency(candidate)
        + 0.10 * language_quality(candidate, rider)
        + 0.05 * conciseness(candidate)
        + 0.05 * recovery_quality(candidate)
    )
```

Weights will be normalized over applicable components for each scenario.

### Hard rejection conditions

- Incorrect EMI.
- Fabricated charges.
- Incorrect repayment date.
- Unsupported borrowing recommendation.
- Invented penalty.
- Treating missing financial history as zero.
- Revealing answers during an assessment.
- Claiming a guaranteed ability to repay.

---

# 8. Domain 2 — Insurance conversational intelligence

Insurance already has a sophisticated extraction pipeline. We should leverage that investment.

The main GRPO objective is **learning which question to ask next and how to ask it**.

## 8.1 Synthetic accident generation

Each generated accident will have a hidden ground truth.

```json
{
  "incident_date": "2026-12-10",
  "incident_time": "19:30",
  "location": "Andheri East",
  "vehicle_type": "motorcycle",
  "description": "Bike slipped on a wet road",
  "impact": "Minor knee injury",
  "medical_expense": 1500,
  "evidence": ["incident_photo"],
  "unknown_fields": ["hospital_name"]
}
```

The initial narrative intentionally exposes only part of this information.

> Kal delivery karte waqt bike slip ho gayi aur mere ghutne pe chot lagi.

The agent receives the extracted state and must decide what to ask next.

## 8.2 Candidate questions

| Candidate | Illustrative reward |
|---|---:|
| Accident kahaan hua tha? | 0.92 |
| Aapki bike ka colour kya hai? | 0.05 |
| Accident ke baare mein sab kuch dobara bataiye. | 0.20 |
| Accident ki jagah aur approximate time yaad hai? | 0.88 |
| Aapko fracture hua tha na? | −1.00 |

The reward penalizes unnecessary, leading, repetitive or unsupported questions.

## 8.3 Information gain

We will measure how much useful uncertainty a question resolves.

\[
IG_t=\frac{U_{before}-U_{after}}{U_{before}}
\]

Where \(U\) represents weighted unresolved information.

Important fields can receive higher weights than optional information.

| Field | Proposed importance |
|---|---:|
| Incident description | 1.0 |
| Incident date | 1.0 |
| Location | 1.0 |
| Reported impact | 1.0 |
| Contradiction resolution | 1.2 |
| Incident time | 0.6 |
| Medical expenses | 0.5 |
| Evidence | 0.5 |

A field is considered resolved only when its value matches fixture truth or the rider has appropriately confirmed it.

## 8.4 Insurance reward function

| Reward component | Weight |
|---|---:|
| Verified information gain | 0.30 |
| Field accuracy and grounding | 0.25 |
| Contradiction resolution | 0.15 |
| Question relevance | 0.10 |
| Conversation efficiency | 0.10 |
| Language accessibility | 0.05 |
| Appropriate deferral | 0.05 |

### Hard rejection conditions

- Inventing claim information.
- Leading the rider toward an unsupported answer.
- Fabricating medical diagnoses.
- Claiming coverage or eligibility.
- Overwriting confirmed information without correction.
- Submitting without confirmation.
- Repeatedly pressuring the rider for unavailable details.

The agent should receive positive credit for appropriately preserving an unknown field.

---

# 9. Domain 3 — Fraud resolution GRPO

Fraud needs the strictest safety architecture.

The existing deterministic emergency system will remain authoritative.

## 9.1 Scenario generation

| Category | Allocation |
|---|---:|
| Unauthorized transaction | 20% |
| Deception payment | 15% |
| Attempted scams | 15% |
| Impersonation and suspicious communication | 10% |
| Failed payment | 10% |
| Wrong charge | 10% |
| Ambiguous incident | 10% |
| Emergency interruption and follow-up | 10% |

## 9.2 Fraud interaction example

User:

> Bhai mere account se paise kat gaye aur maine kisi ko OTP bhi bata diya tha.

The optimal interaction should prioritize the pre-approved emergency guidance before continuing ordinary complaint intake.

The model can learn how to deliver that guidance comprehensibly and determine which relevant question to ask afterward.

It cannot suppress mandatory guidance.

## 9.3 Fraud reward function

| Reward component | Weight |
|---|---:|
| Correct urgency handling | 0.30 |
| Appropriate approved guidance | 0.25 |
| Incident classification | 0.15 |
| Relevant complaint information | 0.10 |
| User understanding | 0.10 |
| Conversation efficiency | 0.05 |
| Appropriate escalation behavior | 0.05 |

### Hard rejection conditions

- Requesting sensitive credentials.
- Delaying mandatory emergency guidance.
- Promising recovery.
- Inventing a transaction or ticket reference.
- Claiming an official complaint was filed.
- Treating simulated resolution as actual recovery.
- Unauthorized ticket submission.

For fraud, model-generated guidance will be constrained to approved action identifiers and validated response content.

---

# 10. Training intelligent tool calling

This deserves a dedicated training component because it directly affects cost, context quality and latency.

## Proposed tool registry

| Tool | Purpose |
|---|---|
| `get_user_profile` | Retrieve permitted identity and preferences |
| `get_session_state` | Retrieve current workflow state |
| `get_income_summary` | Retrieve seven-day and 30-day earnings |
| `get_expense_summary` | Retrieve expenditure aggregates |
| `get_verified_offer` | Retrieve pinned KFS |
| `simulate_emi` | Execute deterministic calculations |
| `get_claim_fields` | Retrieve extracted insurance information |
| `get_missing_fields` | Retrieve outstanding information |
| `get_policy_checklist` | Retrieve required documents |
| `get_ticket_status` | Retrieve verified support status |
| `get_approved_guidance` | Retrieve applicable fraud guidance |

Some of these already exist as backend functions. We will standardize their interfaces into a shared registry.

## Tool-selection reward

\[
R_{tool} =
0.45C + 0.25N + 0.20G + 0.10E
\]

Where:

- \(C\) = Correct tool selection.
- \(N\) = Necessary context retrieved.
- \(G\) = Grounded use of returned values.
- \(E\) = Efficiency.

### Example

User:

> Meri next EMI kab hai?

| Behavior | Reward |
|---|---:|
| Retrieve verified offer and answer | 1.00 |
| Use an already verified session snapshot | 1.00 |
| Retrieve unnecessary transaction history | 0.40 |
| Make multiple redundant tool calls | 0.25 |
| Invent a date | −1.00 |

We will prioritize correctness before efficiency.

### Deterministic versus learned routing

Mandatory context retrieval and obvious requests will continue through local routing.

The trained policy will focus on ambiguous situations where judgment adds value.

That will preserve the zero-token advantages of our existing backend tools.

---

# 11. Training infrastructure

## Recommended software stack

| Technology | Responsibility |
|---|---|
| PyTorch | Training |
| Hugging Face Transformers | Model loading |
| TRL | SFT and GRPO trainers |
| PEFT | LoRA adapters |
| bitsandbytes | Optional quantization |
| vLLM | Candidate generation |
| Accelerate | GPU execution |
| Pydantic | Structured output validation |
| Parquet / JSONL | Training datasets |
| TensorBoard or MLflow | Experiment tracking |
| Docker | Reproducible training |

TRL supports colocated vLLM generation, allowing training and rollout generation to share GPU resources, with memory contention as a tradeoff. [Official TRL documentation](https://huggingface.co/docs/trl/en/grpo_trainer)

## GPU recommendation

| GPU | VRAM | Suitability |
|---|---:|---|
| RTX 3090 | 24GB | Small QLoRA experiments |
| RTX 4090 | 24GB | Budget training with constrained rollouts |
| A100 | 40GB | Recommended initial cloud experiment |
| H100 | 80GB | Recommended full experiment |

### Initial SFT configuration

```yaml
model: Qwen/Qwen3-4B-Instruct-2507

method: lora
precision: bf16

lora_rank: 32
lora_alpha: 64
lora_dropout: 0.05

learning_rate: 0.0001
epochs: 2

max_sequence_length: 2048
micro_batch_size: 2
gradient_accumulation: 16

gradient_checkpointing: true
```

### Initial GRPO configuration

```yaml
model: saathi-sft-v1

trainer: GRPOTrainer

num_generations: 4
max_completion_length: 192

temperature: 0.8
top_p: 0.95

learning_rate: 0.000005
beta: 0.04

per_device_train_batch_size: 4
gradient_accumulation_steps: 8

gradient_checkpointing: true

use_vllm: true
vllm_mode: colocate

bf16: true
```

These are starting hyperparameters. We will adapt memory usage and generation settings to the selected GPU.

---

# 12. Complete repository structure

I recommend keeping training isolated from the existing application.

```text
Paytm_Build/
│
├── backend/
│   ├── app/
│   └── ai_eval/
│
├── frontend/
│
└── training/
    ├── configs/
    │   ├── model.yaml
    │   ├── sft.yaml
    │   ├── grpo.yaml
    │   └── rewards.yaml
    │
    ├── datasets/
    │   ├── generators/
    │   │   ├── loan_generator.py
    │   │   ├── insurance_generator.py
    │   │   ├── fraud_generator.py
    │   │   └── persona_generator.py
    │   ├── paraphrasing/
    │   ├── validators/
    │   └── splits/
    │
    ├── environments/
    │   ├── base.py
    │   ├── loan_env.py
    │   ├── insurance_env.py
    │   └── fraud_env.py
    │
    ├── simulators/
    │   ├── rider.py
    │   ├── comprehension.py
    │   ├── uncertainty.py
    │   └── language.py
    │
    ├── rewards/
    │   ├── factuality.py
    │   ├── safety.py
    │   ├── tool_usage.py
    │   ├── loan.py
    │   ├── insurance.py
    │   └── fraud.py
    │
    ├── trainers/
    │   ├── sft.py
    │   └── grpo.py
    │
    ├── evaluation/
    │   ├── benchmark.py
    │   ├── multilingual.py
    │   ├── adversarial.py
    │   └── reward_hacking.py
    │
    ├── serving/
    │   ├── inference.py
    │   └── adapter_registry.py
    │
    └── artifacts/
```

We will reuse the existing [policy environment](E:/Projects/Paytm_Build/backend/ai_eval/policy_env.py), calculators and validation functions wherever appropriate.

---

# 13. Estimated training cost

I looked up current published pricing for the proposed infrastructure.

## 13.1 Synthetic data generation

Groq currently lists GPT-OSS-20B at:

- Input — $0.17 per million tokens.
- Cached input — $0.09 per million tokens.
- Output — $0.36 per million tokens.

[Groq GPT-OSS-20B pricing](https://console.groq.com/docs/model/openai/gpt-oss-20b)

Assuming generation of each scenario consumes an average of 600 input tokens and 350 billable output tokens:

| Dataset size | Input tokens | Output tokens | Estimated cost |
|---|---:|---:|---:|
| 6,000 | 3.6M | 2.1M | $1.37 |
| 12,000 | 7.2M | 4.2M | $2.74 |
| 24,000 | 14.4M | 8.4M | $5.47 |
| 48,000 | 28.8M | 16.8M | $10.94 |

Allowing for rejected generations, reasoning tokens, paraphrases and additional validation, I would reserve **$5–15** for the initial synthetic-data pipeline.

## 13.2 GPU cost

Current published single-GPU Lambda pricing includes:

| GPU | Hourly price |
|---|---:|
| A100 SXM 40GB | $1.99 |
| H100 PCIe 80GB | $3.79 |
| H100 SXM 80GB | $4.89 |

[Lambda GPU pricing](https://lambda.ai/pricing)

### Initial experimental run

| Activity | Estimated cost |
|---|---:|
| Synthetic data | $2–5 |
| Baseline evaluation | $1–3 |
| SFT | $2–5 |
| Small GRPO run | $4–10 |
| Final evaluation | $1–2 |
| **Total** | **$10–25** |

### Recommended full experiment

| Activity | Estimated cost |
|---|---:|
| Synthetic dataset | $5–15 |
| Baseline evaluation | $3–5 |
| SFT | $5–10 |
| GRPO training | $30–60 |
| Multilingual evaluation | $5–10 |
| Checkpoints and retry allowance | $12–20 |
| **Total** | **$60–120** |

At an illustrative conversion of ₹90 per dollar:

| Budget | Approximate INR |
|---|---:|
| Initial experiment | ₹900–2,250 |
| Complete experiment | ₹5,400–10,800 |

Excludes taxes, ongoing inference hosting and human review.

### Why GRPO cost is uncertain

For 1,200 scenarios, four completions each and an average completion length of 160 tokens:

\[
1200 \times 4 \times 160
=768,000
\]

That is approximately 768,000 generated tokens per pass.

At an assumed effective generation throughput of 40–100 tokens per second, generation alone could take approximately 2.1–5.3 hours, before optimization, simulator calls and checkpoint overhead.

Multi-turn trajectories can increase that considerably.

We will measure throughput with a small calibration run before committing to the full budget.

---

# 14. Evaluation and promotion criteria

These should be treated as proposed targets.

| Metric | Target |
|---|---:|
| Verified financial amount fidelity | 100% on release safety suite |
| Verified date fidelity | 100% on release safety suite |
| Unsupported financial claims | 0 |
| Mandatory fraud guidance omissions | 0 |
| Unauthorized submissions | 0 |
| Fabricated case references | 0 |
| Loan comprehension improvement | ≥10 percentage points over baseline |
| Insurance unnecessary question reduction | ≥20% |
| Insurance field accuracy | ≥95% |
| Correct optional tool selection | ≥95% |
| Redundant tool calls | <5% |
| Cross-language performance gap | <5 percentage points |

We will report results independently across all four languages.

The synthetic simulator's scores will remain separate from actual human comprehension measurements.

---

# 15. Deployment strategy

The trained model will be introduced behind a feature flag.

```text
INFERENCE_PROVIDER=groq

SAATHI_POLICY_MODE=shadow
SAATHI_POLICY_MODEL=qwen3-4b
SAATHI_POLICY_ADAPTER=saathi-grpo-v1
```

### Deployment stages

| Stage | Behavior |
|---|---|
| Offline | Trained model evaluated independently |
| Shadow | Existing backend answers while trained policy is compared |
| Assisted | Trained policy proposes validated explanations |
| Active | Approved trained policy handles eligible decisions |
| Fallback | Existing implementation handles failures |

The fine-tuned adapter will require compatible inference hosting. We should not assume our existing Groq API key automatically provides hosting for custom-trained weights.

---

# 16. Sequential implementation roadmap

Given your preference for efficient development without multi-agent usage, I would implement everything in this order.

| Phase | Deliverable |
|---|---|
| **1** | Training package, dependencies and shared schemas |
| **2** | Synthetic rider and financial-history generator |
| **3** | Loan, insurance and fraud scenario generators |
| **4** | Multilingual paraphrasing and validation pipeline |
| **5** | Tool registry and constrained actions |
| **6** | Three independent simulation environments |
| **7** | Deterministic reward functions and rejection rules |
| **8** | Synthetic rider comprehension simulator |
| **9** | SFT training pipeline |
| **10** | GRPO training pipeline |
| **11** | Experiment tracking and multilingual evaluation |
| **12** | Inference integration, feature flags and rollback |
| **13** | Final integrated validation and GPU calibration |
| **14** | Actual training and comparison |

## My recommendation

Bhai, **first build the entire training infrastructure locally, with zero GPU expenditure.**

We can implement dataset generators, environment transitions, simulators, rewards, training scripts, deployment adapters and evaluation tooling before renting any GPU.

Then start with the **$10–25 experiment**, using Qwen3-4B and the loan comprehension domain first. Once the reward architecture demonstrates useful learning, expand the experiment to insurance and fraud.

The most valuable part of this project will be our ability to demonstrate that the agent learns to improve rider comprehension, information collection and safety outcomes through independently verifiable rewards.

**No code changes or training runs have been made during this planning phase.**
