# Saathi redesign plan

[Visual concept](saathi-concept.html) · [Inspiration](design-inspiration.md) · [Components](component-reference.md) · [Tokens](design-tokens.md) · [Gap register](ui-gap-analysis.md)

1. **Protect existing behavior.** Fix reset failure separately. Freeze fictional fixtures for no data, a saved plan, a gap and a pending claim. Record baseline screenshots and financial outputs. Keep the root Flutter counter and React demo outside this migration.
2. **Prototype Home and the planner together.** Test R1 amount hierarchy and R3 service grouping. Compare numeric-first entry with paired sliders (X1). Ask a rider to hide amounts, enter ₹1,237, review and correct an expense and explain the outcome. Record mistakes and whether help was needed. Choose the variant with fewer entry and interpretation errors.
3. **Unify shared controls.** Apply proposed theme roles, selected navigation, button, field, row, chip and progress states. Test both scripts before fixing component heights. Keep the existing router and data contracts.
4. **Connect chart and voice.** Implement selected-day details, equivalent table, privacy and keyboard access. Verify Stop, discard, retry and reviewed transcript in the same session. Test permission denial and offline fallback.
5. **Migrate journeys.** Loan comparison first, then insurance and evidence review, tickets and fraud, history, profile and settings. Preserve urgency, consent and server state gates. Confirm a saved record resumes the correct screen. No testing with live emergency destinations.
6. **Release checks.** Compare 320, 390, 740, 760, 960 and 1240 widths, both themes, four languages, 100–200% scaling, reduced motion, keyboard and screen reader. Repeat the money fixtures after each migration. Attach before/after evidence to the gap register.

**Example fixture for design review.** ₹2,000 set aside + 5 × (₹900 earned − ₹300 costs) − ₹1,200 other expenses = ₹3,800 projected. A ₹4,300 EMI leaves a ₹500 gap. Changing expenses to ₹1,237 must show ₹537 short. It must never change a separate recorded balance or initiate payment.
