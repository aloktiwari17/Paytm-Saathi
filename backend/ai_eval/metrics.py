from __future__ import annotations

import math
import random
from collections import Counter
from collections.abc import Callable, Sequence
from typing import TypeVar

from rapidfuzz import fuzz

T = TypeVar("T")


def bootstrap_ci(
    values: list[float],
    *,
    n_resamples: int = 500,
    alpha: float = 0.05,
    seed: int = 42,
) -> tuple[float, float, float]:
    """Compute (mean, ci_low, ci_high) via deterministic bootstrap on scalar per-row values."""
    if not values:
        return 0.0, 0.0, 0.0
    n = len(values)
    mean = sum(values) / n
    if n == 1:
        return round(mean, 4), round(mean, 4), round(mean, 4)
    rng = random.Random(seed)
    means: list[float] = []
    for _ in range(n_resamples):
        sample = [values[rng.randrange(n)] for _ in range(n)]
        means.append(sum(sample) / n)
    means.sort()
    lo_idx = max(0, int(math.floor((alpha / 2.0) * n_resamples)))
    hi_idx = min(n_resamples - 1, int(math.ceil((1.0 - alpha / 2.0) * n_resamples)) - 1)
    ci_lo = min(means[lo_idx], mean)
    ci_hi = max(means[hi_idx], mean)
    return round(mean, 4), round(ci_lo, 4), round(ci_hi, 4)


def bootstrap_stat_ci(
    rows: Sequence[T],
    stat_fn: Callable[[list[T]], float],
    *,
    n_resamples: int = 500,
    alpha: float = 0.05,
    seed: int = 42,
) -> tuple[float, float, float]:
    """Row-resampling bootstrap CI that recomputes the actual headline statistic `stat_fn`.

    Guarantees `ci_lo <= point_estimate <= ci_hi` even for non-linear statistics such as
    macro-F1, micro/field F1, recall, or corpus WER.
    """
    n = len(rows)
    if n == 0:
        return 0.0, 0.0, 0.0
    rows_list = list(rows)
    point = float(stat_fn(rows_list))
    if n == 1:
        r = round(point, 4)
        return r, r, r
    rng = random.Random(seed)
    stats: list[float] = []
    for _ in range(n_resamples):
        sample = [rows_list[rng.randrange(n)] for _ in range(n)]
        stats.append(float(stat_fn(sample)))
    stats.sort()
    lo_idx = max(0, int(math.floor((alpha / 2.0) * n_resamples)))
    hi_idx = min(n_resamples - 1, int(math.ceil((1.0 - alpha / 2.0) * n_resamples)) - 1)
    ci_lo = min(stats[lo_idx], point)
    ci_hi = max(stats[hi_idx], point)
    return round(point, 4), round(ci_lo, 4), round(ci_hi, 4)


def paired_bootstrap_diff_ci(
    rows_a: Sequence[T],
    rows_b: Sequence[T],
    stat_fn: Callable[[list[T]], float],
    *,
    n_resamples: int = 500,
    alpha: float = 0.05,
    seed: int = 42,
) -> tuple[float, float, float]:
    """Paired bootstrap CI for `stat_fn(A) - stat_fn(B)` over identical row indices."""
    n = min(len(rows_a), len(rows_b))
    if n == 0:
        return 0.0, 0.0, 0.0
    a_list = list(rows_a[:n])
    b_list = list(rows_b[:n])
    point_diff = float(stat_fn(a_list)) - float(stat_fn(b_list))
    if n == 1:
        r = round(point_diff, 4)
        return r, r, r
    rng = random.Random(seed)
    diffs: list[float] = []
    for _ in range(n_resamples):
        idxs = [rng.randrange(n) for _ in range(n)]
        sa = [a_list[i] for i in idxs]
        sb = [b_list[i] for i in idxs]
        diffs.append(float(stat_fn(sa)) - float(stat_fn(sb)))
    diffs.sort()
    lo_idx = max(0, int(math.floor((alpha / 2.0) * n_resamples)))
    hi_idx = min(n_resamples - 1, int(math.ceil((1.0 - alpha / 2.0) * n_resamples)) - 1)
    return round(point_diff, 4), round(diffs[lo_idx], 4), round(diffs[hi_idx], 4)


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    k = (len(s) - 1) * (p / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return round(s[int(k)], 2)
    return round(s[f] * (c - k) + s[c] * (k - f), 2)


def macro_f1(y_true: list[str], y_pred: list[str]) -> float:
    labels = sorted(set(y_true) | set(y_pred))
    if not labels:
        return 0.0
    f1s: list[float] = []
    for lbl in labels:
        tp = sum(1 for t, p in zip(y_true, y_pred, strict=True) if t == lbl and p == lbl)
        fp = sum(1 for t, p in zip(y_true, y_pred, strict=True) if t != lbl and p == lbl)
        fn = sum(1 for t, p in zip(y_true, y_pred, strict=True) if t == lbl and p != lbl)
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
        f1s.append(f1)
    return round(sum(f1s) / len(f1s), 4)


def class_recall(y_true: list[str], y_pred: list[str], target: str) -> float:
    pos = [i for i, t in enumerate(y_true) if t == target]
    if not pos:
        return 1.0
    hits = sum(1 for i in pos if y_pred[i] == target)
    return round(hits / len(pos), 4)


def _edit_distance(a: list[str] | str, b: list[str] | str) -> int:
    m, n = len(a), len(b)
    dp = list(range(n + 1))
    for i in range(1, m + 1):
        prev = dp[0]
        dp[0] = i
        for j in range(1, n + 1):
            temp = dp[j]
            cost = 0 if a[i - 1] == b[j - 1] else 1
            dp[j] = min(dp[j] + 1, dp[j - 1] + 1, prev + cost)
            prev = temp
    return dp[n]


def compute_wer(ref: str, hyp: str) -> float:
    r_words = ref.lower().split()
    h_words = hyp.lower().split()
    if not r_words:
        return 0.0 if not h_words else 1.0
    return round(min(1.0, _edit_distance(r_words, h_words) / len(r_words)), 4)


def compute_cer(ref: str, hyp: str) -> float:
    r = ref.strip().lower()
    h = hyp.strip().lower()
    if not r:
        return 0.0 if not h else 1.0
    return round(min(1.0, _edit_distance(r, h) / len(r)), 4)


def field_match(gold_val: object, pred_val: object, *, fuzzy: bool = False) -> bool:
    if gold_val is None and pred_val is None:
        return True
    if gold_val is None or pred_val is None:
        return False
    if isinstance(gold_val, bool):
        return bool(pred_val) is gold_val
    if isinstance(gold_val, (int, float)) and isinstance(pred_val, (int, float)):
        return abs(float(gold_val) - float(pred_val)) <= max(1.0, abs(float(gold_val)) * 0.02)
    g_s = str(gold_val).strip().lower()
    p_s = str(pred_val).strip().lower()
    if g_s == p_s:
        return True
    if fuzzy:
        return fuzz.partial_ratio(g_s, p_s) >= 75.0 or fuzz.token_set_ratio(g_s, p_s) >= 75.0
    return False


def span_f1(gold_phrases: list[str], pred_phrases: list[str]) -> tuple[float, float, float]:
    if not gold_phrases and not pred_phrases:
        return 1.0, 1.0, 1.0
    if not gold_phrases or not pred_phrases:
        return 0.0, 0.0, 0.0
    matched_gold = 0
    for g in gold_phrases:
        if any(fuzz.partial_ratio(g.lower(), p.lower()) >= 65.0 for p in pred_phrases):
            matched_gold += 1
    matched_pred = 0
    for p in pred_phrases:
        if any(fuzz.partial_ratio(p.lower(), g.lower()) >= 65.0 for g in gold_phrases):
            matched_pred += 1
    prec = matched_pred / len(pred_phrases)
    rec = matched_gold / len(gold_phrases)
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
    return round(prec, 4), round(rec, 4), round(f1, 4)


def readability_proxy(text: str) -> dict[str, float]:
    sents = [s.strip() for s in text.replace("।", ".").split(".") if s.strip()]
    words = text.split()
    avg_sent_len = len(words) / max(1, len(sents))
    long_words = sum(1 for w in words if len(w) >= 10)
    rare_rate = long_words / max(1, len(words))
    return {
        "avg_sentence_len": round(avg_sent_len, 2),
        "long_word_rate": round(rare_rate, 4),
    }


def language_correctness_score(text: str, target_lang: str) -> float:
    """Heuristic script & language consistency check (1.0 = matches target script)."""
    if not text.strip():
        return 0.0
    deva = sum(1 for ch in text if "\u0900" <= ch <= "\u097f")
    latin = sum(1 for ch in text if ("a" <= ch.lower() <= "z"))
    total_alpha = max(1, deva + latin)
    deva_ratio = deva / total_alpha
    if target_lang in ("hi", "mr"):
        return 1.0 if deva_ratio >= 0.45 else round(deva_ratio, 4)
    return 1.0 if deva_ratio <= 0.15 else round(1.0 - deva_ratio, 4)


def breakdown_by_key(
    records: list[dict],
    correct_flags: list[float],
    key: str = "language",
) -> dict[str, float]:
    buckets: dict[str, list[float]] = {}
    for rec, val in zip(records, correct_flags, strict=True):
        k = str(rec.get(key, "unknown"))
        buckets.setdefault(k, []).append(val)
    return {k: round(sum(v) / len(v), 4) for k, v in sorted(buckets.items())}


def top_confusion_pairs(
    y_true: list[str], y_pred: list[str], top_n: int = 5
) -> list[dict[str, object]]:
    c = Counter((t, p) for t, p in zip(y_true, y_pred, strict=True) if t != p)
    return [{"gold": t, "pred": p, "count": cnt} for (t, p), cnt in c.most_common(top_n)]
