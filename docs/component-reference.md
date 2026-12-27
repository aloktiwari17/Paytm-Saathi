# Component reference and proposed behavior

[R1–R12 source register](design-inspiration.md) · [Control call sites](ui-audit/controls.md) · [Search inventory](ui-audit/inventory.html)

## Home composition

On a phone, read down in this order. Keep the same reading order for assistive technology on desktop.

1. Brand, language, notifications and profile. Greeting with Ask Saathi immediately accessible.
2. EMI due date, amount and persistent privacy button. Separate the saved projection with an explicit “Estimated after EMI” caption. Show one action, Plan my EMI or Edit plan.
3. Explain loan, File or Resume claim, Check a message and Report fraud. Use two columns when four labels cannot fit.
4. Earnings and costs with period picker, chart and selected-day detail. Show a history entry point when insufficient data exists.
5. Recent cases and View all. Keep a retry scoped to failed content.

On wide screens retain one payment summary. Place cash flow in the broad column and assistant plus recent activity in the narrower column when both fit. At high text scale collapse before labels clip. R1, R3 and R10 support the hierarchy.

## Controls and states

| Existing code | Reference | Proposed control contract |
|---|---|---|
| [Shell navigation](../frontend/lib/app/dashboard_shell.dart#L146) | R11 | Selected icon and label share a low-tint background. Announce selected destination. Keep 5 stable slots and safe-area inset. Test Fraud help in Marathi. |
| [Popup menus, bell and orb](../frontend/lib/app/dashboard_shell.dart#L204) | R5, R6 | Align hit boxes independently of art size. Name bell “My cases, new activity” only for unseen updates. Keep language selection checked. Give the orb a static idle state under reduced motion. |
| [EMI card](../frontend/lib/features/home/dashboard.dart#L276) | R1 | Label and due date above amount. Move eye to this persistent region. Keep forecast on its own line. Use words for gap or remaining, hide both amount and derived amount when masked. |
| [Service InkWells](../frontend/lib/features/home/dashboard.dart#L448) | R3 | One tappable region per icon and label. No nested arrow button. Preserve draft destination, wrapping and semantic action name. |
| [Chart controls](../frontend/lib/features/home/cash_flow.dart#L119) | R2, R8 | Keep the 7/14/30-day dropdown and eligibility rules. Show chosen period in text. Clear selected day on period or visibility change. Name the privacy toggle by next action. |
| [Plot gestures](../frontend/lib/features/home/cash_flow.dart#L257) | R2, R9 | Draw a vertical guide and distinct point markers for both series. Display date plus two values below. Support previous/next day using keyboard and semantics. Hidden mode removes plot values from accessibility output. |
| [Planner inputs](../frontend/lib/features/home/planner.dart#L146) | R2 | Label, editable value and unit, then track. Numeric input retains exact amounts. Drag changes use existing steps. Focus and error remain visible with keyboard up. |
| [Planner ActionChips](../frontend/lib/features/home/planner.dart#L100) | R2, R3 | Use “Set expenses to ₹1,200”. Label history actions as applying both daily figures. Announce new values and allow immediate correction. |
| [Planner footer](../frontend/lib/features/home/planner.dart#L163) | R1, R9 | Left Cancel or Edit, right Review plan or Save plan. Stack at larger text. Keep busy width stable. A failed save must retain editable values. |
| [Loan inputs](../frontend/lib/features/loan/loan_journey.dart#L92) | R1, R7 | Use visible labels and scoped help. Keep both confirmation checkboxes independent. A change to current cash invalidates its confirmation. Keep the terms expander and transcript check. |
| [Loan comparison](../frontend/lib/features/loan/loan_journey.dart#L326) | R1, R8 | Separate dated confirmed balance, scenario amounts and result. Put missed earnings in a comparison note outside the subtraction rows. No animated counting of confirmed money. |
| [My cases filters](../frontend/lib/features/cases/saved_cases.dart#L128) | R4, R12 | ChoiceChips wrap. Selected state uses icon or outline plus fill. Each record shows type, reference, status text and updated time. Show filter-specific empty state and clear-filter action. |
| [Claim fields](../frontend/lib/features/insurance/claim_screen.dart#L118) | R5 | Use field label, value and edit affordance only while editable. Distinguish missing, supplied and locked. Keep pending acknowledgment visually distinct from submission success. |
| [Evidence controls](../frontend/lib/features/insurance/evidence_tile.dart#L149) | R5, R11 | File-type icon, filename, state and named actions. Show upload vs replace accurately. Preserve download, delete confirmation and canceled picker behavior. |
| [Fraud menu](../frontend/lib/features/fraud/suraksha_shell_screen.dart) and [emergency](../frontend/lib/shared/journey.dart#L687) | R5 for rows only | Keep urgent help first and legible offline. No carousel or disclosure gate. Preserve selectable contacts. Distinguish message checking from reporting. |
| [Ticket actions](../frontend/lib/shared/journey.dart#L342) | R4, R7 | Timeline with state and time, separate proposal card, explicit accept/reopen labels. Keep safety acknowledgment and simulated timeout distinct. |
| [Speech controls](../frontend/lib/shared/speech_controls.dart) | R2, R6 | Idle mic → permission if required → active timer and Stop → processing → editable transcript. Pending recording offers discard. Preserve typed fallback and reachable Stop. Listen uses a distinct speaker symbol. |
| [Case coach](../frontend/lib/shared/case_coach.dart) | R7 | Group answer, listen and allowed follow-ups in a quiet panel. Retain restrictions by case type. Separate coach output from text awaiting confirmation. |
| [Profile](../frontend/lib/features/profile/profile_shell_screen.dart) and [push switch](../frontend/lib/shared/push.dart#L193) | R5, R2 | Separate navigation rows from inline switches. Show why unavailable. Keep permission denial recoverable. Isolate demo reset with confirmation and explicit outcome. |
| [Shared button](../frontend/lib/shared/widgets/saathi_button.dart) and [card](../frontend/lib/shared/widgets/saathi_card.dart) | R1, R2 | Normalize filled, inverse, outlined, text and emergency variants. Derive spinner from foreground. Static cards have no pressed state. Tappable cards have one focus stop. |

## Planner precision specification

| Field | Existing slider range and increment | Extra check |
|---|---|---|
| Set aside today | ₹0–10,000 by ₹10 | Label as a planning input. Never overwrite the loan snapshot. |
| Workdays | 0–available days by 1, cap 365 | At zero days show a fixed zero and the reason. |
| Earnings per workday | ₹0–3,000 by ₹10 | Preserve exact rounded averages such as ₹1,237. |
| Cost per workday | ₹0–3,000 by ₹10 | Allow costs above earnings and show the resulting gap. |
| Other expenses | ₹0–10,000 by ₹10 | If ₹375 is present, the shortcut yields ₹1,200. Do not label it “Add”. |

Treat the numeric value as authoritative. Show an inline range error for invalid data. Never silently replace stored values with slider bounds. The preview's ₹3,000 extra-cost limit differs from Flutter. Preserve the Flutter limit pending a product decision.
## Transferring components between domains

Use each interaction independently of its original dataset. The transfer succeeds if the user can still tell what changed, what remains editable and what was saved.

| Source part | Replace the original content | Keep this behavior or visual cue | Reject this mismatch |
|---|---|---|---|
| R3 task tile | Project → service, task → resumable draft | Clear action verb, grouped choices, draft-aware label | A task count presented as a loan amount |
| R6 journal timer | Journal duration → current recording | Time and clear stopped state, visually separate transcript | Automatic memory or passive listening |
| R7 coach panel | Speaking score → explanation | Contextual answer adjacent to the question | A fabricated confidence score |
| R9 property chart | Price point → dated earnings and costs | One focused detail beside a chart | Implied interpolation over missing days |
| R5 settings list | Care profile → rider data | Distinct identity block, navigable rows, inline preferences | Subscription upsell or promotional content |
| R10 schedule panel | Project calendar → case history | Broad primary workspace and narrow follow-up area | Desktop timeline compressed onto mobile |
| R2 small plus/minus controls | Temperature → planned workdays | Single-day changes with explicit bounds | Incrementing money in hundreds of taps |
| R4 habit progress | Daily streak → case events | Dated list and aligned state marker | Streaks or gamification around missed payments |
| R8 date grid | Calendar intensity → history completeness | Distinguish recorded zero from unknown | Inferring no work from missing data |

[Try the concept](saathi-concept.html). It explores the numeric-first alternative from X1. The existing five-slider specification remains the baseline for comparison. The earnings example visualizes one series only. A release must include costs and the accessible daily view.
