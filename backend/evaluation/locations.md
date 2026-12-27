# Incident location evaluation

New API sessions and single-turn extraction default to `resolver` for fast language switching. Select `pretrained` explicitly for local model assistance. Both use adaptive routing, grounding and follow-up questions.

## Fresh results

Exact incident-location F1 in percent on the 24 reports in v2.

| Language | Adaptive | Resolver | Pretrained + resolver | First model span |
|---|---:|---:|---:|---:|
| English | 50.0 | 100 | 100 | 44.4 |
| Hindi | 60.0 | 100 | 100 | 44.4 |
| Marathi | 0.0 | 85.7 | 100 | 22.2 |
| Hinglish | 44.4 | 100 | 100 | 25.0 |
| Pooled | 41.2 | 96.8 | 100 | 34.3 |
| Correct names out of 16 | 7 | 15 | 16 | 6 |
| Correct blanks out of 8 | 2 | 8 | 8 | 1 |

The only extra correct answer from pretrained inference was अकोला in report fresh-15. Most gains came from resolving context. In fresh-13 the reference शिवाजी उद्याना is a verbatim inflected span before जवळ, so this score does not measure canonical address normalization. The benchmark used Groq openai/gpt-oss-20b with 21 usable proposals, one local decision and two invalid-input fallbacks shared across modes. The raw model diagnostic uses no Groq answers. The Hinglish BERT checkpoint emitted a tokenizer regex warning and unused pooler weights during loading. Its results reflect the shipped tokenizer settings.

The development replay after the date boundary fix yielded 61.9 for adaptive and 100 for both resolved variants. Keep these results separate from v2.

Use `mode: "pretrained"` on `POST /api/v1/claims/extract` or when creating a session. Use `adaptive` for the existing baseline. A session retains its mode. Set `X-Allow-Paid: true` to permit Groq. Text extraction needs no speech service.

The response lists the last turn's `ner_model` and verbatim `location_candidates`. Only `fields.location` is a draft value. Inspect its quote in `provenance.location`. The agent resolves competing names in context and can ask for clarification. Candidate names can include a hospital, route endpoint or home address. Never copy the raw candidate list directly to the form.

## Windows setup

Run from the backend folder in the existing virtual environment.

```powershell
python -m pip install -r requirements-ner.txt
python fetch_ner.py
python compare_places.py --v2 --groq
```

Weights stay under ignored `.ner/` and the English package lives in the virtual environment. Checkpoint revisions are pinned in `fetch_ner.py`. Inference reads local files only. One model stays resident at a time, so switching languages can cause a cold load. Missing weights yield a null model name and the contextual resolver still runs. The benchmark requires all four models.

| Input | Local model | Selected labels |
|---|---|---|
| en-IN | [spaCy en_core_web_sm](https://spacy.io/models/en/) | GPE, FAC, LOC |
| hi-IN | [MuRIL Hindi](https://huggingface.co/shreyanks-1/muril-hindi-ner-100k) | LOC |
| mr-IN | [L3Cube Marathi Mixed](https://huggingface.co/l3cube-pune/marathi-mixed-ner-iob) | NEL |
| hinglish | [CodeSwitch LinCE](https://huggingface.co/sagorsarker/codeswitch-hineng-ner-lince) | PLACE |

## Method

The 32 reports in `places_v1.jsonl` informed resolver development. The separate `places_v2.jsonl` contains 24 synthetic reports written after that work, six per language. Each group contains four named incident locations and two deliberate blanks. These small sets measure typed location extraction only. They do not estimate real rider accuracy, speech recognition quality or full-form completion.

For each report the script reuses the same Groq tool result across all three agent runs and disables question generation and Sarvam. The resolver comparison disables pretrained spans while retaining the same context rules. First span simply uses the model's first place mention. The exact-match score normalizes Unicode NFC, case and whitespace. A wrong nonempty location counts as both a false positive and a missed true place when a location was expected. F1 is 200 times the number of exact named matches divided by predicted plus expected names. Blanks are counted separately.

Omit `--groq` to require the saved proposals. Use `--allow-local` for missing cache entries or `--replay-spans` to reuse saved predictions for identical language and text. The detailed comparison is saved in `.eval-cache/places-v2-pretrained.json`.
