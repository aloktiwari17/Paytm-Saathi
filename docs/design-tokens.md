# Proposed Saathi design tokens

[Source keys](design-inspiration.md) · [Concept](saathi-concept.html) · [Existing values](design.md)

These are design candidates, not sampled reference colors. Preserve the active Material scheme as the starting point. Introduce named roles before changing screens.

| Role | Light / dark | Use |
|---|---|---|
| Canvas | #F5F7FC / #0B1425 | Page background |
| Surface | #FFFFFF / #131F35 | Cards, fields and sheets |
| Ink | #101E38 / #FFFFFF | Amounts and titles |
| Secondary | #50617A / #B2BFD6 | Dates and explanations |
| Action | #1959EE / #95BAFF | Filled controls with white / #101E38 foreground |
| Selected | #E8EFFF / #20375B | Selected destination, chip and day, also add a shape or check |
| Surplus | #076853 / #83E5CB | Confirmed positive estimate with text label |
| Gap | #884500 / #FFD197 | Shortfall and attention with text |
| Urgent | #B51E36 / #FFACB8 | Fraud help and destructive warnings |
| Chart | #1959EE + #A4530D / #95BAFF + #FFBC79 | Earnings and costs. Differentiate markers and add a data view. |

**Typography.** Start with 34/42 amount, 24/32 greeting, 18/26 heading, 16/24 body and controls, 14/21 metadata in logical units. Allow height growth for Devanagari. Preserve Yatra regular while evaluating X5. Check ₹1,23,456.78 and ₹१,२३,४५६.७८ for clipping. Align comparison figures by trailing edge (X6).

**Geometry.** Use 4, 8, 12, 16, 24 and 32 spacing. Use 16 page inset on mobile, 24 on wide layouts. Give major surfaces radius 20 and 16 padding, inputs radius 12. Use pills for short choices, a 52 minimum primary action and 48 minimum touch regions. Keep leading icons 20–24 inside their hit boxes. Avoid nesting outlined cards.

**Motion.** Prototype 150 ms selection feedback and 200 ms panel transitions. Respect reduced motion. Leave money stable. Only animate the microphone while recording. Use the existing artwork sparingly, with no decoration behind financial figures. Validate all color pairs, typography and hit boxes on device before promotion.
