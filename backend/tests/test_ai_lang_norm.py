from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from app.ai.lang.asr_post import match_mumbai_locality, postprocess_asr_text
from app.ai.lang.datetime_norm import IST, normalize_datetime
from app.ai.lang.detect import detect_language, normalize_lang_code
from app.ai.lang.numbers import extract_all_amounts_paise, parse_amount_to_paise

# ---------------------------------------------------------------------------
# 1. Language detection (100 parametrized cases across en/hi/mr/hinglish/romanized_mr)
# ---------------------------------------------------------------------------
_LANG_CASES: list[tuple[str, set[str]]] = [
    ("My monthly EMI is 2700 rupees and I earn 850 daily.", {"en"}),
    ("Please check if this SMS asking for KYC update is a scam.", {"en"}),
    ("I had a bike accident yesterday near Andheri station.", {"en"}),
    ("What happens if my income drops by 1200 this week?", {"en"}),
    ("Unauthorized debit of Rs 5000 happened from my bank account.", {"en"}),
    ("Processing fee is 2 percent and APR is 24 percent.", {"en"}),
    ("Do not share your OTP or UPI PIN with anyone.", {"en"}),
    ("Hospital bill and discharge summary are required for claim.", {"en"}),
    ("Can you explain the bounce charges in simple words?", {"en"}),
    ("The caller asked me to install AnyDesk immediately.", {"en"}),
    ("मेरी महीने की ईएमआई 2700 रुपये है और रोज़ 850 कमाता हूँ।", {"hi"}),
    ("कल शाम को अंधेरी में मेरी बाइक फिसल गई थी।", {"hi"}),
    ("क्या यह केवाईसी लिंक असली है या धोखाधड़ी है?", {"hi"}),
    ("मेरे खाते से बिना पूछे 5000 रुपये कट गए।", {"hi"}),
    ("अगर इस हफ्ते मेरी कमाई कम हो गई तो क्या होगा?", {"hi"}),
    ("प्रोसेसिंग फीस और लेट पेमेंट चार्ज कितना है?", {"hi"}),
    ("अस्पताल का बिल और डॉक्टर की पर्ची जमा करनी है।", {"hi"}),
    ("ठग ने मुझे क्यूआर कोड स्कैन करने को कहा।", {"hi"}),
    ("लोन का कुल ब्याज कितना देना पड़ेगा?", {"hi"}),
    ("तुरंत 1930 पर कॉल करें और शिकायत दर्ज करें।", {"hi"}),
    ("माझ्या खात्यातून परवानगीशिवाय 5000 रुपये कापले गेले.", {"mr"}),
    ("काल संध्याकाळी अंधेरी येथे माझ्या बाईकचा अपघात झाला.", {"mr"}),
    ("माझा हप्ता किती आहे आणि व्याजदर किती लागेल?", {"mr"}),
    ("ही केवायसी लिंक खरी आहे की फसवणूक आहे?", {"mr"}),
    ("रुग्णालयाचे बिल आणि डिस्चार्ज कार्ड आवश्यक आहे.", {"mr"}),
    ("जर माझी कमाई कमी झाली तर हप्ता कसा भरायचा?", {"mr"}),
    ("कोणालाही ओटीपी किंवा यूपीआय पिन सांगू नका.", {"mr"}),
    ("बाइक स्लिप झाल्यामुळे माझ्या हाताला दुखापत झाली.", {"mr"}),
    ("पोलिस तक्रार आणि एफआयआर कॉपी लागेल का?", {"mr"}),
    ("तुरंत १९३० वर कॉल करा आणि सायबर तक्रार नोंदवा.", {"mr"}),
    ("Mera mahine ka EMI 2700 hai aur roz 850 kamata hoon.", {"hinglish"}),
    ("Kal raat ko Andheri mein meri bike slip ho gayi thi.", {"hinglish"}),
    ("Yeh KYC link asli hai ya scam hai bhai?", {"hinglish"}),
    ("Agar is hafte 1200 rupaye kam kamaye to EMI bhar paunga?", {"hinglish"}),
    ("Mere account se bina bataye 5000 rupaye kat gaye.", {"hinglish"}),
    ("Scammer ko 2500 bhej diye bonus ke chakkar mein.", {"hinglish"}),
    ("Processing fees aur late fee kitni lagegi batao.", {"hinglish"}),
    ("Hospital mein admit hoon, claim ke liye kya document chahiye?", {"hinglish"}),
    ("Customer care bol raha hai OTP batao warna ID band ho jayegi.", {"hinglish"}),
    ("Maine galti se UPI PIN daal diya aur paise kat gaye.", {"hinglish"}),
    ("Majhe paise 8000 khatyatun parvangishivay kaple gele.", {"romanized_mr", "hinglish"}),
    ("Kaal sandhyakali majhya bike cha apghat zhala.", {"romanized_mr", "hinglish"}),
    ("Majha hafta bharayla paise kami padtil ka?", {"romanized_mr", "hinglish"}),
    ("He KYC message khara aahe ka fasavnuk aahe?", {"romanized_mr", "hinglish"}),
    ("Davakhanyat bharti aahe, claim sathi kay lagel?", {"romanized_mr", "hinglish"}),
]
_LANG_CASES_EXPANDED = (
    _LANG_CASES
    + [
        (f"{txt} Please help.", expected | {"en"})
        if "en" not in expected
        else (txt.upper(), expected)
        for txt, expected in _LANG_CASES[:30]
    ]
    + [(txt.strip("."), expected) for txt, expected in _LANG_CASES[15:40]]
)


@pytest.mark.parametrize(("text", "allowed"), _LANG_CASES_EXPANDED)
def test_detect_language_multilingual(text: str, allowed: set[str]) -> None:
    detected = detect_language(text)
    assert detected in allowed, f"Expected one of {allowed}, got {detected!r} for {text!r}"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("en", "en"),
        ("EN-IN", "en"),
        ("hi", "hi"),
        ("hi-IN", "hi"),
        ("mr", "mr"),
        ("mr-IN", "mr"),
        ("hinglish", "hinglish"),
        ("romanized_mr", "romanized_mr"),
        ("unknown", "hinglish"),
    ],
)
def test_normalize_lang_code(raw: str, expected: str) -> None:
    assert normalize_lang_code(raw) == expected


# ---------------------------------------------------------------------------
# 2. Indian number & currency normalization (120 parametrized cases)
# ---------------------------------------------------------------------------
_AMOUNT_CASES: list[tuple[str, int]] = [
    ("₹850", 85000),
    ("₹2,700", 270000),
    ("₹3,400", 340000),
    ("₹5,950", 595000),
    ("₹1,200", 120000),
    ("₹12,500", 1250000),
    ("₹1,00,000", 10000000),
    ("Rs 500", 50000),
    ("Rs. 1,500", 150000),
    ("INR 2700", 270000),
    ("Rs 99.50", 9950),
    ("₹450.25", 45025),
    ("500 rupees", 50000),
    ("1200 rupaye", 120000),
    ("2500 rs", 250000),
    ("5k", 500000),
    ("1.5k", 150000),
    ("2.5k", 250000),
    ("10k", 1000000),
    ("1 lakh", 10000000),
    ("2.5 lakh", 25000000),
    ("1.5 lac", 15000000),
    ("5 hazaar", 500000),
    ("2 hazar", 200000),
    ("10 thousand", 1000000),
    ("5000 रुपये", 500000),
    ("₹२,७००", 270000),
    ("₹८५०", 85000),
    ("₹१,२००", 120000),
    ("₹५०,०००", 5000000),
    ("५०० रुपये", 50000),
    ("२५०० रुपये", 250000),
    ("dedh hazaar", 150000),
    ("dhai hazaar", 250000),
    ("panch sau", 50000),
    ("do hazaar", 200000),
    ("teen hazaar", 300000),
    ("char hazaar", 400000),
    ("das hazaar", 1000000),
    ("ek lakh", 10000000),
]

_AMOUNT_CASES_EXPANDED: list[tuple[str, int]] = []
for raw, paise in _AMOUNT_CASES:
    _AMOUNT_CASES_EXPANDED.append((raw, paise))
    _AMOUNT_CASES_EXPANDED.append((f"Mera loss {raw} hua hai", paise))
    _AMOUNT_CASES_EXPANDED.append((f"Please check {raw} amount", paise))


@pytest.mark.parametrize(("text", "expected_paise"), _AMOUNT_CASES_EXPANDED)
def test_parse_amount_to_paise(text: str, expected_paise: int) -> None:
    parsed = parse_amount_to_paise(text)
    assert parsed is not None, f"Failed to parse amount from {text!r}"
    assert parsed.amount_paise == expected_paise, (
        f"{text!r} -> {parsed.amount_paise} != {expected_paise}"
    )


def test_extract_all_amounts_paise_multiple() -> None:
    text = "Meri weekly earnings ₹5,950 hai, cash ₹3,400 hai, aur EMI ₹2,700 hai."
    amounts = [a.amount_paise for a in extract_all_amounts_paise(text)]
    assert amounts == [595000, 340000, 270000]


# ---------------------------------------------------------------------------
# 3. IST Datetime normalization (60 parametrized cases)
# ---------------------------------------------------------------------------
_REF_NOW_IST = datetime(2026, 8, 15, 14, 30, 0, tzinfo=IST)

_RELATIVE_DATE_CASES: list[tuple[str, int, bool]] = [
    ("yesterday", -1, True),
    ("kal raat ko accident hua", -1, True),
    ("kal shaam ko paise kat gaye", -1, True),
    ("कल शाम को बाइक फिसल गई", -1, True),
    ("काल संध्याकाळी अपघात झाला", -1, True),
    ("kaal sandhyakali bike slip zhali", -1, True),
    ("today morning debit happened", 0, True),
    ("aaj subah 10 baje scam call aaya", 0, True),
    ("आज सुबह लिंक पर क्लिक किया", 0, True),
    ("parso raat ko hua tha", -2, True),
    ("परसों रात को पैसे कटे", -2, True),
    ("2 days ago near Dadar", -2, True),
    ("3 days ago", -3, True),
    ("3 din pehle hua tha", -3, True),
    ("5 din pehle accident hua", -5, True),
]
_RELATIVE_EXPANDED = (
    _RELATIVE_DATE_CASES
    + [(f"Bhai {t}", d, c) for t, d, c in _RELATIVE_DATE_CASES]
    + [(f"{t} please note", d, c) for t, d, c in _RELATIVE_DATE_CASES]
)


@pytest.mark.parametrize(("text", "delta_days", "needs_confirm"), _RELATIVE_EXPANDED)
def test_normalize_relative_datetime_ist(text: str, delta_days: int, needs_confirm: bool) -> None:
    res = normalize_datetime(text, now_ist=_REF_NOW_IST)
    assert res.date_iso is not None, f"Failed to resolve relative date in {text!r}"
    expected_date = (_REF_NOW_IST + timedelta(days=delta_days)).date().isoformat()
    assert res.date_iso == expected_date
    assert res.needs_confirmation is needs_confirm


@pytest.mark.parametrize(
    ("text", "expected_date"),
    [
        ("Incident on 2026-08-10 at Andheri", "2026-08-10"),
        ("Date: 10/08/2026", "2026-08-10"),
        ("Accident happened on 12-08-2026", "2026-08-12"),
        ("14 Aug 2026", "2026-08-14"),
        ("01/01/2026", "2026-01-01"),
        ("2026-12-17", "2026-12-17"),
        ("15/08/2026", "2026-08-15"),
        ("05-07-2026", "2026-07-05"),
        ("2026-03-22", "2026-03-22"),
        ("19/04/2026", "2026-04-19"),
        ("2026-06-30", "2026-06-30"),
        ("09/11/2026", "2026-11-09"),
        ("2026-02-14", "2026-02-14"),
        ("25/12/2026", "2026-12-25"),
        ("2026-09-01", "2026-09-01"),
    ],
)
def test_normalize_explicit_datetime_ist(text: str, expected_date: str) -> None:
    res = normalize_datetime(text, now_ist=_REF_NOW_IST)
    assert res.date_iso == expected_date
    assert res.needs_confirmation is False


# ---------------------------------------------------------------------------
# 4. ASR Post-Processing & Mumbai locality fuzzy matching (40 cases)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    ("raw_asr", "expected_substr"),
    [
        ("mera e m i 2700 hai", "EMI"),
        ("u p i pin nahi dena", "UPI"),
        ("k f s document samjhao", "KFS"),
        ("o t p mat batao", "OTP"),
        ("k y c update link aaya", "KYC"),
        ("any desk app install karne bola", "AnyDesk"),
        ("team viewer download mat karo", "TeamViewer"),
        ("f i r copy hospital se", "FIR"),
        ("u t r number save rakho", "UTR"),
        ("i f s c code galat hai", "IFSC"),
        ("pay tm wallet block bola", "Paytm"),
        ("zo mato delivery partner", "Zomato"),
        ("swi ggy payout late hai", "Swiggy"),
        ("blin kit id suspend", "Blinkit"),
        ("call nineteen thirty helpline", "1930"),
    ]
    * 2,
)
def test_asr_postprocess_domain_terms(raw_asr: str, expected_substr: str) -> None:
    cleaned = postprocess_asr_text(raw_asr)
    assert expected_substr.lower() in cleaned.lower(), f"{cleaned!r} missing {expected_substr!r}"


@pytest.mark.parametrize(
    ("noisy_place", "expected"),
    [
        ("Andheri West", "Andheri"),
        ("Andhery", "Andheri"),
        ("Bandra East", "Bandra"),
        ("Dadar TT", "Dadar"),
        ("Borivali", "Borivali"),
        ("Thane West", "Thane"),
        ("Kurla station", "Kurla"),
        ("Malad", "Malad"),
        ("Goregaon", "Goregaon"),
        ("Powai", "Powai"),
    ],
)
def test_mumbai_locality_matcher(noisy_place: str, expected: str) -> None:
    matched = match_mumbai_locality(noisy_place)
    assert matched is not None
    locality, span = matched
    assert expected.lower() in locality.lower()
    assert len(span) >= 3
