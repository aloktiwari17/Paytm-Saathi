from __future__ import annotations

import hashlib
import json
from pathlib import Path

import joblib
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import Normalizer

BACKEND_DIR = Path(__file__).resolve().parents[3]
ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"
REAL_WORLD_DATA_DIR = BACKEND_DIR / "ai_eval" / "real_world" / "data"
UCI_TSV_PATH = REAL_WORLD_DATA_DIR / "uci_sms_spam_collection.tsv"
UCI_HELDOUT_PATH = REAL_WORLD_DATA_DIR / "uci_sms_test_heldout.jsonl"
SYNTH_DATASETS_DIR = BACKEND_DIR / "ai_eval" / "datasets"

# Diverse multilingual Indian financial/UPI/gig-worker training examples
# (disjoint from both synthetic test split and real-world held-out evaluation sets).
_INDIAN_FRAUD_TRAIN_SUPPLEMENT: list[tuple[str, str, str]] = [
    ("Pay ₹500 processing fee to unlock ₹5,000 Zomato delivery bonus today", "HIGH_RISK", "ATTEMPTED_SCAM"),
    ("Scan this QR code and enter UPI PIN to receive ₹2,000 cashback refund", "HIGH_RISK", "ATTEMPTED_SCAM"),
    ("Your Paytm KYC is expired! Click bit.ly/kyc-fix now or account will be blocked in 2 hours", "HIGH_RISK", "ATTEMPTED_SCAM"),
    ("Download AnyDesk app and share 9 digit code with bank support officer", "HIGH_RISK", "ATTEMPTED_SCAM"),
    ("Guaranteed instant loan ₹50,000 approved, send ₹1,500 advance fee on WhatsApp", "HIGH_RISK", "ATTEMPTED_SCAM"),
    ("Sir aapka KYC pending hai turant link kholkar PAN verify karein warna wallet band hoga", "HIGH_RISK", "ATTEMPTED_SCAM"),
    ("Cashback lene ke liye is QR ko scan karke apna UPI PIN daalo turant credit hoga", "HIGH_RISK", "ATTEMPTED_SCAM"),
    ("Tumcha bank khata aaj band honar aahe, click kara ya link var ani OTP sanga", "HIGH_RISK", "ATTEMPTED_SCAM"),
    ("आपका खाता ब्लॉक होने वाला है, अभी इस लिंक पर क्लिक करें और ओटीपी बताएं", "HIGH_RISK", "ATTEMPTED_SCAM"),
    ("तुमचे केवायसी अपडेट करा नाहीतर खाते बंद होईल, लगेच खालील लिंकवर क्लिक करा", "HIGH_RISK", "ATTEMPTED_SCAM"),
    ("Mere account se bina bataye ₹4,500 kat gaye maine payment nahi kiya", "HIGH_RISK", "UNAUTHORIZED_TRANSACTION"),
    ("माझ्या खात्यातून परवानगीशिवाय ₹3,000 कापले गेले", "HIGH_RISK", "UNAUTHORIZED_TRANSACTION"),
    ("मेरे बैंक खाते से बिना अनुमति के 6000 रुपये कट गए मैंने कोई भुगतान नहीं किया", "HIGH_RISK", "UNAUTHORIZED_TRANSACTION"),
    ("Unauthorized debit of Rs 8,200 from my savings account while I was sleeping", "HIGH_RISK", "UNAUTHORIZED_TRANSACTION"),
    ("Bina OTP diye mere UPI se 2500 nikal gaye unknown merchant ko", "HIGH_RISK", "UNAUTHORIZED_TRANSACTION"),
    ("Maine khud ₹1,500 bheje fake bonus ke liye ab dhoka nikla number band hai", "HIGH_RISK", "DECEPTION_PAYMENT"),
    ("I shared my OTP with a caller claiming to be bank support and lost ₹2,000", "HIGH_RISK", "DECEPTION_PAYMENT"),
    ("Maine unke kehne par QR scan karke 999 bhej diye ab bol rahe hain aur bhejo", "HIGH_RISK", "DECEPTION_PAYMENT"),
    ("Mi fasavnukit 1200 rupaye pathavle fake loan officer la aata phone band aahe", "HIGH_RISK", "DECEPTION_PAYMENT"),
    ("Caller bol raha hai Swiggy support se hoon kuch details verify karni hain", "SUSPICIOUS", "ATTEMPTED_SCAM"),
    ("Check this shortened link tinyurl.com/offer123 from unknown number", "SUSPICIOUS", "ATTEMPTED_SCAM"),
    ("Unknown person on WhatsApp offering part time job 3000 daily from home", "SUSPICIOUS", "ATTEMPTED_SCAM"),
    ("Kisi anjaan number se message aaya hai special reward claim karne ke liye", "SUSPICIOUS", "ATTEMPTED_SCAM"),
    ("Ek random caller mujhse mera delivery partner ID aur registered mobile puch raha hai", "SUSPICIOUS", "ATTEMPTED_SCAM"),
    ("UPI payment failed at petrol pump but ₹500 deducted from my bank account", "NO_OBVIOUS_INDICATORS", "ORDINARY_PAYMENT_DISPUTE"),
    ("Galti se galat UPI ID par ₹800 bhej diye wrong transfer refund kaise milega", "NO_OBVIOUS_INDICATORS", "ORDINARY_PAYMENT_DISPUTE"),
    ("Duplicate EMI debit hua hai ₹2,700 do baar kat gaya", "NO_OBVIOUS_INDICATORS", "ORDINARY_PAYMENT_DISPUTE"),
    ("Mera Swiggy weekly payout ₹5,950 abhi tak bank mein nahi aaya", "NO_OBVIOUS_INDICATORS", "ORDINARY_PAYMENT_DISPUTE"),
    ("Merchant ko QR se 350 diye the transaction pending dikha raha hai paisa atak gaya", "NO_OBVIOUS_INDICATORS", "ORDINARY_PAYMENT_DISPUTE"),
    ("माझे यूपीआय पेमेंट फेल झाले पण खात्यातून पैसे कापले गेले आहेत", "NO_OBVIOUS_INDICATORS", "ORDINARY_PAYMENT_DISPUTE"),
    ("Your weekly Swiggy payout of ₹5,950 has been credited to your bank account XX1234", "NO_OBVIOUS_INDICATORS", "AMBIGUOUS"),
    ("EMI reminder: Your upcoming EMI of ₹2,700 is due on 5 Jan. Keep balance ready.", "NO_OBVIOUS_INDICATORS", "AMBIGUOUS"),
    ("A/C XX4521 debited for ₹450 at IndianOil. Avail bal ₹3,400.", "NO_OBVIOUS_INDICATORS", "AMBIGUOUS"),
    ("Thank you for completing 25 deliveries this week with Zomato.", "NO_OBVIOUS_INDICATORS", "AMBIGUOUS"),
    ("OTP is 482910. Do not share this OTP with anyone.", "NO_OBVIOUS_INDICATORS", "AMBIGUOUS"),
    ("Dear customer, your HDFC Bank statement for Nov 2026 is ready on NetBanking.", "NO_OBVIOUS_INDICATORS", "AMBIGUOUS"),
    ("Rs 1,250.00 credited to A/c XX9012 via IMPS from Blinkit Payouts. Ref 6341092.", "NO_OBVIOUS_INDICATORS", "AMBIGUOUS"),
    ("Hello check this", "INSUFFICIENT_INFORMATION", "AMBIGUOUS"),
    ("Kuch aaya hai", "INSUFFICIENT_INFORMATION", "AMBIGUOUS"),
    ("Is this okay?", "INSUFFICIENT_INFORMATION", "AMBIGUOUS"),
    ("Dekho zara", "INSUFFICIENT_INFORMATION", "AMBIGUOUS"),
]


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def _load_uci_sms() -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    """Load public UCI SMS Spam Collection and create a deterministic 80/20 stratified train/heldout split."""
    if not UCI_TSV_PATH.exists():
        return [], []
    rows: list[tuple[str, str]] = []
    for line in UCI_TSV_PATH.read_text(encoding="utf-8", errors="replace").splitlines():
        if "\t" not in line:
            continue
        label, text = line.split("\t", 1)
        label = label.strip().lower()
        text = text.strip()
        if label in ("ham", "spam") and text:
            rows.append((text, label))

    texts = [r[0] for r in rows]
    labels = [r[1] for r in rows]
    tr_x, te_x, tr_y, te_y = train_test_split(
        texts, labels, test_size=0.20, random_state=42, stratify=labels
    )

    # Persist the strictly held-out 20% real-world SMS test split for evaluation
    REAL_WORLD_DATA_DIR.mkdir(parents=True, exist_ok=True)
    with UCI_HELDOUT_PATH.open("w", encoding="utf-8") as fh:
        for idx, (t, y) in enumerate(zip(te_x, te_y, strict=False)):
            fh.write(
                json.dumps(
                    {
                        "id": f"uci_sms_{idx:04d}",
                        "source": "UCI SMS Spam Collection (held-out 20% test split)",
                        "raw_label": y,
                        "expected_risk_tier": "HIGH_RISK" if y == "spam" else "NO_OBVIOUS_INDICATORS",
                        "text": t,
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )
    return list(zip(tr_x, tr_y, strict=False)), list(zip(te_x, te_y, strict=False))


def _load_dev_jsonl(filename: str) -> list[dict]:
    p = SYNTH_DATASETS_DIR / filename
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row.get("split") == "dev":
            out.append(row)
    return out


def _build_tfidf_lr_pipeline(c_val: float = 3.0) -> Pipeline:
    return Pipeline(
        [
            (
                "features",
                FeatureUnion(
                    [
                        (
                            "word",
                            TfidfVectorizer(
                                analyzer="word",
                                ngram_range=(1, 2),
                                min_df=1,
                                max_features=12000,
                                sublinear_tf=True,
                            ),
                        ),
                        (
                            "char",
                            TfidfVectorizer(
                                analyzer="char_wb",
                                ngram_range=(2, 5),
                                min_df=2,
                                max_features=18000,
                                sublinear_tf=True,
                            ),
                        ),
                    ]
                ),
            ),
            ("clf", LogisticRegression(max_iter=1000, C=c_val, class_weight="balanced")),
        ]
    )


def _build_svd_embedding_lr_pipeline(n_components: int = 160, c_val: float = 4.0) -> Pipeline:
    return Pipeline(
        [
            (
                "tfidf",
                TfidfVectorizer(
                    analyzer="char_wb",
                    ngram_range=(2, 5),
                    min_df=2,
                    max_features=8000,
                    sublinear_tf=True,
                ),
            ),
            ("svd", TruncatedSVD(n_components=n_components, random_state=42)),
            ("norm", Normalizer(norm="l2")),
            ("clf", LogisticRegression(max_iter=1000, C=c_val, class_weight="balanced")),
        ]
    )


def train_and_save_all() -> dict:
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Fraud classifiers: UCI SMS train (80%) + synthetic dev split (never test!) + Indian supplement
    uci_train, uci_test = _load_uci_sms()
    fraud_dev = _load_dev_jsonl("fraud_text.jsonl")

    fraud_texts: list[str] = []
    fraud_tiers: list[str] = []
    fraud_cats: list[str] = []

    for txt, lbl in uci_train:
        fraud_texts.append(txt)
        if lbl == "spam":
            fraud_tiers.append("HIGH_RISK")
            fraud_cats.append("ATTEMPTED_SCAM")
        else:
            fraud_tiers.append("NO_OBVIOUS_INDICATORS")
            fraud_cats.append("AMBIGUOUS")

    for r in fraud_dev:
        fraud_texts.append(r["text"])
        fraud_tiers.append(r["risk_tier"])
        fraud_cats.append(r["incident_category"])

    # Upweight Indian multilingual supplement slightly so Indian UPI/Hinglish/Marathi classes are well-balanced
    for _ in range(3):
        for txt, tier, cat in _INDIAN_FRAUD_TRAIN_SUPPLEMENT:
            fraud_texts.append(txt)
            fraud_tiers.append(tier)
            fraud_cats.append(cat)

    f_tfidf_tier = _build_tfidf_lr_pipeline(c_val=3.5).fit(fraud_texts, fraud_tiers)
    f_tfidf_cat = _build_tfidf_lr_pipeline(c_val=3.5).fit(fraud_texts, fraud_cats)
    f_svd_tier = _build_svd_embedding_lr_pipeline(n_components=96, c_val=4.5).fit(fraud_texts, fraud_tiers)
    f_svd_cat = _build_svd_embedding_lr_pipeline(n_components=96, c_val=4.5).fit(fraud_texts, fraud_cats)

    f2_path = ARTIFACTS_DIR / "fraud_tfidf_lr.joblib"
    f3_path = ARTIFACTS_DIR / "fraud_svd_embedding_lr.joblib"
    joblib.dump({"tier_pipe": f_tfidf_tier, "cat_pipe": f_tfidf_cat}, f2_path, compress=3)
    joblib.dump({"tier_pipe": f_svd_tier, "cat_pipe": f_svd_cat}, f3_path, compress=3)

    # 2. Intent classifiers: synthetic dev split (never test!) + multilingual seed
    from app.ai.intent.router_service import _SEED_CORPUS

    intent_dev = _load_dev_jsonl("intent.jsonl")
    intent_texts = [t for t, _ in _SEED_CORPUS] + [r["utterance"] for r in intent_dev]
    intent_labels = [y for _, y in _SEED_CORPUS] + [r["intent"] for r in intent_dev]

    i_tfidf = _build_tfidf_lr_pipeline(c_val=3.0).fit(intent_texts, intent_labels)
    n_svd_intent = min(96, max(16, len(intent_texts) - 2))
    i_svd = _build_svd_embedding_lr_pipeline(n_components=n_svd_intent, c_val=4.0).fit(
        intent_texts, intent_labels
    )

    i_tfidf_path = ARTIFACTS_DIR / "intent_tfidf_lr.joblib"
    i_svd_path = ARTIFACTS_DIR / "intent_svd_embedding_lr.joblib"
    joblib.dump(i_tfidf, i_tfidf_path, compress=3)
    joblib.dump(i_svd, i_svd_path, compress=3)

    card = {
        "schema_version": "1.0",
        "trained_models": {
            "fraud_tfidf_lr": {
                "path": f2_path.name,
                "sha256_prefix": _sha256_file(f2_path),
                "size_bytes": f2_path.stat().st_size,
                "n_train_samples": len(fraud_texts),
                "uci_sms_train_count": len(uci_train),
                "uci_sms_heldout_test_count": len(uci_test),
                "features": "FeatureUnion(word TF-IDF 1-2g + char_wb TF-IDF 2-5g) + balanced LogisticRegression",
            },
            "fraud_svd_embedding_lr": {
                "path": f3_path.name,
                "sha256_prefix": _sha256_file(f3_path),
                "size_bytes": f3_path.stat().st_size,
                "n_train_samples": len(fraud_texts),
                "embedding_dim": 96,
                "features": "char_wb TF-IDF (2-5g) -> TruncatedSVD(96d) -> L2 Normalizer + balanced LogisticRegression",
            },
            "intent_tfidf_lr": {
                "path": i_tfidf_path.name,
                "sha256_prefix": _sha256_file(i_tfidf_path),
                "size_bytes": i_tfidf_path.stat().st_size,
                "n_train_samples": len(intent_texts),
                "features": "FeatureUnion(word TF-IDF 1-2g + char_wb TF-IDF 2-5g) + balanced LogisticRegression",
            },
            "intent_svd_embedding_lr": {
                "path": i_svd_path.name,
                "sha256_prefix": _sha256_file(i_svd_path),
                "size_bytes": i_svd_path.stat().st_size,
                "n_train_samples": len(intent_texts),
                "embedding_dim": n_svd_intent,
                "features": f"char_wb TF-IDF (2-5g) -> TruncatedSVD({n_svd_intent}d) -> L2 Normalizer + balanced LogisticRegression",
            },
        },
        "leakage_guarantee": (
            "Held-out UCI SMS 20% test split (uci_sms_test_heldout.jsonl) and synthetic test splits "
            "(split=='test') are strictly excluded from all model training."
        ),
    }
    (ARTIFACTS_DIR / "model_card.json").write_text(json.dumps(card, indent=2), encoding="utf-8")
    return card


if __name__ == "__main__":
    info = train_and_save_all()
    print(json.dumps(info, indent=2))
