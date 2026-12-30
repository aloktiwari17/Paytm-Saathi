# Saathi Safar

[Open the prototype](index.html) · [Existing UI audit](../design.md) · [Search all components](../ui-audit/inventory.html) · [Control inventory](../ui-audit/controls.md)

![Saathi scooter and lettering](art/saathi.svg)

## What to try first

The first screen asks a rider a practical question. Will the money from the days I plan to work cover my next EMI? Tap the cup of chai on Sunday 27 December to make it a workday. The illustration changes to a parcel and the ₹500 shortfall becomes ₹250 left. **Undo** restores the last saved week. **Review plan** opens the calculation before any local save. **See the maths** explains the numbers even when nothing has changed.

Open [index.html](index.html) with its siblings in place. No build, account, API, download or browser storage is required. All names, cases and amounts are fictional. Reloading clears changes. The prototype covers selected interactions across five destinations. The production Flutter and React projects are unchanged.

## Identity and artwork

| Asset | Purpose | Use |
|---|---|---|
| [Full logo](art/saathi.svg) | Red scooter, dark hand-drawn lowercase letters and a red dot on the i | Transparent 400 × 100 SVG. Paths include both wheels, headlamp and all letters. Scale uniformly. No font or external image required. |
| [Scooter](art/ride.svg) | Standalone symbol in the tab, header and footer | 76 × 60 viewBox. Keep the wheels round, the cream speed line and the small gold light. Check the silhouette at 16 px before creating a launcher icon. |
| [Street panorama](art/road.png) | The rider on the workday route | Generated illustration with a plain teal bag. The rider stays on the right on wide screens. On phones the picture moves below the numbers. The copy is live text. |
| [Nine illustrated objects](art/spots.png) | Date controls and case rows | Original generated 3 × 3 sheet. Read across each row from left to right. Use the parcel for work, tea for rest and the flag for the EMI. The remaining positions identify the planner, claim, safety, questions, profile and support. |
| [Interface icons](index.html) | Inline SVG symbols for navigation, actions and feedback | Rounded 1.85-unit strokes on a 24-unit grid. Use a text or accessible label for every action. Decorative art stays outside the accessibility tree. |

The header uses the scooter file plus the vector letters in the HTML. At 162 px, the symbol occupies 31.5%, the gap 3% and the lettering 65.5%. The [standalone export](art/saathi.svg) reproduces that spacing. The linked home action has one accessible name, Saathi. Keep the rider's bag plain and the wordmark separate from scene art. The scooter reflects the rider in this study. Validate its relevance with non-delivery workers before making it a permanent app identity.

## Visual specifications

| Role | Value | Placement |
|---|---|---|
| Main ink and subdued text | `#102F31`, `#53625A` | Figures, labels, captions |
| Paper, raised paper, calculation slip | `#FCF7E9`, `#FFFAF0`, `#F2EBD6` | Page and week strip, dialogs, itemised estimate |
| Primary and earnings | `#064B45`, `#12695F` | Buttons, work labels, positive figures, solid bars |
| Shortfall and emphasis | `#B73313`, `#D74318` | Explicit shortfall text, date flag, current destination, hatched cost bars |
| Highlight and rules | `#FFB328`, `#C9C2A8` | Circular arrow on the primary action and subtle row separators in tables and choice lists |
| Focus | 3 px `#0567A9`, offset 3 px | Keyboard focus on interactive elements |
| Text | DM Sans, Noto, Yatra One, system Georgia | Body 16 px at 1.42 line height. Use tabular figures. English greeting uses an italic serif. Hindi and Marathi headings use Yatra One with 1.35 line height. The bundled font licenses sit in [art](art/). |
| Layout | 92% width, up to 1216 px | At 940 px and below the plan stacks. At 810 px navigation docks at the bottom. At 630 px the picture follows the copy and dialogs become bottom sheets. At 380 px the compact header moves profile access into the language sheet. The same profile shortcut covers widths from 811 to 940 px. |
| Motion | 200 ms button response, 350 ms day change, 550 ms first reveal | Only the changed object moves during a day edit. Reduced-motion preference removes transitions and animation. |

## Headings and quoted messages

The same heading treatment applies to [Loans](index.html#loans), [Insurance](index.html#claims), [Fraud help](index.html#safety) and [My cases](index.html#cases). Place the illustration, quiet mixed-case date, title and status directly on the page. Leave space around each group. The 635 px view uses an 86 px illustration, a 14 px gap and 22 px of space above it.

Message excerpts on Fraud help, in the warning explanation and in every support ticket state use quotation marks, distinct type and generous line height. Keep the left edge aligned with the section heading. Do not add a tinted banner, coloured stripe, top rule or inset shadow to either component. Preserve keyboard focus, validation, amount field boundaries and individual table-row separators. Apply the same treatment in modal sheets and when columns stack.

## Component map for implementation

Use the [audit](../design.md) to find the existing controls and the [styles](paper.css) and [interactions](app.js) to review the proposed presentation. Keep the real route names, model values, permissions, persistence and error handling in Flutter.

| Prototype | Existing Flutter source | What to carry across and check |
|---|---|---|
| Header, home link, five routes, language, Ask, profile | [DashboardShell](../../frontend/lib/app/dashboard_shell.dart), [router](../../frontend/lib/app/router.dart) | Keep named destinations and keyboard order. The selected route uses heavier type and a stronger icon stroke. Preserve profile, settings, theme, avatar and back behaviour. Check the full logo at 105, 119, 128, 142 and 162 px. |
| Today, amount, due date, eye and explanation | [Dashboard](../../frontend/lib/features/home/dashboard.dart) | Distinguish projected amount, confirmed balance and post-EMI result. Hiding amounts also removes graph marks and case amounts. Check accessible text, foreground return, empty history, offline and retry. |
| Parcel, tea, flag, workday count, edit, undo, review | [Home planner](../../frontend/lib/features/home/planner.dart) | Each day is a keyboard-operable toggle. The flag opens the calculation. Undo restores a copy. The editor offers exact pay, cost and other-bill fields, including Devanagari input. Its expandable day list keeps typed values. Keep existing slider semantics for supported ranges until the new input has been tested. Never silently round a stored value. |
| Estimate slip and save confirmation | [Dashboard save flow](../../frontend/lib/features/home/dashboard.dart), [loan journey](../../frontend/lib/features/loan/loan_journey.dart) | Separate confirmed cash, days, earnings, work costs, other bills, EMI and difference versus saved plan. Keep draft, review and committed states distinct. Handle rejected or delayed saves. The full loan journey still needs its own inputs, decisions and result states. |
| Earnings and costs, period buttons, daily bars, detail and table | [Dashboard](../../frontend/lib/features/home/dashboard.dart) | Review 7, 14 and 30 days, selected date, horizontal scrolling, arrow keys, Home, End, days with zero earnings, and table totals. The chart contains historical values only. |
| Ask Saathi, option rows and one-day example | [Shared journey](../../frontend/lib/shared/journey.dart) | Four local prompts demonstrate possible answers. The one-day example leaves the plan unchanged. Keep actual voice consent, recording, transcript confirmation, error and retry flows in production. |
| Insurance, evidence rows, review, simulated receipt, event trail | [Claim screen](../../frontend/lib/features/insurance/claim_screen.dart), [evidence tile](../../frontend/lib/features/insurance/evidence_tile.dart) | Rows distinguish missing, attached and read-only evidence. Removal needs confirmation. A received claim still awaits review. The prototype uses a Boolean for the sample bill. Preserve real picker, upload, replacement, failure and recovery states. |
| Fraud help, sample message, explanation, ticket | [Suraksha](../../frontend/lib/features/fraud/suraksha_shell_screen.dart), [shared journey](../../frontend/lib/shared/journey.dart) | Keep emergency information first. The sample has no calling, external reporting or network action. Ticket states include filed, proposed, closed and reopened. Retain the real acknowledgement and follow-up requirements. |
| My cases, filter choices, empty message and linked rows | [Saved cases](../../frontend/lib/features/cases/saved_cases.dart) | Show saved plan values separately from the unsaved week. Review all, loan, insurance and support filters, new records, pending updates and return navigation. |
| Profile, language selection and privacy | [Profile](../../frontend/lib/features/profile/profile_shell_screen.dart), [settings](../../frontend/lib/features/profile/settings_screen.dart) | Test English, Hindi, Marathi and Hinglish. The local profile only offers language and figure visibility. Retain rider editing, notification controls, reset confirmations and persistence in the app. |

## Calculation fixture

The [demo model](ledger.js) fixes 24 December 2026 at ₹2,000. The five selectable dates end before the ₹4,300 EMI on 30 December. Each selected day adds ₹1,000 and costs ₹250. Other planned bills total ₹1,200. All inputs here are whole rupees. Preserve the app's stored units and timestamps when porting.

| Workdays | Expected before EMI | Expected after EMI |
|---|---:|---:|
| 3 | ₹3,050 | ₹1,250 short |
| 4 | ₹3,800 | ₹500 short |
| 5 | ₹4,550 | ₹250 left |

Removing one workday lowers the projection by ₹750. The confirmed balance stays ₹2,000. The ₹750 is the difference between plans and does not appear again as a bill. Five individually selected dates are an interaction study. If the server stores only a count, settle how to store dates before promising that the same dates will reopen.

## Review and release gates

1. **Verify comprehension.** Ask a rider how much is confirmed today, how much is expected on the due date and whether any money moved. Test a rest day, one workday, exact cover, a shortfall and earnings below work costs.
2. **Test compact sizes in Flutter.** Check 320, 390, 810, 940 and 1440 px, large text, keyboard insets, TalkBack, reduced motion and dark theme. Increase compact targets to 48 logical pixels where needed. The HTML study includes smaller targets and a light palette only.
3. **Wire one journey at a time.** Start with shared identity and masking, then the planner with a reversible draft and real save failure, followed by cases, claims, fraud help and voice. Keep loading, offline, pending, retry and restored states from the existing flows.
4. **Repeat the local checks.** Run `node check.cjs` from this directory. It exercises the actual calculation, string sets, page templates, sample editor and assets in memory. Browser layout, native accessibility, backend integration, language quality and device performance require separate review.
