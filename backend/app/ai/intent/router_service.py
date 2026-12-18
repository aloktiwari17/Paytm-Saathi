from __future__ import annotations

import re
from functools import lru_cache

from pydantic import BaseModel
from sklearn.feature_extraction.text import HashingVectorizer, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from app.ai.fraud.emergency import detect_emergency
from app.ai.safety.injection import UNTRUSTED_DATA_SYSTEM_RULE, wrap_untrusted_text
from app.ai.schemas.intent_speech import IntentLabel
from app.services.ai.base import AIProvider

INTENT_TO_ROUTE: dict[IntentLabel, str] = {
    IntentLabel.LOAN: "/loan",
    IntentLabel.INSURANCE: "/insurance",
    IntentLabel.FRAUD_CHECK: "/suraksha/checker",
    IntentLabel.FRAUD_LOST_MONEY: "/emergency",
    IntentLabel.PAYMENT_COMPLAINT: "/suraksha/complaint",
    IntentLabel.TRACK_CASE: "/cases",
    IntentLabel.SMALLTALK_OR_UNKNOWN: "/",
}

_RULE_PATTERNS: list[tuple[IntentLabel, list[re.Pattern[str]]]] = [
    (
        IntentLabel.TRACK_CASE,
        [
            re.compile(
                r"(?i)\b(?:track|status|update|case\s*id|ticket|saathi-(?:lon|ins|frd)|mera\s+case|complaint\s+status|claim\s+status)\b"
            ),
            re.compile(r"(?:केस\s+का\s+स्टेटस|तक्रार\s+स्टेटस|टिकट|स्टेटस\s+बताओ)"),
        ],
    ),
    (
        IntentLabel.INSURANCE,
        [
            re.compile(
                r"(?i)\b(?:accident|apghat|bike\s+slip|ghasarli|injury|chot|hospital|insurance|claim|bima|vima|mirror\s+toot|fracture|ambulance|third\s+party)\b"
            ),
            re.compile(r"(?:दुर्घटना|अपघात|चोट|बीमा|विमा|अस्पताल|बाइक\s+फिसल|बाईक\s+घसरली)"),
        ],
    ),
    (
        IntentLabel.LOAN,
        [
            re.compile(
                r"(?i)\b(?:loan|kfs|emi|apr|interest|vyaj|byaj|tenure|karz|karj|hapta|kist|foreclosure|cooling[\s-]?off|what[\s-]?if|shortfall|earning.*kam|bhar\s+paunga)\b"
            ),
            re.compile(r"(?:कर्ज|क़र्ज़|किस्त|हप्ता|ब्याज|व्याज|ईएमआई)"),
        ],
    ),
    (
        IntentLabel.PAYMENT_COMPLAINT,
        [
            re.compile(
                r"(?i)\b(?:complaint|dispute|wrong\s+transfer|failed\s+payment|deducted\s+but\s+not\s+received|duplicate\s+emi|payout\s+not\s+received|refund\s+nahi|shikayat|takrar)\b"
            ),
            re.compile(r"(?:शिकायत|तक्रार|रिफंड\s+नहीं|पेमेंट\s+फेल|पैसे\s+अटक)"),
        ],
    ),
    (
        IntentLabel.FRAUD_CHECK,
        [
            re.compile(
                r"(?i)\b(?:scam|fraud|fake|phishing|suspicious|check\s+(?:this|message|sms|link)|kyc\s+link|qr\s+code|anydesk|lottery|bonus\s+link|dhoka|asli\s+hai\s+ya\s+nakli|real\s+or\s+fake|fasavnuk)\b"
            ),
            re.compile(r"(?:धोखाधड़ी|फर्जी|फसवणूक|असली\s+है\s+या\s+नकली|स्कैम|लिंक\s+चेक)"),
        ],
    ),
]

# Compact balanced multilingual seed corpus for classical ML classifiers (tfidf_lr & embedding_lr)
_SEED_CORPUS: list[tuple[str, str]] = [
    # FRAUD_LOST_MONEY
    ("Mere account se 5000 rupaye bina bataye kat gaye", "FRAUD_LOST_MONEY"),
    ("I shared my OTP with a fake support caller and lost 3000", "FRAUD_LOST_MONEY"),
    ("Scammer ko 2000 bhej diye ab phone band aa raha hai", "FRAUD_LOST_MONEY"),
    ("माझ्या खात्यातून ४५०० रुपये परवानगीशिवाय कापले गेले", "FRAUD_LOST_MONEY"),
    ("मेरे खाते से पैसे कट गए मैंने पेमेंट नहीं किया", "FRAUD_LOST_MONEY"),
    ("Maine AnyDesk install kiya aur paise chori ho gaye", "FRAUD_LOST_MONEY"),
    ("Galti se UPI PIN bata diya fraud ho gaya", "FRAUD_LOST_MONEY"),
    ("Money deducted from my bank account without my permission call 1930", "FRAUD_LOST_MONEY"),
    # FRAUD_CHECK
    ("Ye message aaya hai ki 5000 bonus milega pehle 500 bhejo, scam hai kya", "FRAUD_CHECK"),
    ("Check this SMS: Your KYC is expired click link to update", "FRAUD_CHECK"),
    ("Koi customer care bol raha hai QR code scan karo refund ke liye", "FRAUD_CHECK"),
    ("हा मेसेज खरा आहे का की फसवणूक आहे तपासा", "FRAUD_CHECK"),
    ("क्या यह लोन ऑफर असली है या फर्जी", "FRAUD_CHECK"),
    ("Is this WhatsApp message about account suspension fake or real", "FRAUD_CHECK"),
    ("Delivery bonus ke liye advance fee maang rahe hain check karo", "FRAUD_CHECK"),
    # PAYMENT_COMPLAINT
    ("UPI payment failed but money was deducted from bank want refund", "PAYMENT_COMPLAINT"),
    ("Mera Swiggy weekly payout abhi tak nahi aaya complaint karni hai", "PAYMENT_COMPLAINT"),
    ("Duplicate EMI debit ho gaya is mahine complaint draft banao", "PAYMENT_COMPLAINT"),
    ("Galti se galat UPI ID par paise chale gaye wrong transfer", "PAYMENT_COMPLAINT"),
    ("माझे पेमेंट फेल झाले पण पैसे कापले गेले तक्रार करायची आहे", "PAYMENT_COMPLAINT"),
    ("मेरा पेमेंट अटक गया है शिकायत दर्ज करनी है", "PAYMENT_COMPLAINT"),
    # LOAN
    ("Mera loan KFS samjha do EMI aur APR kitna hai", "LOAN"),
    ("Agar iss hafte meri earning 1200 kam hui toh kya main EMI bhar paunga", "LOAN"),
    ("Explain processing fee and foreclosure charges in my loan document", "LOAN"),
    ("माझ्या कर्जाचा हप्ता आणि व्याजदर समजून घ्यायचा आहे", "LOAN"),
    ("मुझे लोन की किस्त और कुल वापस करने वाली रकम बताओ", "LOAN"),
    ("What if I take 2 days off work will I have EMI shortfall", "LOAN"),
    # INSURANCE
    (
        "Kal shaam 7 baje Andheri station ke paas bike slip ho gayi haath mein chot lagi",
        "INSURANCE",
    ),
    ("I had a road accident during delivery and want to file insurance claim", "INSURANCE"),
    ("Meri bike ka mirror toot gaya hospital gaya tha claim documents batao", "INSURANCE"),
    ("काल संध्याकाळी डिलिव्हरी करताना अपघात झाला विमा क्लेम भरायचा आहे", "INSURANCE"),
    ("मेरी बाइक फिसल गई पैर में चोट लगी है बीमा क्लेम करना है", "INSURANCE"),
    ("Need accident insurance claim form and document checklist", "INSURANCE"),
    # TRACK_CASE
    ("Mere case SAATHI-FRD-3001 ka status kya hai", "TRACK_CASE"),
    ("Track my insurance claim status please", "TRACK_CASE"),
    ("Meri complaint ka kya update hai dikhao", "TRACK_CASE"),
    ("माझ्या तक्रारीचे स्टेटस दाखवा", "TRACK_CASE"),
    ("मेरे केस का स्टेटस बताओ", "TRACK_CASE"),
    # SMALLTALK_OR_UNKNOWN
    ("Hello Saathi kaise ho", "SMALLTALK_OR_UNKNOWN"),
    ("Namaste good morning", "SMALLTALK_OR_UNKNOWN"),
    ("Thank you very much", "SMALLTALK_OR_UNKNOWN"),
    ("नमस्कार तुम्ही कसे आहात", "SMALLTALK_OR_UNKNOWN"),
    ("धन्यवाद भाई", "SMALLTALK_OR_UNKNOWN"),
    ("Aaj mausam kaisa hai", "SMALLTALK_OR_UNKNOWN"),
]


class _LLMIntentOutput(BaseModel):
    intent: IntentLabel
    reason: str = ""


@lru_cache(maxsize=1)
def _get_tfidf_model() -> Pipeline:
    from app.ai.models.loader import load_verified_artifact

    loaded = load_verified_artifact("intent_tfidf_lr.joblib")
    if loaded is not None:
        return loaded
    texts = [t for t, _ in _SEED_CORPUS]
    labels = [y for _, y in _SEED_CORPUS]
    pipe = Pipeline(
        [
            ("vec", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True)),
            ("clf", LogisticRegression(max_iter=1000, C=3.0)),
        ]
    )
    pipe.fit(texts, labels)
    return pipe


@lru_cache(maxsize=1)
def _get_embedding_model() -> Pipeline:
    """Persisted TF-IDF -> TruncatedSVD + LogisticRegression (tfidf_svd_lr)."""
    from app.ai.models.loader import load_verified_artifact

    loaded = load_verified_artifact("intent_svd_embedding_lr.joblib")
    if loaded is not None:
        return loaded
    texts = [t for t, _ in _SEED_CORPUS]
    labels = [y for _, y in _SEED_CORPUS]
    pipe = Pipeline(
        [
            (
                "vec",
                HashingVectorizer(
                    analyzer="char_wb",
                    ngram_range=(3, 5),
                    n_features=2048,
                    alternate_sign=False,
                    norm="l2",
                ),
            ),
            ("clf", LogisticRegression(max_iter=1000, C=4.0)),
        ]
    )
    pipe.fit(texts, labels)
    return pipe


@lru_cache(maxsize=1)
def _get_multilingual_embed_model() -> dict | None:
    from app.ai.models.loader import load_verified_artifact

    return load_verified_artifact("intent_multilingual_embed_lr.joblib", allow_self_heal=False)


def fit_intent_classifiers(train_samples: list[tuple[str, str]]) -> tuple[Pipeline, Pipeline]:
    """Train fresh TF-IDF+LR and multilingual-embedding+LR classifiers on a dev split for benchmarking."""
    texts = [t for t, _ in train_samples]
    labels = [y for _, y in train_samples]
    tfidf_pipe = Pipeline(
        [
            ("vec", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True)),
            ("clf", LogisticRegression(max_iter=1000, C=3.0)),
        ]
    ).fit(texts, labels)
    emb_pipe = Pipeline(
        [
            (
                "vec",
                HashingVectorizer(
                    analyzer="char_wb",
                    ngram_range=(3, 5),
                    n_features=2048,
                    alternate_sign=False,
                    norm="l2",
                ),
            ),
            ("clf", LogisticRegression(max_iter=1000, C=4.0)),
        ]
    ).fit(texts, labels)
    return tfidf_pipe, emb_pipe


def route_intent_rules(utterance: str) -> tuple[IntentLabel, bool, list[str]]:
    """High-recall rule-based intent router (emergency check always first)."""
    em = detect_emergency(utterance)
    if em.emergency:
        return IntentLabel.FRAUD_LOST_MONEY, True, em.matched_codes

    for label, patterns in _RULE_PATTERNS:
        for pat in patterns:
            m = pat.search(utterance)
            if m:
                return label, False, [m.group(0)]
    return IntentLabel.SMALLTALK_OR_UNKNOWN, False, []


def route_intent_tfidf(
    utterance: str,
    model: Pipeline | None = None,
) -> tuple[IntentLabel, bool, list[str]]:
    em = detect_emergency(utterance)
    if em.emergency:
        return IntentLabel.FRAUD_LOST_MONEY, True, em.matched_codes
    pipe = model or _get_tfidf_model()
    pred = str(pipe.predict([utterance])[0])
    label = IntentLabel(pred)
    return label, label == IntentLabel.FRAUD_LOST_MONEY, ["tfidf_lr"]


def route_intent_embedding(
    utterance: str,
    model: Pipeline | None = None,
) -> tuple[IntentLabel, bool, list[str]]:
    em = detect_emergency(utterance)
    if em.emergency:
        return IntentLabel.FRAUD_LOST_MONEY, True, em.matched_codes
    pipe = model or _get_embedding_model()
    pred = str(pipe.predict([utterance])[0])
    label = IntentLabel(pred)
    return label, label == IntentLabel.FRAUD_LOST_MONEY, ["tfidf_svd_lr"]


def route_intent_multilingual_embed(
    utterance: str,
    model_bundle: dict | None = None,
) -> tuple[IntentLabel, bool, list[str]]:
    """Genuine multilingual sentence embedding (paraphrase-multilingual-MiniLM-L12-v2) + LR."""
    from app.ai.models.loader import embed_texts_multilingual

    em = detect_emergency(utterance)
    if em.emergency:
        return IntentLabel.FRAUD_LOST_MONEY, True, em.matched_codes
    bundle = model_bundle or _get_multilingual_embed_model()
    if bundle is None:
        return route_intent_embedding(utterance)
    vecs = embed_texts_multilingual([utterance])
    if vecs is None:
        return route_intent_embedding(utterance)
    pred = str(bundle["clf"].predict(vecs)[0])
    label = IntentLabel(pred)
    return label, label == IntentLabel.FRAUD_LOST_MONEY, ["multilingual_embed_lr"]


async def route_intent_llm(
    utterance: str,
    provider: AIProvider,
) -> tuple[IntentLabel, bool, list[str]]:
    em = detect_emergency(utterance)
    system = (
        f"{UNTRUSTED_DATA_SYSTEM_RULE}\n"
        "You are an intent router for Saathi, an Indian gig-worker financial assistant. "
        "Classify the user's utterance into exactly one of: LOAN, INSURANCE, FRAUD_CHECK, "
        "FRAUD_LOST_MONEY, PAYMENT_COMPLAINT, TRACK_CASE, SMALLTALK_OR_UNKNOWN. "
        "Use FRAUD_LOST_MONEY whenever money was already lost/debited without consent, "
        "OTP/PIN was shared, or a remote-access app was installed."
    )
    res = await provider.generate_structured(
        system,
        wrap_untrusted_text(utterance),
        _LLMIntentOutput,
        temperature=0.0,
        max_tokens=128,
    )
    label = res.data.intent
    if em.emergency:
        return IntentLabel.FRAUD_LOST_MONEY, True, em.matched_codes
    return label, label == IntentLabel.FRAUD_LOST_MONEY, [res.data.reason or "llm"]


async def route_intent_hybrid(
    utterance: str,
    provider: AIProvider,
) -> tuple[IntentLabel, bool, list[str]]:
    """Rules-first-then-LLM hybrid: emergency & clear rules resolve locally; LLM handles ambiguous."""
    label, em_flag, signals = route_intent_rules(utterance)
    if em_flag or label != IntentLabel.SMALLTALK_OR_UNKNOWN:
        return label, em_flag, signals
    return await route_intent_llm(utterance, provider)
