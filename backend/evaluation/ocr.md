# Saathi OCR comparison

**Default recommendation** — Tesseract for fraud and loan uploads on this Windows CPU. It preserved every tested fraud risk tier and recovered the same financial fields as PaddleOCR at lower latency. The sample is too small to establish how well either engine works on real phone photos.

| Measure | Tesseract | PaddleOCR |
|---|---:|---:|
| Word error rate across 32 inputs | 2.2% | 6.9% |
| Median local OCR time per image | 93.5 ms | 2526 ms |
| Fraud WER across 24 screenshots | 2.2% | 11.3% |
| Fraud tier matches to clean-text rules | 24/24 | 21/24 |
| Loan WER across 8 KFS images | 2.3% | 0.0% |
| Loan fields correct | 40/40 | 40/40 |
| Images with matching digit sequences | 32/32 | 32/32 |
| Median screenshot OCR time | 79.5 ms | 2654.5 ms |
| Median KFS OCR time | 180.5 ms | 1264 ms |

| Screenshot language (6 each) | Tesseract WER | PaddleOCR WER |
|---|---:|---:|
| English | 0.0% | 1.2% |
| Romanized Hinglish | 0.0% | 2.8% |
| Hindi | 1.5% | 10.6% |
| Marathi | 8.9% | 37.5% |

## What the scores mean

The benchmark renders 12 synthetic messages and four English Key Facts Statements at two sizes, 100% and 52%. Both engines receive the same image bytes and task-specific preprocessing. The 32 images represent 16 distinct texts. The four loan statements use one layout. No external AI providers, customer data, or speech calls are involved.

WER is total word edit distance divided by reference word count after NFC normalization, case folding and splitting on punctuation and whitespace. The digit check compares ordered digit sequences and counts matches on images without digits. Timings include local preprocessing and recognition, including the first model loads, and exclude image file I/O, HTTP and downstream extraction. These observations come from a shared CPU with other work running. Repeat on the demo hardware before treating latency as a service target.

Fraud agreement compares the deterministic classifier on redacted OCR text with the same classifier on redacted reference text. It measures classification changes caused by OCR, not independently labeled fraud accuracy. PaddleOCR downgraded the small English QR message and both sizes of the Hindi OTP message from HIGH_RISK to NO_OBVIOUS_INDICATORS. An unreadable upload should lead to manual entry, never a safety assurance.

Loan scoring independently checks principal, APR, tenure, EMI and processing fee. Both engines initially recovered 32/40 fields because the shared parser misinterpreted the parenthesized APR label. The final scores use the corrected parser. Native PDF text is extracted directly. An image-only PDF also runs through a separate endpoint regression test. The WER benchmark excludes PDF rendering, document photos, handwriting and insurance documents.

## Reproduce locally

Use an activated backend environment and a Windows host with Arial and Nirmala UI for the fixture renderer.

```powershell
python -m pip install -r requirements.txt -r requirements-paddle.txt
python fetch_ocr.py
./evaluation/render_ocr.ps1
python compare_ocr.py
```

Predictions, timings and extracted values go to `.eval-cache/ocr/predictions.json`. The model files in `.ocr/` are pinned by SHA-256 in `fetch_ocr.py`.

- Tesseract 5.5.4 runs via tesserocr 2.13.0 with [tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast) English, Hindi and Marathi together. This uses the native library directly and requires no global Tesseract executable.
- PaddleOCR uses [RapidOCR's PP-OCRv5 mobile ONNX conversions](https://rapidai.github.io/RapidOCRDocs/main/en/model_list/) with ONNX Runtime on CPU, a text detector, and the English or Devanagari recognizer. This compares the deployed OCR models, not the PaddlePaddle runtime. Supply the language hint for Hindi and Marathi. Auto and Romanized Hinglish use the English recognizer.
- To switch the API, set `OCR_ENGINE=paddle` in the process environment or backend `.env` and restart the server. The default is `tesseract`. Missing model data returns HTTP 503 and unreadable images return HTTP 422 with manual-entry guidance.
