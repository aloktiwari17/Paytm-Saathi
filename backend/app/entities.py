"""Small local place tagger. Training data is independent of evaluation fixtures."""
import re
from functools import lru_cache
from tempfile import TemporaryDirectory
from pathlib import Path
from threading import Lock

import pycrfsuite

TOKEN = re.compile(r"[\w\u0900-\u0963]+|[^\s]")
LOCK = Lock()
# Synthetic training patterns. Braces delimit the location.
PATTERNS = (
    (["Mumbai", "Old Goa", "Salt Lake", "Market Road", "Gandhi Chowk", "Kochi", "Delhi", "City Hospital"],
     ["I crashed near {}", "My car fell outside {} today", "Yesterday in {} I got hit",
      "I was delivering at {} when I slipped", "I fell on {}.", "{} mein accident hua",
      "Kal {} ke paas truck ne takkar maari", "Main {} se aa raha tha", "It happened opposite {}",
      "Place: {}", "The accident happened in {}.", "It happened by {} at noon"]),
    (["मुंबई", "रेल्वे स्टेशन", "शिव मंदिर", "गांधी नगर", "बाजार चौक", "औरंगाबाद", "नवी मुंबई"],
     ["कल {} में हादसा हुआ", "मैं {} के पास गिरा", "{} पर गाड़ी पलट गई", "शाम को {} में गिरा",
      "{} येथे गाडी पडली", "आज {} जवळ धडकलो", "मी {} मध्ये होतो", "हादसा {} के सामने हुआ",
      "रात को {} पर बाइक गिरी", "दुपारी {} येथे अपघात झाला"]),
)
NEGATIVES = [
    "I fell at 9 am", "at night I hit the road", "I was in pain", "I don't remember where",
    "I was hit by a bus", "No idea", "maybe later", "location unknown", "I was on duty",
    "my knee hurts", "no damage", "clinic bill 500", "हाथ में चोट लगी", "सिर में दर्द है",
    "मुझे पता नहीं", "दुखापत झाली", "रात्री पडले", "जागा माहीत नाही", "pair mein chot lagi",
    "hospital mein 1500 rupaye lage", "on Monday", "unknown", "not available",
]


def features(tokens):
    words = [m[0] for m in tokens]
    return [{"bias": 1., "word": w.casefold(), "capital": w.istitle(), "digit": w.isdigit(),
             "dev": "\u0900" <= w[0] <= "\u097f", "punct": not w[0].isalnum(),
             **{str(d): words[i+d].casefold() if 0 <= i+d < len(words) else "_"
                for d in (-2,-1,1,2)}} for i,w in enumerate(words)]


@lru_cache(maxsize=1)
def model():
    trainer = pycrfsuite.Trainer(verbose=False)
    def add(text, start=-1, end=-1):
        tokens = list(TOKEN.finditer(text))
        trainer.append(features(tokens), ["LOC" if start <= m.start() < end else "O" for m in tokens])
    for places, patterns in PATTERNS:
        for pattern in patterns:
            start = pattern.index("{}")
            for place in places:
                add(pattern.format(place), start, start+len(place))
    for text in NEGATIVES:
        add(text)
    trainer.set_params({"c1":0.05, "c2":0.08, "max_iterations":75})
    tagger = pycrfsuite.Tagger()
    with TemporaryDirectory() as work:
        path = Path(work)/"places.crfsuite"
        trainer.train(str(path))
        # CRFsuite keeps a pointer into the Python bytes for the lifetime of the tagger.
        weights = path.read_bytes()
        tagger.open_inmemory(weights)
    return tagger, weights


def places(text):
    tokens = list(TOKEN.finditer(text))
    if not tokens:
        return []
    with LOCK:
        tagger, weights = model()
        tags = tagger.tag(features(tokens))
        scores = [tagger.marginal("LOC",i) for i in range(len(tags))]
    spans = []
    start = None
    for i, tag in enumerate(tags+["O"]):
        if tag == "LOC":
            if start is None:
                start = i
        elif start is not None:
            spans.append((text[tokens[start].start():tokens[i-1].end()], min(scores[start:i])))
            start = None
    return spans
