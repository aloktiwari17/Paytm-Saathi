"""Offline location inference. Preserve verbatim offsets, including Indic combining marks."""
from functools import lru_cache
import logging
import gc
from threading import Lock

from fetch_ner import MODELS, ROOT

KEYS = {"en-IN": "en", "hi-IN": "hindi", "mr-IN": "mr", "hinglish": "mix"}
_lock = Lock()
_active_key = None


@lru_cache(maxsize=1)
def _load(key):
    if key == "en":
        import en_core_web_sm
        return en_core_web_sm.load(exclude=["tagger", "parser", "attribute_ruler", "lemmatizer", "tok2vec"])
    folder = ROOT / key
    if not (folder / MODELS[key][2]).is_file():
        raise FileNotFoundError(folder)
    import torch
    from transformers import AutoModelForTokenClassification, AutoTokenizer
    torch.set_num_threads(min(2, torch.get_num_threads()))
    tokenizer = AutoTokenizer.from_pretrained(folder, local_files_only=True, use_fast=True)
    model = AutoModelForTokenClassification.from_pretrained(
        folder, local_files_only=True, trust_remote_code=False, weights_only=True)
    return tokenizer, model.eval()


def decode(text, offsets, labels):
    spans = []
    active = False
    for (start, end), label in zip(offsets, labels):
        if start == end or label.split("-")[-1] not in {"PLACE", "NEL", "LOC", "GPE", "LOCATION"}:
            active = False
            continue
        if active and (label.startswith("I-") or start == spans[-1][1]):
            spans[-1][1] = end
        else:
            spans.append([start, end])
        active = True
    return [text[a:b] for a,b in spans]


def detect(language, text):
    global _active_key
    key = KEYS[language]
    with _lock:
        try:
            # Evict before constructing the next model on memory-limited demo hosts.
            if _active_key != key:
                _load.cache_clear()
                if _active_key is not None:
                    gc.collect()
                _active_key = key
            pipeline = _load(key)
            if key == "en":
                return "en_core_web_sm", [e.text for e in pipeline(text).ents if e.label_ in {"LOC","GPE","FAC"}]
            import torch
            tokenizer, model = pipeline
            inputs = tokenizer(text, truncation=True, max_length=384, stride=32,
                               return_overflowing_tokens=True, return_offsets_mapping=True)
            spans = []
            with torch.inference_mode():
                for i, offsets in enumerate(inputs["offset_mapping"]):
                    batch = {k: torch.tensor([inputs[k][i]]) for k in tokenizer.model_input_names if k in inputs}
                    ids = model(**batch).logits[0].argmax(-1).tolist()
                    spans.extend(decode(text, offsets, [model.config.id2label[n] for n in ids]))
            return MODELS[key][0], list(dict.fromkeys(spans))
        except (ImportError, OSError, RuntimeError, ValueError, KeyError) as error:
            logging.getLogger(__name__).warning("NER unavailable for %s (%s)", key, type(error).__name__)
            return None, []
