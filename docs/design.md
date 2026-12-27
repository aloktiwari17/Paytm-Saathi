# Saathi Safar · Flutter design guide

The application starts in [frontend/lib/main.dart](../frontend/lib/main.dart). Use the [rendered gallery](../frontend/build/safar/index.html) for a visual review with fictional data. It is local build output and can disappear after a clean. The [control inventory](ui-audit/controls.md) and [screen audit](ui-audit/inventory.html) describe the earlier UI. Use the linked Dart files for current behavior.

## Visual system

[Safar theme](../frontend/lib/core/theme/safar_theme.dart) defines the shared Material 3 styles. Keep page titles and quotations free of decorative top and side stripes. Separate sections through spacing, type and thin rules between rows. Keep focus indicators visible.

| Role | Day | Night |
| --- | --- | --- |
| Page | #FCF7E9 | #102424 |
| Raised sheet | #FFFAF0 | #183332 |
| Grouped surface | #F2EBD6 | #284341 |
| Body and headings | #102F31 | #FFF7E7 |
| Supporting text | #53625A | #BED0C8 |
| Primary action | #064B45 | #8BE1CC |
| Error and emphasis | #B73313 | #FF9977 |
| Separators | #C9C2A8 | #405955 |

[Typography](../frontend/lib/core/theme/app_typography.dart) uses DM Sans for English and Hinglish. Hindi and Marathi use regular Yatra One with zero tracking, Noto Devanagari fallback and localized digits. Check labels, amounts, chart legends and editable numbers in all four languages.

[Artwork](../frontend/lib/core/theme/safar_art.dart) owns the scooter mark, illustrated spots and page titles. The road and spots live in frontend/assets/saathi. [Icon export](../frontend/tool/export_safar_icons.dart) supplies launcher artwork.

## Component review

| Area | Controls and states to check |
| --- | --- |
| Splash and onboarding | Brand, language choices, form fields, validation, progress and continue actions |
| Shell | Ask Saathi, language, notifications, profile, selected navigation item and narrow screen labels |
| [Today](../frontend/lib/features/home/dashboard.dart) | Rider illustration, confirmed balance, projection, breakdown, visibility, quick actions, date toggles, undo, offline retry and setup |
| [Planner](../frontend/lib/features/home/planner.dart) | Presets, slider thumbs and tracks, exact numeric entry, invalid values, reveal confirmation, review and save |
| [Cash flow](../frontend/lib/features/home/cash_flow.dart) | Period selector, income and hatched expense bars, hover, drag, touch, net total and masked ledger sheet |
| [Loans](../frontend/lib/features/loan/) | Input units, scenario controls, dated projections and review actions |
| [Insurance](../frontend/lib/features/insurance/) | Claim status, document tiles, evidence actions, draft editing and submission feedback |
| [Fraud help](../frontend/lib/features/fraud/) | Message text, warning signs, complaint choices, support and emergency actions |
| [Cases](../frontend/lib/features/cases/) | Filters, status labels, empty lists, history and ticket details |
| [Profile](../frontend/lib/features/profile/) | Rider details, settings rows, preferences and theme controls |
| [Shared](../frontend/lib/shared/) | Buttons, icons, speech controls, fields, chips, switches, radios, checkboxes, dialogs, menus, sheets, snackbars and loading, empty and error states |

## Data and verification

Keep confirmed amounts separate from estimates. Selecting individual days previews a schedule locally. The existing save contract persists only the workday count. Editing a hidden plan asks before exposing amounts.

The [route tests](../frontend/test/safar_routes_test.dart) use fixtures for repeatable visual checks. From frontend, run `flutter test --no-pub --dart-define=SAFAR_PREVIEWS=true test/safar_routes_test.dart` to regenerate the PNGs. [Planner and responsive tests](../frontend/test/safar_test.dart) and [widget tests](../frontend/test/widget_test.dart) cover additional interactions and languages. Check real service responses, device permissions and native launch behavior separately.
