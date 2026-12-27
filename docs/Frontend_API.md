# Saathi frontend handoff

[HTTP inventory](Frontend_Routes.md) · [Machine-readable route index](frontend_routes.json)

Paths below follow /api/v1. Use VoiceApi.call from Flutter for authenticated requests. FastAPI exposes runtime schemas at /openapi.json and interactive docs at /docs. The source inventory covers declared application routes and omits framework documentation endpoints. Regenerate after route changes with python backend/export_frontend_routes.py. No app startup is required.

## Shared contracts

- POST /auth/demo with {} returns access_token, refresh_token, user_id and expires_at. Keep tokens in secure storage. POST /auth/renew with the refresh bearer and {} renews the same identity. Never silently create another owner on a 401.
- GET /users/me and GET /me/context supply profile data. PUT /me/context requires revision, confirmed, language and name. Omit days to keep history. An explicit days array replaces the whole series. POST /me/context/sample?language=hi initializes a new fictional profile.
- GET /cases lists saved records with route, id, revision, state and verified_at. GET /cases/{kind}/{id} supplies the detail projection. GET /cases/{kind}/{id}/decisions returns redacted event metadata. Use session, claim, ticket or loan. POST /demo/reset clears owner history. The separate /demo/persona routes represent a shared sample.
- Use en, hi, mr or hinglish. Insurance extraction uses en-IN, hi-IN, mr-IN or hinglish. Amounts ending in _paise are integers. Zero is a value. Null is unavailable. Dates use YYYY-MM-DD. Do not present synthetic results as official actions.
- GET /speech/config before recording uploads or playback. POST /speech/transcribe uses multipart file and language. Review transcript and uncertain before sending reviewed_voice. POST /speech/synthesize takes text and language and returns audio bytes. Live speech requires explicit consent and X-Allow-Paid. Keep it disabled for zero cost.

## Screen flows

### Loan

GET /offers → GET /offers/{offer_id}?version=... → POST /loans with request_id (UUID), offer_id, version, language. Reload GET /loans/{id}. POST /loans/{id} with action and latest revision. Follow the server state.

1. explain shows the pinned disclosure. GET /loans/{id}/context is optional during explain, review or scenario.
2. scenario takes text, source, current_balance_paise, balance_confirmed, planned_workdays, income_per_workday_paise, workday_expenses_paise, nonworkday_expenses_paise, other_income_paise, other_obligations_paise, excludes_target_emi and estimate_source. Forward use_history and profile_revision when applicable. Distinguish future assumptions from observed balance.
3. confirm with confirmed true calculates the reviewed changes. Keep alternatives separate.
4. teach_back → answer with text and confirmed true → retry answer or finish. Only submit recall when offered. Hide answers and coaching during assessment.

### Insurance

POST /claims/extract with text, language, source. Resume GET /sessions/{id}. Send POST /sessions/{id}/messages with text, source and expected_revision. Display reply, conflicts, missing_fields and deferred fields. GET /policies supplies available policy IDs.

POST /claims with policy_id, session_id, session_revision and reuse_session true. PATCH /claims/{id} with revision and changed fields. POST /claims/{id}/documents takes revision and document. POST /claims/{id}/submit takes revision, confirmed true and a stable key. Reuse the same key on pending_ack. POST /demo/advance with claim_id and revision only in the simulator. Display receipts only after acknowledgement.

### Fraud

Display offline emergency guidance first. POST /ai/fraud/analyze with text and language for the checker. POST /tickets takes request_id (UUID), text, language and resolution (investigate, correct, refund). GET /tickets/{id} reopens it. PATCH /tickets/{id} with revision and one of answer, skip true or replacement text. Use can_confirm. POST /tickets/{id} takes revision and action (guidance_seen, confirm, advance, resolve, accept, reopen). Confirm and accept require confirmed true. Retry pending acknowledgement on the same ID. A proposed resolution is not a refund.

## Coaching panel

POST /coaching/{kind}/{key} with the authenticated owner bearer.

~~~json
{"revision":2,"language":"hinglish","intent":"next","style":"plain"}
~~~

Intent is next, status or income. Styles are plain, short or step by step. The result contains revision, simulation, language, source, action, tool and data. Discard stale results. Optional shadow_action is diagnostic only.

|Tool|Data to render|
|---|---|
|get_verified_offer|total in paise, due, source, optional reviewed text|
|get_income_summary|last7 and last30 daily income in paise, expenses for 30 days, as_of and source|
|simulate_emi|text from the confirmed plan|
|get_claim_fields|text, missing and conflicts|
|get_ticket_question|text and remaining count|
|get_approved_guidance|title, urgent_steps, helpline, portal and safety_reminders|
|get_case_status|state and optional reference|

GET /coaching/{kind}/{key} is the earlier prose-only interface for loan, session and ticket. Flutter uses POST. No coaching response authorizes a write. On 409 refresh and review before retrying. On 410 reselect an offer. On 422 retain input and explain missing details. On 429 stop paid speech. On timeouts keep core actions available and refresh before repeating a write.

## Local adapter configuration

Keep SAATHI_POLICY_MODE=off for deterministic operation. Set shadow to observe proposals or assisted to allow bounded selection. Point SAATHI_QWEN_PATH to the local base, SAATHI_ACTION_PATH to the action adapter and SAATHI_PROSE_PATH to the prose adapter. Install training dependencies in the backend environment for optional CPU inference. Keep the training package alongside backend. No remote model downloads are initiated. SAATHI_REVIEWED_HASHES optionally approves additional text using SHA256(domain|language|task|text). The server always controls tool arguments, access and transitions. Free-form output must match an approved response or its reviewed hash. No trained weights are bundled.
