# Saathi · For You design review

[Open the interactive week concept](saathi-week.html) · [Original concept](saathi-concept.html) · [Existing Flutter inventory](ui-audit/controls.md)

## Recommendation

Lead with the next EMI, the estimated gap and one way to change it. Let the person check how that estimate was calculated without losing their place. The original concept put three demo screens and instructions on one canvas. This iteration keeps a single Home and opens related actions over it. The goal is to make the experience useful at phone width, even if the user only checks one number.

## What I saw at full size

The Threads For You pass exposed 39 distinct post links. I selected seven and opened their media in the viewer. These are visual observations of the posted work. I did not interact with the original designers’ prototypes. No endorsements, saves, follows or comments were made.

| Post | Detail visible in enlarged media | What to borrow for Saathi | What to leave behind |
|---|---|---|---|
| [Metamin · modern banking](https://www.threads.com/@metamin_dsg/post/DhU94eJERl8) | A warm light falls behind the identity row. Eye and bell sit above one oversized number. Payment shortcuts follow. | **Strongest Home reference.** Keep privacy beside notifications at every history length. Use an indigo light field and the actual Saathi service illustrations. | The black-and-gold status treatment, account selector and transfer controls imply a banking product. |
| [Skieworks · Orivo planner](https://www.threads.com/@skieworks/post/DhUo63bEXOJ) | A dark current task stays above a light date sheet. A vertical line and one expanded task anchor the schedule. | **Strongest structure.** Dark next EMI and a continuous light workspace. Give one claim action visual priority in its detail sheet. | A checkmark could imply payment or claim completion. Keep explicit states. |
| [Polishchuk · cycling](https://www.threads.com/@polishchuk.dsgn/post/DhVZtSlpUcS) | One number dominates each instrument, with dotted curves, a pointer and compact secondary readings. | Keep the projected difference immediately below EMI. Transfer dotted contours only as decorative artwork. The actual financial chart uses precise bars. | Rotating digits, speedometer scoring and tiny secondary type. No app use while riding. |
| [Vektora · industrial monitoring](https://www.threads.com/@vektora.studio/post/DhULOldFMyM) | Aggregate numbers sit directly above orange and blue dot columns. Alert rows include short cause descriptions and severity. | Pair earnings with costs, then expose both values and daily net when a date is selected. Give case rows a reason like “Medical bill needed”. | Stacked production dots would make small currency differences harder to compare. |
| [Subscription calendar · UI Abraham, credited to Maksym Kuntsia](https://www.threads.com/@ui.abraham/post/DhSc9gyjmrP) | A period total changes with the calendar month. Dated service marks are repeated as upcoming rows. | Use date blocks with task names. Change the total and selected-day context together on 7D/14D switch. | A full calendar or page-turn effect for just two upcoming items. |
| [Nook · natural-language editor](https://www.threads.com/@nook.dev/post/DhTrnhciAJE) | The keyboard sheet echoes an interpreted time in a removable row under the original phrase. | Keep the computed outcome in the editor and present a separate populated review. Future voice work can show detected amounts for correction. | Silent acceptance of an inferred amount. The study has no speech recognition. |
| [Juice Lab · wellness assistant](https://www.threads.com/@juicelab.uiux/post/DhVZptqmKT-) | A lit assistant symbol sits above concrete prompts with a separate side panel for context. | Give Ask Saathi a distinct entry beside the plan, with short questions about actual tasks. The calculation answer uses the current demo figures. | Blur behind important financial text and an always-open chat taking screen space. |

## Mapping to the routed Flutter client

- [Dashboard](../frontend/lib/features/home/dashboard.dart#L276) owns the payment summary and visibility flag. Move the [chart eye](../frontend/lib/features/home/cash_flow.dart#L119) above the conditional chart branch. Verify the chart cannot leak amounts through labels while masked.
- [Planner](../frontend/lib/features/home/planner.dart#L146) retains the existing formula, explicit review and cancel semantics. This experiment pairs an integer day field with one range control. It keeps four rupee fields exact. The five-day cap belongs to the fictional fixture.
- [CashFlow](../frontend/lib/features/home/cash_flow.dart#L257) should keep 30 days when enough records exist. The study contains 14 rows. Test a day table and larger targets before adopting the 14-day layout.
- [SavedCases](../frontend/lib/features/cases/saved_cases.dart#L150) can supply actionable rows. Only show verified dates. The sample follow-up is fictional. Keep history accessible even without dated events.
- [Journey](../frontend/lib/shared/journey.dart#L581) should retain typed input and voice permission gates. Prompt buttons in this study exercise navigation only.

## Evaluate this version

1. Without scrolling, identify the due amount, due date and gap. Hide amounts and try accessing the plan from the bell area, the loan shortcut and the assistant.
2. Select another day, then switch periods. Check the selected day, both period totals and daily net.
3. Change expenses from ₹1,200 to ₹1,237. Review, edit, then apply. Expect a ₹537 gap. Open Ask Saathi to inspect the updated arithmetic. Dismissing without applying must leave Home unchanged.
4. Open the claim and compare the outstanding item to the reminder. Check the fraud shortcut separately.
5. Verify at 320, 390 and 1240 px, with keyboard and enlarged text. Visual QA is pending. This English-only Home study omits production navigation, localization, live recording, submission and persistence.
