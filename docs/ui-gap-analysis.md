# Saathi UI gap analysis

[References](design-inspiration.md) · [Source-level controls](component-reference.md) · [Repair evidence](design.md#repair-queue)

| Priority and location | Existing behavior or risk | Decision and reference | Pass condition |
|---|---|---|---|
| P0 Profile | Reset fallback clears data and Profile can report success | Guard reset and return explicit outcome. Existing audit finding independent of inspiration. | Cancel and failure preserve fixtures. Success follows verified response. |
| P1 Home | Eye belongs to optional chart | Put it beside amount, R1 | With 0, 6 or 7 rows, toggle masks figures, chart, detail and spoken output. |
| P1 Planner | Five precision-sensitive tracks, inconsistent bounds and shortcut wording | X1, R2. Default prototype uses four amount fields and a day slider. Compare against paired field and track variant. | Enter 1,237 exactly, edit, reopen and recover after failed save. |
| P1 Loan | Dense scenario output can blur current and projected money | R1, X3. Label dated current amount separately from future cash and comparison notes. | Reader can identify all three and no missed income is subtracted twice. |
| P1 Cash flow | Pointer-first detail | R1, R8, X2. Summary plus precise selected day and equivalent table. | Touch, keyboard and spoken values agree. |
| P1 Claim and ticket | Several simulation, retry and review actions share a screen | X3, R7. Separate next action, change links and simulation tools. | Pending, submitted and resolved are distinguishable even without color. |
| P1 Speech | Recording and transcript gates compete with form actions | R6, R7, X4. Dedicated recording state and separate transcript. | Denial keeps typed input. Recording has Stop. Uncertain text requires review. |
| P1 Theme and script | Fixed fills and width-only page decisions coexist with dynamic theme and shell scaling | R4, R10, X5. Share layout and surface roles. | No clipped labels, hidden controls or unreadable fixed cards at doubled text. |
| P2 Cases and settings | Similar-looking controls can navigate, toggle or report status | R4, R5, R11. Distinguish row endings and selected route. | Navigation, switch and readonly rows each announce the correct action. |

These priorities combine source findings and design hypotheses. No usability failure rate or production impact was measured.
