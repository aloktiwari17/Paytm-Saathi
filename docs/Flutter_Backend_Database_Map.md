# Flutter, API and database integration

The active workspace is `E:\\Projects\\Paytm_Build`. Flutter lives in
`frontend/`, FastAPI in `backend/`. The React review prototype is separate.
Flutter communicates with FastAPI over HTTP. Database access stays on the server.

## Request path

```text
Flutter screen / journey
  -> VoiceApi.call (Dio, bearer token, refresh on 401)
  -> /api/v1 FastAPI route
  -> validation, owner authorization, revision and state checks
  -> backend storage / SQLAlchemy
  -> SQLite
  -> JSON response -> Flutter state
```

Tokens are kept in Flutter secure storage. Preferences such as language and
theme use SharedPreferences. The server owns case transitions and durable
records. A demo identity is created through `POST /auth/demo` and renewed with
`POST /auth/renew`. A failed renewal must not silently replace the owner.

## Screen mapping

| Flutter source | API calls under /api/v1 | Data and persistence |
| --- | --- | --- |
| `features/home/dashboard.dart` | GET /cases, GET /me/dashboard, PUT /me/dashboard/plan | Case activity, profile, completed IST days, demo offer and reviewed plan. |
| `features/loan/loan_journey.dart` | GET /offers, POST /loans, GET/POST /loans/{id}, GET /loans/{id}/context | Versioned offer, loan session, reviewed scenarios and comprehension results. |
| `shared/journey.dart` insurance | POST /claims/extract, GET /sessions/{id}, POST /sessions/{id}/messages, POST /claims | Extraction sessions, missing fields, claim drafts. |
| `features/insurance/claim_screen.dart` | GET /cases/claim/{id}, PATCH /claims/{id}, POST /claims/{id}/documents, POST /claims/{id}/submit | Claim revisions, document checklist and simulated submission state. |
| `shared/journey.dart` fraud | POST /ai/fraud/analyze, POST /tickets, GET/PATCH/POST /tickets/{id} | Risk guidance, complaint details and ticket state transitions. |
| `features/cases/saved_cases.dart` | GET /cases, GET /cases/{kind}/{id} | Owner-scoped case list and detail routes. |
| `features/profile/rider_context.dart` | GET/PUT /me/context, POST /me/context/sample | Profile revision and optional daily income/expense history. |
| `shared/speech_controls.dart`, `shared/voice_api.dart` | GET /speech/config, POST /speech/transcribe, POST /speech/synthesize | Provider configuration and consent-gated speech. Paid requests require explicit opt-in. |
| `shared/case_coach.dart` | POST /coaching/{kind}/{key} | Contextual guidance for an existing case. |

See [Frontend_API.md](Frontend_API.md) for request fields and transition rules
and [Frontend_Routes.md](Frontend_Routes.md) for the route inventory. The
running server exposes `/docs` and `/openapi.json`.

## Storage

`backend/app/store.py` manages owner-scoped SQLite records and applies
`backend/migrations/` in order. Claim, session, ticket and loan endpoints
validate revisions before writes. Keep request IDs stable across retries.
`backend/app/database/session.py` configures the separate team SQLAlchemy
database using `TEAM_DATABASE_URL`. Keep it separate from `DATABASE_URL`.
SQLite files and credentials belong in local configuration and backups.
Never commit live database contents or API keys.

## Local connection

Start FastAPI from `backend/` using the installed Python environment and
`uvicorn app.main:app --host 127.0.0.1 --port 8000`. Configure secrets in
the local `backend/.env`. Keep AI and speech provider modes set to mock for
zero-cost development. Flutter defaults to `http://127.0.0.1:8000/api/v1`
on web and `http://10.0.2.2:8000/api/v1` on Android emulators.
`API_BASE_URL` can override the address using a Dart define.

## Verification scope

Local API checks returned HTTP 200 for health, demo authentication, cases,
offers, user context, speech configuration, typed insurance extraction and fraud
analysis. The backend was in mock AI and speech mode. Full device-level
submission, microphone, live provider and database persistence testing remain
separate verification steps. The EMI planner persists reviewed assumptions in emi_plans.


## Dashboard and assistant

GET /me/dashboard derives the owner from authentication. It returns profile, days, snapshot and plan.
Days are consecutive completed IST dates ending yesterday. Gaps disable longer chart windows.
Amounts in history and offer terms are paise. Planner inputs use whole rupees and a workday count.
PUT /me/dashboard/plan takes the snapshot fields plus balance, workdays, income, cost, bills and confirmed=true.
Migration 006 stores one plan per owner. A competing save or changed context returns 409.
Plans expire from view when the IST date, profile revision or simulated terms change.
No payment is initiated. The missed-work scenario reads the saved assumptions without changing them.
The assistant lists up to three recent cases from GET /cases. Opening a case uses its server route.
The bell is a session-local activity indicator refreshed with Home. Opt-in device delivery uses a separate FCM queue.
Claim files are stored encrypted in claim_files. The legacy placeholder endpoint remains available. No documents are forwarded to insurers. See [document and push setup](Documents_and_Push.md).
