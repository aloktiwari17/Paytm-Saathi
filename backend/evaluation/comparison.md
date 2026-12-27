# Insurance extraction comparison

## Field-specific engine replay

Replayed all four engines against the same 32 development examples with cached
Groq responses and blocked Sarvam transport. The rules were informed by these
examples, so this is a regression check, not independent validation.

| Language | Local rules | Original hybrid | Groq only | Field hybrid |
|---|---:|---:|---:|---:|
| Hindi | 62.7 | 67.9 | 70.2 | 79.3 |
| English | 77.2 | 80.0 | 73.0 | 87.1 |
| Hinglish | 65.5 | 69.8 | 78.7 | 90.3 |
| Marathi | 70.0 | 68.9 | 75.0 | 80.6 |
| Pooled | 69.0 | 71.8 | 74.3 | 84.4 |

Field hybrid matched 103 of 122 reference values with 122 predictions.
All 8 dates, 11 times, 24 locations and 7 medical costs matched. All five
ambiguous dates were withheld. No keys were added outside the references.
There were 19 value mismatches. The controller requested 28 saved proposals,
including one error that triggered local fallback. Scores cover the first turn.

## Original comparison

32 synthetic written inputs, eight per language, 122 reference fields. Each language has seven incident reports and one general question. No speech calls. See fixtures.jsonl and challenge.jsonl. This is a small development set, not a production accuracy estimate.

| Language | Local rules | Hybrid | Groq only |
|---|---:|---:|---:|
| Hindi | 62.7 | 67.9 | 70.2 |
| English | 77.2 | 80.0 | 73.0 |
| Hinglish | 65.5 | 69.8 | 78.7 |
| Marathi | 70.0 | 68.9 | 75.0 |
| Pooled | 69.0 | 71.8 | 74.3 |

Scores are micro field F1 percentages after case, whitespace, edge punctuation and numerical expense normalization. A longer correct clause can lose an exact match. Failed requests count as empty predictions. Questions without expected fields contribute no penalty for an empty failure, so inspect availability separately.

| Measure | Local | Hybrid | Groq only |
|---|---:|---:|---:|
| Exact fields / predicted | 78/104 | 88/123 | 88/115 |
| Keys absent from reference | 0 | 7 | 7 |
| Date matches | 7/8 | 7/8 | 8/8 |
| Time matches | 11/11 | 11/11 | 8/11 |
| Location matches | 19/24 | 20/24 | 18/24 |
| Medical expense matches / predictions | 7/7 | 7/10 | 7/10 |
| Conflicting dates flagged and withheld | 5/5 | 5/5 | 5/5 |
| Returned a result | 32/32 | 32/32 | 27/32 |

Hybrid requested Groq on 20 cases and used local fallback on five. Groq-only returned input errors on the four questions and mr-7. Identical model prompts shared cached predictions. These are paired comparisons, not independent reliability trials. The runner retried rate limits, so availability is after retries. No key rotation was used.

In en-7, hi-7 and mix-7, both Groq-backed modes classified repairs as medical expenses. In en-7 they also suggested a time as a location. In hi-8 and mix-8 hybrid recovered the event and impact missed by local rules. For mr-4 the local location was truncated. Prefer local monetary validation, explicit confirmation and targeted language-model assistance for missing narrative details. Keep manual editing available.

From backend, replay with the virtual environment's Python using `python compare_text.py` (requires local cached proposals). Adding `--groq` permits paid cache misses. The cache is ignored by Git. Full synthetic outputs are in .eval-cache/comparison.json. No application routing changes were made.
