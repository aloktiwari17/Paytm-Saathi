# Saathi unified API

Start the [shared server](../README.md) once for insurance, loan and fraud.
See the [OCR comparison](evaluation/ocr.md) for screenshot and KFS upload setup.

Use fictional stories and evidence only. Label screens and receipts **Simulation**.
The insurer is simulated. Local extraction runs without a provider.
Reviewed messages and claim drafts persist in local SQLite.

## Credit controls and extraction

Set `mode` on POST /api/v1/sessions or POST /api/v1/claims/extract.
Each session retains its mode. The claim interview and insurance speech routes require an explicit
`X-Allow-Paid: true` header on the individual request. Keep the demo on localhost.
The header prevents accidental use and does not enforce a server-wide quota.
The separate `/api/v1/ai/*` compatibility routes use the team provider settings
from `.env.team` and default to mock mode. They do not use this header.

| Mode | Behavior |
|---|---|
| `resolver` (default) | Adaptive interview with contextual incident location resolution. |
| `pretrained` | Adds offline location candidates from [language-specific models](evaluation/locations.md). |
| `adaptive` | Confidence routing, local CRF place tagging, deterministic checks and a bounded interview. With opt-in, at most one Groq extraction and one question selection per turn. |
| `field_hybrid` | Previous field-specific extraction with optional Groq assistance. |
| `ner` | Multilingual local rules extract spans. No paid calls even with the header. |
| `hybrid` | Local rules first. If required fields are missing, Groq can propose gaps once. Conflicts go to review. Without permission or during an outage, keep local results. |
| `llm` | One Groq request per message with permission. Without it the endpoint returns 403. |

Groq reads `GROQ_API_KEY` and optional `GROQ_MODEL` from backend/.env.
Sarvam handles voice only. The speech routes also require the opt-in header.
For each turn inspect `provider_calls`, `routing_reason`, and `provenance`.
Always show the rider the proposed values before submission. The model has
one tool for reporting spans and cannot submit or advance claims.

### Guided interview

Install the updated requirements before starting the server. The adaptive
controller classifies field evidence as missing, conflicting, medium or high.
These labels are routing heuristics, not calibrated probabilities. The
local CRF uses a minimum token marginal of 0.80 for candidate locations.
It learns from small synthetic templates on first use, without network access.
It is not a general-purpose Indian-language model.

Inspect `confidence`, `routed_fields`, `tools_used` and `provider_calls` per turn.
The controller selects permitted actions based on validated observations.
Groq can propose verbatim spans or select one pending field and a question
style. Local templates render the question. No model can submit a claim.
When a field is skipped or deferred, the client can show the manual editor.
Existing sessions keep their original mode.

Use `python compare_text.py --holdout` to replay the final 16 examples,
or `--unseen` for the 24 development examples. Append `--groq` only for
paid cache misses. Comparisons score the first extraction without the
question selector. No speech API is called.

Start with POST /api/v1/sessions and a language. Send each rider answer to
POST /api/v1/sessions/{id}/messages as JSON with a text field. To use Groq,
send X-Allow-Paid: true on that request. Voice is separate. After each answer
the controller validates spans, checks for conflicts, and chooses one action.

- `ask_user` displays `reply` for `next_field` and waits for another answer.
- `manual_edit` offers draft saving and editing when outstanding questions
  were skipped or unanswered twice. A later answer can still resolve a field.
- `review` shows the rider the extracted fields. Create a draft with the session
  ID after the interview. Existing drafts are independent snapshots, so use
  PATCH for subsequent edits. Submission always requires separate confirmation.

The four required fields are date, location, description and impact. Optional
fields can be supplied directly. GET the session after reload to resume.
For the four-engine text comparison run `python compare_text.py` with the
cached proposals or append `--groq` to allow cache misses. Sarvam is blocked.

Run `python evaluate.py` in the activated environment for offline NER only.
For the final comparison only, `python evaluate.py --modes ner hybrid llm --allow-paid --max-calls 24`
permits at most 24 Groq attempts across 12 synthetic cases. A smaller cap can
stop a run early. Incomplete runs receive no ranking. Ranking prioritizes field
F1, then fewer unsupported fields by rate, fewer calls and lower p95 latency.
This measures field extraction on text, not speech recognition.

## Run locally

From `backend` in PowerShell with Python 3.13, run the following commands.
Skip virtual environment creation if it already exists.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
python setup_env.py
.\.venv\Scripts\python.exe -m uvicorn app.main:app
```

Setup generates a missing JWT secret and moves a single Sarvam key from the
Flutter root environment if present. Keep `SARVAM_API_KEY` in `backend/.env`
only. Restart after changing settings. The manual claim flow works without a key.
The database migrates on startup. Run tests with `.\.venv\Scripts\python.exe -m pytest -q`.

Open [Swagger](http://localhost:8000/docs). For Flutter web on the same computer,
set the public `API_BASE_URL=http://localhost:8000` and append `/api/v1` once.
All paths below use that prefix. Send JSON except for microphone input.
Use fixed-length request bodies for POST and PATCH. The server requires
`Content-Length`. Local Flutter HTTP origins on localhost or 127.0.0.1 are
allowed. For another browser origin, set `CLIENT_ORIGINS` to a comma-separated
list of exact origins before startup.

## Start or resume

Check `GET /health` first. Its `sarvam_configured` flag only indicates that
a key is present. Call `POST /auth/demo` with an empty JSON object. Save the returned `access_token` and
send `Authorization: Bearer <access_token>` on subsequent calls. Reuse it across
reloads. Each login creates a different demo rider. Tokens expire after 24 hours.
`GET /users/me` identifies the rider. `POST /demo/reset` clears that rider's
sessions, claims and audit history while keeping their token usable.

## Capture the story

1. For voice, send `POST /speech/transcribe` as multipart with `file` (e.g.
   `audio/webm` or `audio/wav`, ≤30 seconds, ≤4 MiB) and `language` (`unknown`,
   `hi-IN`, `mr-IN` or `en-IN`). Display `transcript` for editing. Use typing if
   permission is denied or speech fails.
2. Call `POST /sessions` with `{"language":"hinglish"}`. Other session languages
   are `hi-IN`, `mr-IN` and `en-IN`. Save the response `id`.
3. Send `POST /sessions/{id}/messages` with
   `{"text":"Kal Andheri mein bike slip hui.","source":"reviewed_voice"}`.
   Use `typed` for keyboard input. Display `reply` and collect follow-ups,
   resolving `conflicts` and `missing_fields`. Show `fields` and `provenance`
   for review. Resume via `GET /sessions/{id}`.
4. To combine steps 2 and 3, use `POST /claims/extract` with
   `{"language":"en-IN","text":"My bike slipped in Andheri yesterday."}`.
   This returns a session. To create a draft, explicitly call `POST /claims`.

For playback, `POST /speech/synthesize` accepts
`{"language":"en-IN","text":"Please check the incident date."}` and returns
`audio/wav` bytes. Use reviewed text only.

## Draft, confirm and track

Choose a policy from `GET /policies` or inspect `GET /policies/{policy_id}`.
Create an incomplete draft with `POST /claims` and
`{"policy_id":"rider-accident","session_id":"<session id>"}`. Supplied fields
override session values. For a manual demo, send this body without a session.

```json
{
  "policy_id": "rider-accident",
  "fields": {
    "incident_date": "2025-01-01",
    "location": "Andheri East",
    "description": "My bike slipped on a wet road.",
    "impact": "I scraped my knee."
  }
}
```

The four fields above are required for submission. Optional strings include
`incident_time` (HH:MM in IST), `medical_expense` (rupees, e.g. `"3500.50"`),
`hospital_name`, `vehicle_type`, `activity` and `evidence`.

Use the returned claim `id` below. Always replace sample revisions with the
latest server value. A single action can advance the revision more than once.

| Request | Flutter behavior |
| --- | --- |
| `GET /claims` or `GET /claims/{id}` | Restore history or one claim. |
| `PATCH /claims/{id}` | In draft, send `{"revision":1,"fields":{"location":"Andheri West"}}`. An empty string clears a field. |
| `GET /claims/{id}/review` | Display fields and gaps. Enable confirmation when `ready` is true. Missing evidence can follow later. |
| `POST /claims/{id}/submit` | After explicit confirmation send `{"revision":2,"confirmed":true}` with an `Idempotency-Key` header. Persist a unique key per attempt before sending. |
| `GET /claims/{id}/receipt` | Show the simulation reference only after acknowledgement. Earlier calls return 409. |
| `POST /demo/advance` | Send `{"claim_id":"<claim id>"}` after acknowledgement. Missing evidence produces `needs_info`. Complete evidence produces `under_review`. |
| `GET /claims/{id}/checklist` | Read policy-specific placeholder IDs and attachment state. |
| `POST /claims/{id}/documents` | In `draft` or `needs_info`, send `{"revision":5,"document":"incident_photo"}`. Repeat for `medical_bill` if requested. The final outstanding item in `needs_info` starts review automatically. |
| `GET /claims/{id}/status` and `GET /claims/{id}/timeline` | Render current state, `last_verified_at` and events. Under review is the last demo stage. |

## Recovery

- Add `"timeout":true` to the first submit to simulate HTTP 202 and
  `pending_ack`. Keep the reference blank. After a timeout, reload the claim.
  If still pending, retry with the **same key** and `timeout:false`.
- On 409 refresh the claim or session and review changes. On 422 correct the
  input. On 401 the demo session is invalid or expired.
- On HTTP 503 (`fallback: "manual"`), preserve input and offer manual draft entry.
  When offline, label cached status with its last verification time.
