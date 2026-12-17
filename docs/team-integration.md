# Team Integration Guide (Bit Logger)

## Ownership Matrix (Conflict-Free Parallel Work)

| Developer | Frontend Ownership | Backend Ownership | Tests |
| :--- | :--- | :--- | :--- |
| **Dev 1 (Loan)** | `frontend/lib/features/loan/` | `backend/app/loan/` | `backend/tests/test_loan.py`, `frontend/test/loan/` |
| **Dev 2 (Insurance)** | `frontend/lib/features/insurance/` | `backend/app/insurance/` | `backend/tests/test_insurance.py`, `frontend/test/insurance/` |
| **Dev 3 — Alok (Fraud + Foundation)** | `frontend/lib/{app,core,shared,l10n}/`, `features/{onboarding,home,cases,fraud,profile}/` | `backend/app/{core,database,services,cases,fraud}/` | `backend/tests/test_{health,cases,fraud}.py`, `frontend/test/` |

## Rules to Prevent Merge Conflicts
1. **Shared Foundation Freeze:** Do not modify `frontend/lib/core/`, `frontend/lib/shared/`, or `backend/app/database/base.py` without a quick team review.
2. **Router Integration:** Placeholder routes (`/loan`, `/insurance`, `/suraksha/*`, `/cases/:id`, `/emergency`) are already registered in `frontend/lib/app/router.dart`. Replace the placeholder screen widget in your feature folder without altering sibling routes.
3. **Backend Routers:** Register your module router in `backend/app/main.py` using a single `app.include_router(..., prefix=settings.api_v1_prefix)` line.
4. **No Codegen:** Riverpod providers and JSON models are written cleanly without `build_runner` to avoid `.g.dart` / `.freezed.dart` conflicts.
