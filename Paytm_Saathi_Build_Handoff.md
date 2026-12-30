# Paytm Saathi — Build Handoff

**Recipient:** Paytm Build project · **Team:** Bit Logger (Dravvya Jain, Umar Shaikh, Alok Tiwari) · **Theme:** Cross-Cutting Plays

Use this handoff as the build brief. It includes the complete specification below, so no earlier chat is required.

## Decisions that supersede earlier drafts

- **All three journeys must work in the standalone demo:** loan explanation/what-if/teach-back, accident claim intake and tracking, and complaint/fraud guidance/ticketing/escalation. An early loan-only demo recommendation was superseded. The **first real partner pilot remains loan-only**.
- Deliver a mobile web app with a typed and push-to-talk path in Hindi, Marathi and Hinglish. Use real model interpretation of new inputs, not scripted-only responses. All partner data, acknowledgements, statuses, and escalations are explicitly simulated. No real Paytm, lender, insurer, fraud-reporting, payment, or support-system integration.
- The build is **not assumed to be greenfield**. Before editing, inspect the actual repo entry points, manifests, migrations, routes and tests. Keep usable code and screens. React + TypeScript, FastAPI and SQLite are suggested defaults only where the repo hasn't already made a workable choice. Report implemented vs. missing; don't claim that the roadmap is already shipped.

## Three owners, one contract

| Owner slot | Owns | Boundary |
|---|---|---|
| Platform + voice | App shell and routing, shared UI, API schema and DB migrations, shared speech/model adapters, seed/reset, integration checks | Owns changes to shared files; does not implement financing or case rules |
| Loans | Versioned KFS fixture, calculator, deterministically scored teach-back, written summary, loan UI/API and tests | No changes to shared case handling; co-tests claims and complaints after loan slice is green |
| Claims + complaints | One case lifecycle, mock insurer/support adapters, separate structured forms and model extraction, independent fraud guidance, status and escalation | Reuse the lifecycle, not the forms or partner-specific status semantics |

Assign people to slots as a team. Merge a thin skeleton first: three route placeholders, real API schemas, seed fixtures, and one mock adapter path. Define the shared transcript shape, error handling, and submission rules in one source of truth. A reviewed transcript enters the same journey as typed input. Draft writes are scoped to the active test user. An explicit confirmation and idempotency key are required to submit. A result is **Received** only after the simulator acknowledges it. Keep separate claim and complaint schemas; do not create a giant conditional form. Merge any needed common-contract changes through the platform owner before dependent PRs.

## Execution order and release gate

1. Audit the repo, agree on contracts and fixture IDs, then merge a minimal skeleton.
2. In parallel, ship the three **typed** slices; prove dates/amounts and case state survive a reload.
3. Add AI to interpret loan questions, extract claim facts, and categorize complaints. Code renders only verified amounts and dates. The fraud shortcut works if the model is down.
4. Add push-to-talk and editable transcript; voice denial, provider failures, or ambiguous input fall back to typing. Exercise each language on the presentation device.
5. Rehearse from a clean reset with unfamiliar input, a missing KFS term, a claim edit, duplicate Submit, a simulator timeout, and exactly one missed-deadline escalation. Show written summaries, receipts, and status where applicable. No fabricated disclosures, approvals, filings, or payment actions.

Cut GRPO, dashboards, savings nudges, and real integrations first if time gets tight. **Do not cut a journey.** Keep the offline research track and pilot outcomes separate from demo claims.

---

## Full product specification

> [!CALLOUT]
>
> **Build decision.** The standalone demo must run all three journeys end to end: loan comprehension, accident claim, and complaint/fraud. A rider can speak or type in Hindi, Marathi or Hinglish. Lender, insurer and support systems are simulators; the user-visible actions and state changes are real inside the demo. The first Paytm partner pilot tests **loan comprehension only**.

# 1. Product and market

**Paytm Saathi** helps delivery and ride-hailing workers with irregular payouts understand a loan, turn a spoken accident account into a claim draft, and track a complaint in language they use every day. A rider should leave each journey with a clear answer, a written record, or a reference they can follow up on. Success is understanding and follow-through, not increased borrowing.

**Team:** Bit Logger (Dravvya Jain, Umar Shaikh, Alok Tiwari). **Theme:** Cross-Cutting Plays. The [submission one-pager](https://chatgpt.com/library?file_id=libfile_d6b95edb5c7c8191bb635c99dbd4ed23&account_id=personal) sets the business case; this spec expands the working demo to cover all three journeys.

India’s Economic Survey estimates **12 million gig workers in FY25** and identifies income volatility as a barrier to credit. NITI Aayog’s **23.5 million by FY30** is a projection for the broader gig economy, not the product’s addressable market. The entry segment is adult delivery and ride-hailing workers offered partner loans who prefer Hindi, Marathi or Hinglish. **50,000–100,000 first sessions in 12–24 months** is a planning scenario (500,000 reachable riders × 10–20% starting a session), not a forecast; validate reach, eligible offers and adoption with the gig and lender partners. [Economic Survey 2025–26](https://www.indiabudget.gov.in/economicsurvey/doc/eschapter/echap12.pdf#page=24) · [NITI Aayog gig workforce report](https://www.niti.gov.in/sites/default/files/2022-06/25th_June_Final_Report_27062022.pdf#page=53)

**Why Paytm:** Saathi could sit beside the real offer and its Key Facts Statement (KFS), where the rider needs an explanation. Paytm’s app already distributes partner bank/NBFC offers as a digital lending app/service provider. A consented payout integration could improve budgeting scenarios later, but it is neither an existing entitlement nor a condition for the demo. Soundbox distribution is not a rider channel. [Paytm lending disclosure](https://paytm.com/loans-credit-cards/disclaimer/)

# 2. Scope by release

| Capability | Working demo | First Paytm pilot | Later partner release |
|---|---|---|---|
| Loan explanation, what-if, teach-back | Fictional KFS and cash inputs | Approved lender offers and calculation fixtures; manually entered cash scenario initially | Optional consented payout inputs, separately approved |
| Claim preparation and tracking | Synthetic accident, document placeholders, mock insurer acknowledgement and status | Not enrolled | Licensed insurer, reviewed submission, verified status and grievance route |
| Complaint and fraud handling | Urgent guidance, mock ticket, status and simulated escalation | No new live integration; link to approved existing help | Partner ticketing, escalation and handoff approval |
| Voice, typed chat and written record | All three modes of language and all three journeys; typed fallback | Approved processing and retention | Expand after measured language quality |
| Savings nudge | Optional labeled example; no release gate | Excluded | Rule-based and opt-in; no transfer or AI |
| Policy training | No dependency | Fixed evaluated policy; no participant data for training | Optional offline research and gated release |

**Forbidden everywhere:** Move money, initiate payments, ask for or retain credentials/PIN/OTP, accept a loan, change a repayment schedule, originate credit, decide an insurance claim, guarantee fraud recovery, or generate a regulatory filing. Do not use Paytm trade dress or imply affiliation in a public prototype without authorization. Demo banners and every generated claim/ticket receipt say **Simulation**.

# 3. Rider experience and acceptance criteria

## Shared shell
Offer three explicit entry tiles: **Understand a loan**, **Prepare an accident claim**, **Report or track an issue**. Show **Track my cases** for saved receipts. Voice uses push-to-talk, a visible mic indicator and editable transcript; typing remains available without permission. Keep monetary fields and dates visible as text even if read aloud. Show source labels beside loan values and last verified timestamps beside status. Drafts survive recoverable failures; use a synthetic persona and a demo reset. Do not retain live voice recordings by default in the demo; use test audio without real PII.

## Loan: understand before accepting
1. Start from a versioned fictional KFS, show lender name, principal, APR, fees, repayment schedule, total repayable, first due date, and late-charge/cooling-off terms where present. Link to the source disclosure. The summary is not a replacement for the KFS.
2. Answer “Agar iss hafte ₹1,200 kam kamaun, toh EMI bhar paunga?” Ask what cash would otherwise be available **by the due date**, after essentials, when missing or ambiguous. Display rider-confirmed inputs before calculating.
3. Fixture: ₹10,800 total scheduled repayment, four ₹2,700 instalments, first due **10 January 2027**. Cash available by first due date ₹3,400; lost payout ₹1,200; revised cash ₹2,200; shortfall **₹500**. The system explains the scenario, not whether the rider should borrow. Never infer a penalty, extension or missed-payment consequence from a cash shortfall.
4. Ask the rider to say or type both **total repayable** and **first due date**. Allow “das hazaar aath sau,” Devanagari digits, and date equivalents where unambiguous. If ASR is uncertain, show what it heard and ask for correction rather than marking it wrong. After evaluation, explain the missed field and retry. End with a summary showing confirmed terms, assumptions and the KFS link.

**Pass:** unseen phrasing can change the input and yield the correct new answer; missing terms say “not verified,” not ₹0; switching offers cannot leak the prior offer’s terms; first answer and coached retry are separate records.

## Accident: turn a story into a reviewable claim
1. Speak or write a fictional account. Extract incident date/time (or unknown), location, description, impacts reported by the rider, and any referenced evidence. Store field provenance as rider-reported text, not confirmed fact. Use a policy-specific document checklist supplied by the mock insurer.
2. Show a form with editable fields, missing items and placeholders for synthetic evidence. Don’t infer injury severity, fault, coverage, entitlement or eligibility. Resolve contradictory dates by asking rather than choosing. Let the rider save an incomplete draft.
3. Confirm the draft and explicitly submit to the **simulated insurer**. Show the mock acknowledgement, reference, submission timestamp and missing-item request. Allow adding the missing item in the simulator and show the resulting status. Acknowledged → more information requested → under review is sufficient; a claim outcome is not needed to demonstrate the flow.

**Pass:** a story is genuinely parsed into fields; edits persist; no reference appears until the simulator acknowledges; a repeated submit returns the same claim; a timeout shows pending confirmation, never falsely “received.”

## Complaint and fraud: urgent guidance, then a durable ticket
1. Classify a routine wrong charge, missed instalment, payment issue, or possible unauthorized transaction. Expose the fraud shortcut on entry; do not make urgent guidance wait for model confidence or an intake form.
2. For suspected financial fraud, display a pre-approved action card: contact the bank/payment provider through a verified channel immediately and report promptly via **1930 / the national cybercrime portal**. No PIN/OTP prompt, recovery promise, or assertion that a Saathi ticket files the official report. [RBI consumer guidance](https://rbi.org.in/commonperson/images/FAME202426022024.pdf#page=34) · [National Cyber Crime Reporting Portal](https://cybercrime.gov.in/webform/Crime_NodalGrivanceList.aspx)
3. Draft a typed case with category, user narrative, time, masked reference and desired resolution. Confirm, then submit to the **mock support queue**. Show its reference, timestamp, owner label, next step and status. Offer a controlled demo time jump so a configured missed response deadline creates one escalation event. Real timelines and destinations are partner rules, not universal countdowns.

**Pass:** urgent card can render if the model is down; ordinary complaint and fraud route differently; escalation is recorded once; offline/stale status says when it was last verified; nothing is sent outside the simulator.

## Demo journeys and handoffs

```mermaid
flowchart TD
    A["Choose a journey"] --> L["Loan: open fictional KFS"]
    A --> C["Claim: tell the accident story"]
    A --> T["Issue: classify complaint or suspected fraud"]
    L --> L2["Ask questions and run the cash scenario"] --> L3["Teach-back and written summary"]
    C --> C2["Extract fields, flag gaps, and review edits"] --> C3["Confirm submission to mock insurer"] --> C4["Mock acknowledgement and case status"]
    T --> F{"Suspected fraud?"}
    F -->|Yes| U["Show official reporting steps immediately"]
    F -->|No| T2["Draft and review ticket"]
    U --> T2
    T2 --> T3["Confirm submission to mock support"] --> T4["Mock receipt, status and escalation"]
```

# 4. Architecture and implementation contracts

```mermaid
flowchart LR
    A["Mobile web: voice / text"] --> B["Consent, ASR and transcript review"]
    B --> C["Journey controller"]
    C --> D["AI: intent, field drafts and explanations"]
    C --> E["Validation and action gates"]
    D --> E
    E --> F["Versioned KFS and deterministic tools"]
    E --> G["Mock insurer and support adapters"]
    F --> H["Verified response and written record"]
    G --> H
    E --> I["Redacted audit events"]
```

**Default stack:** React + TypeScript mobile-first client; FastAPI backend with typed request/response schemas; SQLite for synthetic demo state; approved Postgres deployment and partner SSO only when a real pilot is authorized. Keep UI, workflow, model, speech, and partner adapters separate. Use one explicit state machine per journey rather than autonomous multi-agent routing. A model call cannot submit anything. The server invokes a mock adapter only after a valid review/confirmation action. Keep credentials server-side. Target a normal Android Chrome browser over HTTPS and test a denied-mic path. A voice candidate is Sarvam Saaras ASR with code-mixed output and Bulbul TTS, for synthetic data first; choose only after verifying amounts, dates and partner processing approval. [Sarvam ASR](https://docs.sarvam.ai/api/api-guides-tutorials/models/saaras) · [Sarvam speech models](https://docs.sarvam.ai/api/getting-started/models)

## Minimal state and data
- **OfferVersion:** tenant, offer ID, version, issued/expiry times, currency, amount in integer paise, APR representation, itemized fees, instalment schedule, terms, source references and verification state. Missing is distinct from explicit zero. Server validates expiry, reconciliation and field ownership; don't substitute another record silently.
- **Session:** mode, language/script preference, journey, consent and collection purpose, offer version if pinned, current state and last safe response. **Scenario:** user-confirmed cash, lost payout, due date, recalculated cash, shortfall and input provenance. Preserve negative net cash as a deficit; do not imply it is cash available to pay.
- **Assessment:** offer version, raw answer only where approved, normalized date/amount, first-pass correctness, confirmation/edit flags, coached retry and one-week recall as separate events. Use locale-specific normalization, IST date semantics and transparent ambiguity rules.
- **ClaimDraft / TicketDraft:** owner, stage, editable field values and provenance, user-confirmed revision, mocked external reference, status/version and timestamp. **Event:** type, opaque object ID, policy/model/offer version, actor, outcome, correlation ID; minimize content. Use tenant and owner checks on every read/write. Do not put raw audio, credentials, documents or full financial text into analytics.
- **State rules:** loan `offer → explain → scenario → teach_back → summary` (scenario can be skipped); claim `draft → review → pending_ack → acknowledged → needs_info / under_review`; complaint `urgent_card if needed → draft → review → pending_ack → acknowledged → escalated / resolved`. Never manufacture a state that the partner adapter has not acknowledged.

## Service surface
| Endpoint | Contract |
|---|---|
| `POST /sessions`, `GET /offers/{id}` | Create chosen journey; return only authorized, versioned terms plus source IDs |
| `POST /sessions/{id}/transcript`, `POST /sessions/{id}/turn` | Return editable transcript, proposed intent/fields, and safe response; no external writes |
| `POST /sessions/{id}/simulate`, `POST /sessions/{id}/teach-back` | Validate confirmed inputs; return deterministic result or ambiguity reason |
| `POST /cases`, `PATCH /cases/{id}`, `POST /cases/{id}/submit` | Create/update scoped draft; require expected revision and idempotency key on submit |
| `GET /cases/{id}`, `GET /sessions/{id}/summary` | Return ownership-checked state, last verified time, source and written record |

**Response contract:** typed intents and proposed field/source keys from the model; final dates, amounts and required promises are inserted by the server after validation. Do not display unchecked model-generated money or dates. Allowlisted localized templates handle timeout, uncertain transcript, missing/expired/conflicting terms and urgent reporting. Treat uploaded text, lender PDFs and user transcripts as untrusted data. Keep partner status and SLA rules authoritative. Use read timeouts, bounded retries, no duplicate writes and recovery by refetching the current server state. For the demo, protected scenario controls advance the mock partner state; no customer or public user can set a live status.

# 5. Safety, data and integration gates

- **Lending:** Paytm and the regulated lender must approve the product surface, use of KFS fields, presentation and support ownership. RBI’s KFS framework includes standardized key terms, APR and the repayment schedule; compliance must map the current lender-specific directions before a partner launch. Keep the underlying disclosure available, use the lender’s confirmed cooling-off and charge terms, and never treat comprehension as legal consent. [RBI KFS circular](https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12663&Mode=) · [RBI digital lending directions](https://rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=12848)
- **Claims and complaints:** insurer approves required fields, document handling, coverage language and status mapping; complaints route to the relevant approved channel with separate responsibilities for loan, payments and insurance. Verify current escalation conditions with the responsible partner. Do not move accident records between partners or collect health/identity documents in the demo. [IRDAI grievance system](https://bimabharosa.irdai.gov.in/Home/AboutUs)
- **Privacy:** before any real rollout, agree data ownership, lawful processing and notices, purpose and collection limits, vendor terms and location of processing, retention/deletion, access/withdrawal handling, audit roles and incident response. DPDP Act and Rules have phased commencement; do not claim blanket compliance or use publication date as the effective date for every provision. No model vendor sees real records without approval. Treat voice recordings and transcripts as personal data when identifiable; do not assume de-identification just because an ID is hashed. [MeitY Act commencement notification](https://www.meity.gov.in/static/uploads/2025/11/c56ceae6c383460ca69577428d36828b.pdf#page=2) · [DPDP Rules](https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf#page=24)
- **Release controls:** no payment, banking or credential tools registered. Verify authentication and cross-tenant isolation server-side. Store secrets separately. Use synthetic logs and restricted access for demo controls; partner environment needs encryption, auditable scoped authorization, approved telemetry, incident runbook, tested deletion, and a way to turn off AI while leaving verified terms and support links available.

# 6. Engineering sequence and definition of done

1. **Freeze fixtures and contracts.** Create two verified fictional offers (one incomplete), two accident narratives with missing/conflicting fields, and a routine complaint plus unauthorized-payment case. Create a deterministic simulator for acknowledgements, retries and status changes. Check fixture arithmetic and source labels with tests.
2. **Ship typed journeys first.** Implement mobile shell, forms, case history, summary, state machines, calculator, scorer and validation. Wire all three to backend state; reload must preserve the confirmed state. Use no real partner credentials.
3. **Put AI in the work.** Connect paraphrase-aware loan questions and field source selection, claim extraction and missing-field prompts, and complaint categorization. Compare model outputs with the fixture schemas. Include unseen language variants and contradictory data so a scripted happy path cannot pass as a functional demo.
4. **Add speech and localization.** Test Hindi, Marathi and Hinglish across all three workflows. Check code mixing, accents, noise, ₹100 vs. ₹1,000, and date errors. Provide mic-off and network-down paths; offer user confirmation for extracted financial values and dates. Read back approved responses only.
5. **Verify demo and failovers.** Run browser journeys and 20+ acceptance cases across language/input modes; cover refusal to handle OTP, missing or expired terms, claim edits, retry after timeout, repeated submission, no cross-session leak, stale status, ambiguous amounts and dates, and escalation once. Run on the actual presentation device. Record timings (p50/p95 text/voice turnaround) and field error counts; don’t claim unmeasured SLA. Rehearse a clean reset and typed fallback.
6. **Prepare the partner pilot separately.** Bit Logger owns implementation, evaluation and operations plan. Request only de-identified KFS fixtures and verified calculation examples, approved data and evaluation access, a sandbox integration window, gig recruitment access, and approved incentives if needed. Obtain documented controls and partner sign-off before real data or a live offer enters the system.

**Demo exit gate:** All three paths work with live model interpretation on unfamiliar inputs and persist mock case state; every scripted acceptance case passes; no fabricated offer reference, charge, date, acknowledgement, payment or filing; demo can be rerun from a clean state. The loan workflow shows explain → simulate → teach-back; the claim shows narrative → edited form → status; the issue flow shows urgent guidance → ticket → missed-deadline escalation. Test one failure branch on stage if time permits.

# 7. Pilot protocol and decision rules

**45 days, about 300 riders**, randomized roughly 1:1: control sees standard KFS; treatment sees the same KFS plus Saathi. Randomize at rider level, lock assignment on return, and balance language and partner/offer mix where practical. Use the same unassisted assessment mode/options across arms, with no correct-answer hints. The product can coach during use, but the outcome assessment must be held separately; use a consistent delay and collect first answers before revealing corrections. Track one-week recall and participant drop-off independently.

**Primary outcome:** fraction of participants who independently state **both** the total scheduled repayment and the first due date. Pre-register how missing assessments count; proposed primary analysis counts them as not demonstrated, with a completer-only sensitivity analysis. Report absolute percentage-point lift and an uncertainty interval. Track completion by language, time to understand terms, material factual errors and urgent safety incidents. No subgroup or commercial conclusions from small samples. Do not optimize for acceptance or convert simulated accuracy into customer outcomes.

| Decision | Gate |
|---|---|
| Proceed | At least 80% correct in treatment **and** at least +25 percentage points vs control, with safety checks clear |
| Iterate | At least +10 pp but below the proceed thresholds |
| Stop | Less than +10 pp, or comparable take-up drops by at least 30% with no comprehension gain |

Define take-up before recruitment as completion of the comparable offer-review flow, not taking a loan. Agree the exact denominator and what counts as “no learning gain.” A material unsupported financial claim, privacy incident or unauthorized action pauses the affected flow pending review, irrespective of lift. Approve consented evaluation logs and publication policy before recruitment; no pilot audio or transcripts in training. Interview riders to test whether the demo assumptions reflect real questions and whether recall holds outside the first session.

## Pilot assignment and decision gate

```mermaid
flowchart TD
    R["45 days: about 300 consenting riders"] --> A{"Randomize by rider"}
    A --> C["Control: standard KFS"]
    A --> T["Treatment: same KFS plus Saathi"]
    C --> M["Same independent test: total repayment and first due date"]
    T --> M
    M --> W["One-week recall and drop-off checks"]
    M --> G{"Apply safety and stop rules first"}
    G -->|Safety incident| P["Pause and review"]
    G -->|Stop threshold met| S["Stop"]
    G -->|Proceed thresholds met| Y["Proceed"]
    G -->|Otherwise| I["Iterate"]
```

# 8. Offline research and open decisions

**Baseline first:** compare KFS-only, deterministic localized templates, and the grounded AI explainer on the same frozen offers, unseen permutations, transcripts and safety cases. Measure exact amount/date fidelity, omitted material conditions, graceful abstention, input correction, teach-back pass, latency and gaps across languages. Keep public claims tied to the metric measured.

**GRPO is a separate experiment.** Generate groups of alternative explanations from the same synthetic offer and rider profile; a separate simulator answers teach-back and code compares both terms against fixture truth. Reward correctness first, then clarity/conciseness; reject unsafe candidates regardless of reward. Hold out entire offer templates and rider profiles, probe for answer leakage and over-coaching, and have native speakers review output. Check real rider comprehension independently; simulator scores are not human comprehension. Promote only a version that improves on the grounded baseline and passes safety and human review; pin versions and keep rollback. No live learning, real pilot data, per-rider weights, or cross-lender data pooling for training. Publish per-language/offer clarity metrics only with consent/approval, minimum sample rules and uncertainty. [DeepSeekMath: GRPO](https://arxiv.org/abs/2402.03300) · [TRL GRPO trainer](https://huggingface.co/docs/trl/grpo_trainer)

**Open approvals:** exact lender and offer family; partner review of KFS mapping and the first-due-date source; approved speech/model processing region and retention; approved consent and incident/rollback policy; gig recruitment and sample mix; sandbox integration window and evaluation permissions. Insurer and support integrations remain later approvals. None blocks building the all-three synthetic demo.

**Next commit:** fixture schemas, calculator/scorer tests, the mock case adapter and the same mobile shell for all three journeys. No real partner connector is needed to prove the demo works.
