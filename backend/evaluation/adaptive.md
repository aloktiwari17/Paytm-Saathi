# Adaptive insurance extraction

The first 24 synthetic examples in unseen_v1.jsonl yielded 76.6% adaptive field F1 before tuning vs 81.2% for field hybrid. After adjusting place validation and narrative boundaries the same examples yielded 89.9% for adaptive. Treat those as development results only.

## Separate post-tuning holdout

Four new written reports per language, 63 reference fields. These were authored in the same session after freezing the implementation. They are synthetic, neither externally annotated nor representative of all dialects. No further changes to extraction after scoring. Micro F1 compares normalized exact text, penalizing longer quotes even if correct in meaning.

| Language | NER | Hybrid | Groq | Field hybrid | Adaptive |
|---|---:|---:|---:|---:|---:|
| English | 69.0 | 75.0 | 76.5 | 77.4 | 77.4 |
| Hindi | 64.3 | 69.0 | 69.0 | 64.3 | 71.4 |
| Marathi | 62.1 | 64.5 | 90.3 | 82.8 | 82.8 |
| Hinglish | 66.7 | 70.6 | 62.5 | 71.0 | 71.0 |
| Pooled | 65.5 | 69.8 | 74.6 | 73.9 | 75.6 |

Adaptive matched 45/56 predictions, with 11 mismatches and 7 wholly missing fields. Groq matched 47/63 predictions. Adaptive emitted zero keys outside reference sets vs five for Groq. Adaptive matched dates 4/4, times 4/4, expenses 3/4, places 4/8. Groq matched all 20 of these reference values. Adaptive truncated Sector 62 to Sector and missed the Hindi medicine expense. Confirmation remains important.

Run python compare_text.py --holdout from backend with the virtual environment activated. Append --groq for a new cache. Groq calls are paired by identical prompt, tools and model. The 16 reports used 19 live attempts including three rate limits. Adaptive requested 13 proposals. Question selection is disabled for first-turn scoring. Separate interview tests cover non-answers, conflicts, provider errors, guided questions and explicit review. Sarvam transport is blocked by the comparison script.

## NER options

The active model is a small local CRF using synthetic multilingual place patterns. It is trained once per backend process. It has no external checkpoint dependency. Confidence categories indicate evidence strength, not calibrated probabilities. The following alternatives were researched only, with no accuracy claim for these reports.

- [AI4Bharat IndicNER](https://huggingface.co/ai4bharat/IndicNER) covers Hindi and Marathi.
- [CodeSwitch Hindi-English LinCE](https://huggingface.co/sagorsarker/codeswitch-hineng-ner-lince) targets code-mixed NER. Verify license before redistribution.
- [spaCy English](https://spacy.io/models/en/) provides general-purpose location and financial entity tags.

These models can suggest entities. Assigning a place to an accident instead of a repair shop, or distinguishing treatment expenses from repairs, still requires contextual validation.
