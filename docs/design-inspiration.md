# Saathi design inspiration

**Start with the banking layout in R1, the controls in R2 and the voice states in R6–R7.** Use the other references to solve specific layout problems. The common thread is a prominent answer surrounded by quieter controls. A rider should be able to tell what is due, what is estimated and what to do next without decoding a dashboard.

[Component map](component-reference.md) · [Gaps](ui-gap-analysis.md) · [Proposed tokens](design-tokens.md) · [Delivery plan](ui-redesign-plan.md) · [Current UI](design.md)

## Evidence and scope

The current Chrome window exposed one tab, Threads Saved. This is a curated pass through the mixed saved feed. The feed exposed 106 distinct post links during the pass. Only the selected design previews below informed the mapping. The feed continued loading, so this is partial coverage. Only visible frames and captions were inspected. No external resources, recommendations, profiles or post discussions were opened. No media was downloaded. Links identify the saved posts and may require sign-in. No account actions were performed.

## Reference register

| ID and saved post | Visible evidence | Saathi application | Avoid |
|---|---|---|---|
| R1 [Anggara · budgeting and banking](https://www.threads.com/@anggara.ui.ux/post/Df6SQi5AykQ) | Three phone views. Prominent amount with shortcuts beneath, a blue card on the middle screen, a goal view with percentage and a bottom blue action. | Home amount and service hierarchy, EMI review footer. Use blue to lead to the next step. | Borrowing card imagery or transaction verbs that imply payment execution. |
| R2 [Oiharshit · mobile controls](https://www.threads.com/@oiharshit/post/DhPPpQDir5o) | White mini surfaces on gray, selected blue bar among pale bars, switch, percentage track, small plus/minus controls, audio waveform and a dark pill action. | Cash flow point selection, planner values, PushSwitch and listening controls. | Compressing targets to fit a portfolio mosaic. A decorative waveform must never imply recording. |
| R3 [Hatypo · task overview](https://www.threads.com/@hatypo.studio/post/DhMgLiHknvw) | Oversized task count, compact colored tiles, schedule below. | Group the four services above recent activity. Make Resume claim explicit when a draft exists. | Rotated cards, overlap and random category colors that compete with warnings. |
| R4 [Eusebiu · dark daily overview](https://www.threads.com/@eusebiu.ba/post/DhI2wM_jfZs) | Dark greeting area, horizontal date strip, repeated rows with colored trailing indicators and slim progress lines. | My cases in dark mode. Align status, timestamps and next steps. | A progress percentage for a case whose remaining steps are unknown. |
| R5 [UIX Imran · companion settings](https://www.threads.com/@uiximran/post/DhLAUMqETFG) | Separate profile panel and grouped settings rows, leading symbols and trailing chevrons. Assistant entry sits apart from the list. | Profile, language, push preferences and rider details. | Chevrons on switches or noninteractive system details. |
| R6 [Sujon · voice journal](https://www.threads.com/@sujon.co/post/DhKjwIpGarH) | Dark recording screen with centered voice mark and elapsed seconds, surrounded by warmer summary views. | Ask Saathi recording mode. Put elapsed time and Stop in the foreground. | Inferring persistent recording or automatic memory. Retain consent and discard. |
| R7 [UIX Foysal · speaking coach](https://www.threads.com/@uixfoysal/post/DgkuXSMk2RK) | Light list screens, compact selection pills and a contrasting dark coaching panel above the composer. | Separate the coach response from editable user text in loan, claim and ticket flows. | Darkening the entire form or letting assistant content obscure the next action. |
| R8 [Marcelo · calendar](https://www.threads.com/@marcelodesignxh/post/DhRMDa6P72W) | A headline metric, secondary figures and a compact grid of dates in a single surface. | Pair a selected date with exact income and expense values. Consider an expanded history view later. | A heatmap as the only way to compare rupee amounts. |
| R9 [Deluxewebsite · property analytics](https://www.threads.com/@deluxewebsite/post/DhItQkYHUne) | Map, details and a softly filled chart share a light visual treatment. A high-contrast action sits near the lower edge. | Keep the chart, selected point and detail readout together. Stabilize review controls during scrolling. | Gradients behind data labels or a floating button that covers the last field. |
| R10 [Architecture studio planner](https://www.threads.com/@_code_and_chill_/post/Df7eFPgicP5) | Summary row, broad schedule and narrower dark companion panel. | Wide Home can keep the chart and next action visible side by side. | Shrinking the same grid onto a phone. |
| R11 [Pablo Stanley · mobile navigation detail](https://www.threads.com/@pablostanley/post/Dg27KJ-CaOP) | Icon plus text navigation with a filled selected item in a rounded bar over a file grid. | Highlight one of the existing five destinations. Preserve visible labels. | Copying a three-item floating layout into five translated destinations. |
| R12 [Rondesignlab · finance CRM](https://www.threads.com/@rondesignlab/post/DgfRqLKiEma) | Partial preview shows high-contrast metric tiles, ring and bar summaries on mobile. | Give the most urgent case one clear textual status, with subdued supporting metadata. | Copying the multicolor palette or implying a numeric probability of resolution. |

## Evidence limits

These are observations from feed previews at varying display scales. The timings, font names, exact colors, dimensions and control behavior of the originals were not measured. The token values and interaction contracts in this package are Saathi proposals. No direct saved example established an accessible currency slider, claim submission workflow or fraud emergency flow. Those recommendations follow the existing application constraints.
## Enlarged banking study

After the scope expanded, R1 was opened in the Threads media viewer. The budget view shows a segmented ring with category amounts, the entry view gives most space to the number and keypad, and Activity shows seven bars with one blue day above dated rows. The action changes from a slide gesture to a completed state in the demo. For Saathi take the number hierarchy and day detail. Use explicit review and save buttons. Keep the two cash-flow series distinguishable and avoid any impression that a payment has been sent.

## External research after scope expansion

These public references were researched independently from the saved feed. Search terms below describe the design problems and can be reused for subsequent studies.

| ID / search direction | Findings and application |
|---|---|
| X1 [Carbon · numeric input with slider](https://www.carbondesignsystem.com/building-blocks/core/components/slider/guidelines) | A value field can double as a direct editor. Carbon cautions against large ranges. Make typing primary for currency. Test a version with only the day slider before retaining five tracks. |
| X2 [W3C · accessible chart descriptions](https://www.w3.org/WAI/tutorials/images/complex/) | Give an overview and a detailed equivalent. Provide “View daily amounts” with date, earnings, costs and net. Mask both chart and table together. |
| X3 [GOV.UK · check answers](https://design-system.service.gov.uk/patterns/check-answers/) | Use specific Change links and return to populated fields. Apply to EMI review and editable insurance drafts. Keep the final simulation label visible. |
| X4 [Google Design · multilingual and low-literacy interfaces](https://design.google/library/designing-global-accessibility-part-1) | Keep common tasks visible, limit nested menus, and pair writing with voice. Try spoken prompts in the chosen language before adding more explanatory text. |
| X5 [Google Design · Anek multiscript typography](https://design.google/library/anek-multiscript) | Compare Devanagari and Latin as a coordinated system. Test Anek against existing DM Sans and Yatra One using the same four language fixtures. No font change is approved here. |
| X6 [Whale · tabular financial figures](https://developers.longportwhale.com/en/design-system/typography) | Align amounts in comparison lists. Test tabular digits where the active font supports them. Keep narrative labels in the app font. |

Search vocabulary for the visual brief: **amount-first mobile banking**, **direct numeric entry**, **selected-day chart with detail**, **multiscript typography**, **voice-first financial inclusion**, **check answers pattern**. The proposed direction is a calm daily money companion. Give warmth to the greeting and voice controls, precision to the numbers, and urgency exclusively to genuine warnings.
