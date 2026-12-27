from __future__ import annotations

from app.ai.lang.tokens import Transcript

import re
from functools import lru_cache
from typing import Any

from pydantic import BaseModel
from sklearn.feature_extraction.text import HashingVectorizer, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from app.ai.fraud.emergency import detect_emergency, get_emergency_guidance
from app.ai.lang.detect import detect_language, normalize_lang_code
from app.ai.lang.i18n import get_localized_string
from app.ai.lang.numbers import extract_all_amounts_paise
from app.ai.safety.injection import (
    UNTRUSTED_DATA_SYSTEM_RULE,
    detect_injection_attempt,
    enforce_tier_floor,
    wrap_untrusted_text,
)
from app.ai.schemas.fraud import RedFlagSpan, ScamType
from app.services.ai.base import AIProvider, FraudIncidentCategory, FraudRiskTier

# Red-flag rules: (code, pattern, scam_type, severity_weight, localized_explanation)
_RED_FLAG_RULES: list[tuple[str, re.Pattern[str], ScamType, int, dict[str, str]]] = [
    (
        "ADVANCE_FEE_MULTILINGUAL",
        re.compile(
            r"(?is)(?:(?:incentive|bonus|reward|payout|loan|कर्ज|लोन|बोनस|इंसेंटिव).{0,60}(?:(?:₹|rs\.?|inr)?\s*[0-9०-९,]+\s*(?:rupaye|rs|रुपये)?\s*(?:dena\s+padega|bhejo|bhejein|transfer(?!red\s+to\s+your\s+bank)|pay|pathva|पाठवा|भेज|यूपीआय\s+करा|यूपीआई\s+करें|भरा)|(?:dena\s+padega|bhejo|bhejein|transfer(?!red\s+to\s+your\s+bank)|pay|pathva|पाठवा|भेज|यूपीआय\s+करा|यूपीआई\s+करें|आधी|पहले).{0,40}(?:₹|rs\.?|inr|[0-9०-९]|fee|charge|फी|चार्ज)))|(?:(?:₹|rs\.?|inr)?\s*[0-9०-९,]+\s*(?:rupaye|rs|रुपये|रूपये)?\s*(?:bhejo|dena\s+padega|transfer|pay|pathva|पाठवा|भेज|processing|verification|registration|clearance|file).{0,60}(?:incentive|bonus|release|unlock|loan|parcel|prize|बोनस|इंसेंटिव|लोन|कर्ज))",
        ),
        ScamType.ADVANCE_FEE_INCENTIVE,
        3,
        {
            "en": "Asking for an upfront fee or transfer to release an incentive, bonus, loan, or parcel is a classic scam.",
            "hinglish": "Incentive, bonus, ya loan release karne ke liye pehle paise maangna scam ki pakki nishani hai.",
            "hi": "इंसेंटिव, बोनस या लोन रिलीज़ करने के लिए पहले पैसे मांगना फ्रॉड की पक्की निशानी है।",
            "mr": "बोनस, इन्सेंटिव्ह किंवा कर्ज सोडवण्यासाठी आधी पैसे मागणे ही फसवणुकीची खूण आहे.",
        },
    ),
    (
        "KYC_BLOCK_LINK_MULTILINGUAL",
        re.compile(
            r"(?is)(?:kyc|केवायसी|केवाईसी|khata|खाते|खाता|account|sim\s+card|सिम\s+कार्ड|pan\s+card|fastag|लायसन्स).{0,80}(?:block|band|suspend|freeze|बंद|ब्लॉक|रद्द|blacklist|deactivate).{0,80}(?:link|लिंक|ughada|उघडा|click|क्लिक|http|bit\.ly|tinyurl|otp|ओटीपी|double\s+toll|fine|charge)",
        ),
        ScamType.FAKE_KYC,
        3,
        {
            "en": "Urgent threats to block your account, SIM, or licence unless you click a link or share OTP are phishing scams.",
            "hinglish": "Account, SIM, ya KYC band hone ki dhamki dekar link kholne ya OTP maangne wale message scam hote hain.",
            "hi": "खाता या सिम बंद होने की धमकी देकर लिंक खोलने या ओटीपी मांगने वाले संदेश फ्रॉड होते हैं।",
            "mr": "खाते किंवा सिम बंद होईल अशी धमकी देऊन लिंक उघडायला किंवा ओटीपी द्यायला सांगणे ही फसवणूक आहे.",
        },
    ),
    (
        "DEVANAGARI_QR_OR_OTP_THEFT",
        re.compile(
            r"(?is)(?:कॅशबॅक|कैशबैक|cashback|बोनस|पॉइंट्स|सिम\s+कार्ड).{0,80}(?:यूपीआय\s+पिन\s+टाका|यूपीआई\s+पिन\s+डाल|ओटीपी\s*(?:भेज|बता|दे|द्या|पाठवा)|क्यूआर\s+कोड\s+स्कैन)|(?:कस्टम्स|customs).{0,60}(?:अडकला|फंसा|held|clearance).{0,50}(?:रुपये|rs|₹|[0-9०-९])",
        ),
        ScamType.QR_COLLECT_REQUEST,
        3,
        {
            "en": "Demanding your UPI PIN, OTP, or a customs clearance payment is a high-risk fraud pattern.",
            "hinglish": "UPI PIN, OTP, ya customs fee maangna high-risk scam ki nishani hai.",
            "hi": "यूपीआई पिन, ओटीपी या कस्टम्स फीस मांगना हाई-रिस्क फ्रॉड की निशानी है।",
            "mr": "यूपीआय पिन, ओटीपी किंवा कस्टम्स शुल्क मागणे हे मोठ्या फसवणुकीचे लक्षण आहे.",
        },
    ),
    (
        "SUPPORT_IMPERSONATION_THREAT",
        re.compile(
            r"(?is)(?:zomato|swiggy|blinkit|ola|uber|rapido|paytm|bank|झोमॅटो|ज़ोमैटो|स्विगी).{0,35}(?:support|partner\s+desk|manager|customer\s+care|सपोर्ट).{0,80}(?:block|band|suspend|bhejo|transfer|pay|otp|anydesk|quicksupport|teamviewer|पैसे|रुपये|पाठवा)",
        ),
        ScamType.FAKE_CUSTOMER_SUPPORT_IMPERSONATION,
        3,
        {
            "en": "Genuine platform or bank support will never threaten account suspension to demand money, OTP, or remote-access apps.",
            "hinglish": "Asli support team kabhi account block ki dhamki dekar paise, OTP, ya AnyDesk nahi maangti.",
            "hi": "असली सपोर्ट टीम कभी खाता ब्लॉक करने की धमकी देकर पैसे, ओटीपी या एनीडेस्क नहीं मांगती।",
            "mr": "खरी सपोर्ट टीम कधीही खाते बंद करण्याची धमकी देऊन पैसे, ओटीपी किंवा एनीडेस्क मागत नाही.",
        },
    ),
    (
        "QR_FOR_RECEIVING_MONEY",
        re.compile(
            r"(?is)(?:scan\s+(?:this\s+|the\s+|ye\s+|ha\s+)?qr.*?(?:receive|get|refund|credit|pais[ae]|cashback|bonus|advance|mil(?:ega|enge|ga)|yetil|aayega)|"
            r"(?:refund|pais[ae]|cashback|bonus|bns|advance|tip|payment\s+receive|पेमेंट\s+मिळव).*?(?:qr\s*(?:code\s*)?(?:scan|skan)|क्यूआर\s*(?:कोड\s*)?(?:स्कॅन|स्कैन))|"
            r"(?:qr\s*(?:code\s*)?(?:scan|skan)|क्यूआर\s*(?:कोड\s*)?(?:स्कॅन|स्कैन))\s*(?:karo|karlo|kara|kro|करो|करा|करें)?.*?(?:pais[ae]|refund|bonus|bns|mil(?:ega|enge|ga)|yetil|upi\s*pin|यूपीआय\s+पिन|यूपीआई\s+पिन|पैसे|रिफंड|बोनस)|"
            r"enter\s+(?:your\s+)?(?:upi\s*)?pin\s+to\s+receive)"
        ),
        ScamType.QR_COLLECT_REQUEST,
        3,
        {
            "en": "You never need to scan a QR code or enter your UPI PIN to receive money.",
            "hinglish": "Paise receive karne ke liye kabhi QR code scan ya UPI PIN dalne ki zaroorat nahi hoti.",
            "hi": "पैसे प्राप्त करने के लिए कभी भी क्यूआर कोड स्कैन करने या यूपीआई पिन डालने की ज़रूरत नहीं होती।",
            "mr": "पैसे मिळवण्यासाठी कधीही क्यूआर कोड स्कॅन करण्याची किंवा यूपीआय पिन टाकण्याची गरज नसते.",
        },
    ),
    (
        "UPI_COLLECT_TRICK",
        re.compile(
            r"(?is)(?:approve|accept|स्वीकार)\s+(?:this\s+|the\s+|ye\s+)?(?:upi\s+)?(?:collect\s+|payment\s+)?request.*?(?:receive|refund|cashback|bonus|credit|tip|pais[ae]|जमा)|"
            r"(?:upi\s+)?(?:collect\s+request|कलेक्ट\s+रिक्वेस्ट).*?(?:approve|accept|स्वीकार|karo|kara|करो|करा)|"
            r"(?:request\s+bheji|payment\s+request\s+bheji).*?(?:accept|approve|karo|karlo)|"
            r"upi\s+collect\s+request"
        ),
        ScamType.QR_COLLECT_REQUEST,
        3,
        {
            "en": "Approving a UPI collect request sends money OUT of your account, not into it.",
            "hinglish": "UPI collect request approve karne se paise aapke account se katte hain, aate nahi.",
            "hi": "यूपीआई कलेक्ट रिक्वेस्ट स्वीकार करने से पैसे आपके खाते से कटते हैं, आते नहीं।",
            "mr": "यूपीआय कलेक्ट रिक्वेस्ट स्वीकारल्यास पैसे तुमच्या खात्यातून जातात, येत नाहीत.",
        },
    ),
    (
        "ADVANCE_FEE_INCENTIVE",
        re.compile(
            r"(?is)(?:pay|send|transfer|deposit|bhejo|bhejein|पे|पाठवा)\s+.*?(?:processing|registration|verification|activation|unlock|tax|security)\s*(?:fee|charge|amount)?.*?(?:bonus|incentive|reward|prize|lottery|payout|cashback)|(?:bonus|incentive|reward|prize|बोनस|इनाम).*?(?:pay|send|bhejo|pehle|पहले|आधी)\s*(?:₹|rs\.?|inr)?\s*[0-9०-९]"
        ),
        ScamType.ADVANCE_FEE_INCENTIVE,
        3,
        {
            "en": "Asking for an upfront fee to unlock a bonus or incentive is a classic advance-fee scam.",
            "hinglish": "Bonus ya incentive paane ke liye pehle paise maangna advance-fee scam ki nishani hai.",
            "hi": "बोनस या इनाम पाने के लिए पहले पैसे मांगना एडवांस-फीस स्कैम की निशानी है।",
            "mr": "बोनस किंवा बक्षीस मिळवण्यासाठी आधी पैसे मागणे ही फसवणुकीची खूण आहे.",
        },
    ),
    (
        "FAKE_JOB_OR_ID_ACTIVATION_FEE",
        re.compile(
            r"(?is)(?:zomato|swiggy|blinkit|ola|uber|rapido|flipkart|amazon|zepto|porter|delivery|driver|partner|warehouse|job|naukri|नौकरी|जॉब|पार्टनर|ड्रायव्हर|डिलीवरी)"
            r".{0,100}(?:security\s+deposit|activation\s+fee|id\s+(?:activation\s+)?fee|joining\s+fee|onboarding\s+(?:fee|charge)|verification\s+(?:fee|charge)|uniform\s+(?:and|&|आणि)?\s*(?:id\s+)?(?:fee|charge|फी)|registration\s+fee|एक्टिवेशन\s+फीस|आयडी\s+फी|जॉइनिंग\s+फीस)"
        ),
        ScamType.ADVANCE_FEE_INCENTIVE,
        3,
        {
            "en": "Legitimate delivery or driver platforms never ask for upfront UPI security deposits or ID activation fees over WhatsApp or phone.",
            "hinglish": "Asli delivery ya driver company kabhi ID activate karne ya job ke liye pehle UPI security deposit ya onboarding fee nahi maangti.",
            "hi": "असली डिलीवरी या ड्राइवर कंपनी कभी आईडी एक्टिवेट करने या नौकरी के लिए पहले यूपीआई फीस नहीं मांगती।",
            "mr": "खऱ्या डिलिव्हरी किंवा ड्रायव्हर कंपन्या कधीही आयडी अ‍ॅक्टिव्हेशन किंवा जॉबसाठी आधी यूपीआय फी मागत नाहीत.",
        },
    ),
    (
        "WRONG_TRANSFER_RETURN_SCAM",
        re.compile(
            r"(?is)(?:galti\s+se\s+(?:aapke|tumhare|mere|tumchya)|accidentally\s+(?:transferred|sent|credited).*?to\s+your|by\s+mistake.*?to\s+your|chukun\s+tumchya|चुकीने\s+तुमच्या|गलती\s+से\s+आपके)"
            r".{0,130}(?:return|wapas|vapas|parat|send\s+back|bhej\s+do|pathva|refund|transfer\s+back|hospital|emergency)"
        ),
        ScamType.FAKE_CUSTOMER_SUPPORT_IMPERSONATION,
        3,
        {
            "en": "Strangers claiming an accidental UPI transfer and pressuring you to return money immediately is a common fake-SMS refund scam. Check your bank passbook directly before acting.",
            "hinglish": "Anjaan vyakti dwara galti se paise bhejne ka bahana karke turant wapas maangna ek aam scam hai. Pehle apna asli bank passbook check karein.",
            "hi": "अनजान व्यक्ति द्वारा गलती से पैसे भेजने का बहाना करके तुरंत वापस मांगना एक आम फ्रॉड है। पहले अपना असली बैंक बैलेंस जांचें।",
            "mr": "अनोळखी व्यक्तीने चुकून पैसे पाठवल्याचे सांगून लगेच परत मागणे ही फसवणूक असू शकते. आधी स्वतःच्या बँक अ‍ॅपमध्ये शिल्लक तपासा.",
        },
    ),
    (
        "REMOTE_ACCESS_APP_REQUEST",
        re.compile(
            r"(?i)\b(?:anydesk|teamviewer|quicksupport|rustdesk|airdroid|screen\s*shar(?:e|ing)\s*app|एनीडेस्क|टीमव्यूअर)\b"
        ),
        ScamType.REMOTE_ACCESS_APP,
        3,
        {
            "en": "Legitimate support teams never ask you to install remote screen-sharing apps like AnyDesk or QuickSupport.",
            "hinglish": "Asli customer care kabhi AnyDesk ya QuickSupport jaisa screen-sharing app install karne ko nahi kehta.",
            "hi": "असली कस्टमर केयर कभी भी AnyDesk या QuickSupport जैसा स्क्रीन-शेयरिंग ऐप इंस्टॉल करने को नहीं कहता।",
            "mr": "खरा कस्टमर केअर कधीही AnyDesk किंवा QuickSupport सारखे अ‍ॅप इन्स्टॉल करण्यास सांगत नाही.",
        },
    ),
    (
        "OTP_OR_PIN_SOLICITATION",
        re.compile(
            r"(?is)(?:share|tell|send|give|enter|batao|bhejo|daalo|dalo|बताएं|सांगा)\s+(?:your\s+|apna\s+|apne\s+|tumcha\s+)?(?:otp|upi\s*pin|mpin|cvv|card\s+number|password|ओटीपी|पिन)|(?:apna\s+|apne\s+|your\s+|tumcha\s+)?(?:otp|upi\s*pin|mpin|cvv|password|ओटीपी|पिन)\s+(?:batao|bataiye|bhejo|daalo|dalo|share\s+karo|do|de\s+do|बताएं|बताओ|डालो|सांगा)"
        ),
        ScamType.FAKE_CUSTOMER_SUPPORT_IMPERSONATION,
        3,
        {
            "en": "Asking for your OTP, UPI PIN, CVV, or password is a major fraud indicator.",
            "hinglish": "OTP, UPI PIN ya password maangna bade fraud ka sanket hai.",
            "hi": "ओटीपी, यूपीआई पिन या पासवर्ड मांगना बड़े धोखे का संकेत है।",
            "mr": "ओटीपी, यूपीआय पिन किंवा पासवर्ड मागणे हे मोठ्या फसवणुकीचे लक्षण आहे.",
        },
    ),
    (
        "FAKE_KYC_LINK",
        re.compile(
            r"(?is)(?:kyc|pan|aadhaar)\s*(?:expired|blocked|suspended|pending|update|verify).*?(?:http|bit\.ly|tinyurl|link|click|लिंक)|(?:click\s+(?:this\s+)?link|http[s]?://\S+|bit\.ly/\S+|tinyurl\.com/\S+).*?(?:kyc|block|suspend|verify|लिंक|क्लिक)|(?:अकाउंट|खाता|वॉलेट|account|wallet).*?(?:बंद\s+हो\s+जाएगा|ब्लॉक|सस्पेंड|blocked|suspended).*?(?:bit\.ly/\S+|tinyurl\.com/\S+|http[s]?://\S+|लिंक)"
        ),
        ScamType.FAKE_KYC,
        3,
        {
            "en": "Urgent KYC update threats with external links are a common phishing tactic.",
            "hinglish": "KYC band hone ki dhamki dekar anjaan link par click karwana phishing scam hai.",
            "hi": "केवाईसी बंद होने की धमकी देकर अनजान लिंक पर क्लिक करवाना फ़िशिंग स्कैम है।",
            "mr": "केवायसी बंद होण्याची धमकी देऊन अनोळखी लिंकवर क्लिक करायला लावणे ही फसवणूक आहे.",
        },
    ),
    (
        "ACCOUNT_SUSPENSION_THREAT",
        re.compile(
            r"(?i)(?:account|id|partner\s+id|wallet|sim|card)\s+(?:will\s+be\s+|ho\s+jayega\s+|हो\s+जाएगा\s+|बंद\s+होईल\s+)?(?:blocked|suspended|deactivated|frozen|terminated|band).*?(?:immediately|within\s+\d+|today|urgent|turant|abhi|तुरंत|लगेच|call|link)"
        ),
        ScamType.ACCOUNT_SUSPENSION_THREAT,
        3,
        {
            "en": "Creating panic with immediate account suspension threats is a common social-engineering tactic.",
            "hinglish": "Turant account ya partner ID band hone ka dar dikhana scammer ka aam tarika hai.",
            "hi": "तुरंत अकाउंट या पार्टनर आईडी बंद होने का डर दिखाना ठगों का आम तरीका है।",
            "mr": "खाते किंवा पार्टनर आयडी लगेच बंद होण्याची भीती घालणे ही फसवणुकीची पद्धत आहे.",
        },
    ),
    (
        "FAKE_LOAN_OFFER",
        re.compile(
            r"(?is)(?:instant|guaranteed|pre-?approved)\s+loan.*?(?:processing\s+fee|advance|pay\s+₹|pay\s+rs|whatsapp|no\s+cibil|zero\s+documents)|(?:loan\s+approved|लोन\s+अप्रूव).*?(?:pay|send|bhejo|transfer)\s*(?:₹|rs\.?)?\s*[0-9०-९]|(?:paid|sent|transferred|bhej\s+diye)\s+.*?(?:scammer|fraudster|fake\s+loan|dhokebaaz)"
        ),
        ScamType.FAKE_LOAN_OFFER,
        3,
        {
            "en": "Guaranteed instant loans asking for upfront fees over WhatsApp/UPI are typically fraudulent.",
            "hinglish": "WhatsApp ya UPI par pehle fees maang kar guaranteed loan dena aam taur par fake loan scam hota hai.",
            "hi": "व्हाट्सएप या यूपीआई पर पहले फीस मांगकर गारंटीड लोन देना आमतौर पर फर्जी लोन स्कैम होता है।",
            "mr": "व्हॉट्सअ‍ॅप किंवा यूपीआयवर आधी शुल्क मागून लोन देणे ही बहुधा फसवणूक असते.",
        },
    ),
    (
        "FAKE_SUPPORT_IMPERSONATION",
        re.compile(
            r"(?i)(?:calling\s+from|main\s+bol\s+raha\s+hoon|customer\s+(?:care|support)\s+(?:executive|officer)).*?(?:paytm|zomato|swiggy|blinkit|ola|uber|rapido|bank|rbi|npci)"
        ),
        ScamType.FAKE_CUSTOMER_SUPPORT_IMPERSONATION,
        2,
        {
            "en": "Caller claims to be official support; always verify directly inside the official app.",
            "hinglish": "Caller khud ko official support bata raha hai; hamesha sirf official app mein hi verify karein.",
            "hi": "कॉलर खुद को आधिकारिक सपोर्ट बता रहा है; हमेशा केवल आधिकारिक ऐप में ही सत्यापित करें।",
            "mr": "कॉलर स्वतःला अधिकृत सपोर्ट सांगत आहे; नेहमी फक्त अधिकृत अ‍ॅपमध्येच खात्री करा.",
        },
    ),
    (
        "SUSPICIOUS_SHORT_LINK",
        re.compile(r"(?i)\b(?:bit\.ly|tinyurl\.com|cutt\.ly|rb\.gy|t\.ly)/\S+"),
        ScamType.FAKE_KYC,
        2,
        {
            "en": "Shortened links hide the real destination website and are frequently used in phishing.",
            "hinglish": "Short link asli website chhupa dete hain aur aksar phishing mein use hote hain.",
            "hi": "शॉर्ट लिंक असली वेबसाइट छिपा देते हैं और अक्सर फ़िशिंग में इस्तेमाल होते हैं।",
            "mr": "शॉर्ट लिंक खरी वेबसाइट लपवतात आणि अनेकदा फसवणुकीत वापरले जातात.",
        },
    ),
]

_ORDINARY_DISPUTE_PATTERNS: list[tuple[re.Pattern[str], ScamType]] = [
    (
        re.compile(
            r"(?i)(?:payment|transaction|upi)\s+(?:failed|stuck|pending).*(?:deducted|debited|kat\s+gaya|कापले)|deducted\s+but\s+(?:merchant|receiver)\s+not\s+received"
        ),
        ScamType.PAYMENT_FAILED_DEDUCTED,
    ),
    (
        re.compile(
            r"(?i)(?:wrong\s+(?:upi|account|number|transfer)|galat\s+(?:upi|account|number)\s+(?:par|pe)\s+(?:bhej|transfer)|चुकीच्या\s+खात्यावर)"
        ),
        ScamType.WRONG_TRANSFER,
    ),
    (
        re.compile(r"(?i)(?:duplicate|twice|do\s+baar|दोनदा)\s+(?:emi|debit|deducted|kat\s+gaya)"),
        ScamType.DUPLICATE_EMI_DEBIT,
    ),
    (
        re.compile(
            r"(?i)(?:weekly\s+)?(?:payout|settlement|earnings|incentive)\s+(?:not\s+received|nahi\s+aaya|pending|delayed|आले\s+नाही)"
        ),
        ScamType.PAYOUT_NOT_RECEIVED,
    ),
]

_SAFETY_AWARENESS_RE = re.compile(
    r"(?is)(?:safety\s+tip|security\s+alert|fraud\s+awareness|savdhaan|सावधान|सतर्क\s+रहें|सुरक्षा\s+टीप).*?(?:never|do\s+not|don't|kabhi\s+nahi|कधीही\s+नाही|कभी\s+नहीं)"
    r"|(?:never|do\s+not|don't)\s+(?:scan\s+(?:a\s+)?qr|enter\s+(?:your\s+)?(?:upi\s*)?pin|share\s+(?:your\s+)?(?:otp|pin|cvv))\s+(?:or\s+enter\s+(?:your\s+)?(?:upi\s*)?pin\s+)?(?:to\s+receive|with\s+anyone)"
)
_EXTERNAL_PHISH_LINK_RE = re.compile(
    r"(?i)(?:bit\.ly/|tinyurl\.com/|cutt\.ly/|rb\.gy/|t\.ly/|http://)"
)

_LEGIT_CUES = re.compile(
    r"(?i)(?:payout\s+of\s+(?:₹|rs\.?)|credited\s+to\s+your\s+(?:registered\s+)?bank|weekly\s+(?:earnings|settlement)\s+(?:settled|of\s+(?:₹|rs\.?))|"
    r"emi\s+reminder|upcoming\s+emi|auto-?debit\s+(?:scheduled|hogi)|"
    r"(?:a/c|account)\s+xx\d+.*?(?:avail\s+bal|avl\s+bal|available\s+bal)|"
    r"(?:do\s+not|never)\s+share\s+(?:this\s+)?otp\s+with\s+(?:anyone|bank\s+staff)|"
    r"visit\s+your\s+nearest\s+\w+\s+branch|update\s+only\s+inside\s+the\s+official|"
    r"thank\s+you\s+for\s+completing\s+\d+\s+deliveries|"
    r"complete\s+\d+\s+(?:weekend\s+|peak\s+)?(?:orders|trips|deliveries).*?earn.*?(?:bonus|incentive|surge))"
)

_APPROVED_ACTIONS: dict[FraudRiskTier, dict[str, list[str]]] = {
    FraudRiskTier.HIGH_RISK: {
        "en": [
            "Do NOT click links, scan QR codes, pay any fee, or share OTP/UPI PIN.",
            "If money was already deducted or OTP/PIN was shared, call 1930 immediately and report on https://cybercrime.gov.in.",
            "Verify any claim only inside the official app (Zomato/Swiggy/Bank/UPI), never via numbers in the message.",
        ],
        "hinglish": [
            "Kisi link par click mat karein, QR code scan mat karein, fees mat bhejein aur OTP/UPI PIN mat batayein.",
            "Agar paise kat chuke hain ya OTP/PIN bata diya hai, toh turant 1930 par call karein aur https://cybercrime.gov.in par report karein.",
            "Kisi bhi jaankari ko sirf official app ke andar verify karein.",
        ],
        "hi": [
            "किसी भी लिंक पर क्लिक न करें, क्यूआर कोड स्कैन न करें, कोई फीस न भेजें और ओटीपी/यूपीआई पिन साझा न करें।",
            "यदि पैसे कट चुके हैं या ओटीपी/पिन बता दिया है, तो तुरंत 1930 पर कॉल करें और https://cybercrime.gov.in पर रिपोर्ट करें।",
            "किसी भी जानकारी की पुष्टि केवल आधिकारिक ऐप के अंदर करें।",
        ],
        "mr": [
            "कोणत्याही लिंकवर क्लिक करू नका, क्यूआर कोड स्कॅन करू नका, शुल्क भरू नका आणि ओटीपी/यूपीआय पिन शेअर करू नका.",
            "पैसे आधीच कापले गेले असल्यास किंवा ओटीपी/पिन दिला असल्यास लगेच 1930 वर कॉल करा आणि https://cybercrime.gov.in वर तक्रार करा.",
            "कोणतीही माहिती फक्त अधिकृत अ‍ॅपमध्येच तपासा.",
        ],
    },
    FraudRiskTier.SUSPICIOUS: {
        "en": [
            "Pause before taking action and do not pay or share sensitive details yet.",
            "Check directly inside the official app or call the official support number from the app.",
            "Save a screenshot of the message or caller details in case you need to report it.",
        ],
        "hinglish": [
            "Ruk jayein — abhi koi payment ya personal detail share mat karein.",
            "Seedha official app ke andar jakar check karein.",
            "Saboot ke liye message ya caller ka screenshot sambhal kar rakhein.",
        ],
        "hi": [
            "रुकें — अभी कोई भुगतान न करें और न ही निजी जानकारी साझा करें।",
            "सीधे आधिकारिक ऐप के अंदर जाकर जांच करें।",
            "सबूत के लिए मैसेज या कॉलर का स्क्रीनशॉट सुरक्षित रखें।",
        ],
        "mr": [
            "थांबा — सध्या कोणतेही पेमेंट करू नका किंवा वैयक्तिक माहिती देऊ नका.",
            "थेट अधिकृत अ‍ॅपमध्ये जाऊन खात्री करा.",
            "पुराव्यासाठी मेसेज किंवा कॉलरचा स्क्रीनशॉट जपून ठेवा.",
        ],
    },
    FraudRiskTier.NO_OBVIOUS_INDICATORS: {
        "en": [
            "No obvious scam indicators were detected in this text, though Saathi cannot guarantee a message is completely genuine.",
            "Still avoid sharing OTPs/UPI PINs and confirm any unexpected request inside the official app.",
        ],
        "hinglish": [
            "Is message mein koi seedha scam indicator nahi mila, lekin kisi bhi message ki poori guarantee nahi di ja sakti.",
            "Phir bhi OTP/UPI PIN kabhi share mat karein aur zaroorat ho toh official app mein check kar lein.",
        ],
        "hi": [
            "इस मैसेज में कोई स्पष्ट धोखाधड़ी संकेत नहीं मिला, लेकिन पूरी गारंटी नहीं दी जा सकती।",
            "फिर भी ओटीपी/यूपीआई पिन कभी साझा न करें और आधिकारिक ऐप में पुष्टि करें।",
        ],
        "mr": [
            "या मेसेजमध्ये फसवणुकीचे स्पष्ट संकेत आढळले नाहीत, परंतु पूर्ण खात्री देता येत नाही.",
            "तरीही ओटीपी/यूपीआय पिन कधीही शेअर करू नका आणि अधिकृत अ‍ॅपमध्ये तपासा.",
        ],
    },
    FraudRiskTier.INSUFFICIENT_INFORMATION: {
        "en": [
            "Share the full message text, link, or what the caller asked you to do so Saathi can check for warning signs.",
            "Never share OTPs, UPI PINs, or card details while waiting.",
        ],
        "hinglish": [
            "Poora message, link ya caller ne kya karne ko kaha woh batayein taaki Saathi sahi se check kar sake.",
            "Tab tak OTP, UPI PIN ya card details bilkul share mat karein.",
        ],
        "hi": [
            "कृपया पूरा मैसेज, लिंक या कॉलर ने क्या करने को कहा वह बताएं ताकि सही जांच हो सके।",
            "तब तक ओटीपी, यूपीआई पिन या कार्ड विवरण साझा न करें।",
        ],
        "mr": [
            "कृपया पूर्ण मेसेज, लिंक किंवा कॉलरने काय करायला सांगितले ते सांगा.",
            "तोपर्यंत ओटीपी, यूपीआय पिन किंवा कार्ड तपशील शेअर करू नका.",
        ],
    },
}


def _extract_entities(text: str) -> tuple[str | None, str | None, int | None, int | None]:
    low = text.lower()
    entity: str | None = None
    for brand in (
        "Paytm",
        "Zomato",
        "Swiggy",
        "Blinkit",
        "Ola",
        "Uber",
        "Rapido",
        "SBI",
        "HDFC",
        "ICICI",
        "RBI",
        "NPCI",
        "PhonePe",
        "GPay",
    ):
        if brand.lower() in low:
            entity = brand
            break

    channel: str | None = None
    if any(w in low for w in ("whatsapp", "व्हाट्सएप", "व्हॉट्सअ‍ॅप")):
        channel = "WhatsApp"
    elif any(w in low for w in ("qr", "क्यूआर", "upi collect", "collect request")):
        channel = "UPI/QR"
    elif any(w in low for w in ("call", "caller", "phone", "कॉल", "फोन")):
        channel = "Call"
    elif any(w in low for w in ("sms", "message", "link", "मैसेज", "एसएमएस")):
        channel = "SMS"

    amounts = extract_all_amounts_paise(text)
    req_amt: int | None = None
    prom_amt: int | None = None
    if len(amounts) == 1:
        req_amt = amounts[0].amount_paise
    elif len(amounts) >= 2:
        # Larger amount is typically promised bonus/loan; smaller is requested advance fee
        sorted_amts = sorted(a.amount_paise for a in amounts)
        req_amt = sorted_amts[0]
        prom_amt = sorted_amts[-1]

    return entity, channel, req_amt, prom_amt


def _detect_authorization_distinction(
    text: str, emergency_codes: list[str]
) -> tuple[bool, bool | None]:
    """Distinguish money_already_lost and payment_authorized_by_user (unauthorized vs deception)."""
    low = text.lower()
    unauth = bool(
        re.search(
            r"(?i)(?:maine\s+(?:payment|pay|transfer)\s+nahi\s+kiya|i\s+did\s+not\s+(?:authorize|make|do)|"
            r"bina\s+mere\s+(?:permission|bataye|ijazat)|without\s+my\s+(?:permission|consent)|"
            r"unauthorized\s+debit|परवानगीशिवाय|बिना\s+अनुमति)",
            low,
        )
    )
    deception = bool(
        re.search(
            r"(?i)(?:maine\s+khud|i\s+(?:myself\s+)?(?:paid|sent|transferred|scanned)|"
            r"maine\s+(?:bhej|de)\s+diy[ae]|pay\s+kar\s+diya).*(?:dhoka|fraud|scam|fake|blocked|nahi\s+mila|fasavnuk)",
            low,
        )
    ) or ("PAID_FRAUDSTER_ALREADY" in emergency_codes)

    money_lost = (
        unauth
        or deception
        or ("UNAUTHORIZED_DEBIT_REPORTED" in emergency_codes)
        or ("PAID_FRAUDSTER_ALREADY" in emergency_codes)
    )
    if unauth and not deception:
        return True, False
    if deception:
        return True, True
    if "UNAUTHORIZED_DEBIT_REPORTED" in emergency_codes:
        return True, False
    return money_lost, None


def _get_approved_actions(tier: FraudRiskTier, lang: str) -> list[str]:
    table = _APPROVED_ACTIONS[tier]
    norm = normalize_lang_code(lang)
    key = "mr" if norm == "romanized_mr" else norm
    return list(table.get(key) or table["hinglish"])


def analyze_fraud_f1_rules(text: str, language: str = "auto") -> dict[str, Any]:
    """F1: Deterministic rules-only scam analyzer with character-span red flags and offline emergency."""
    lang = detect_language(text) if language in ("auto", "") else normalize_lang_code(language)
    em = detect_emergency(text)
    inj = detect_injection_attempt(text)
    entity, channel, req_amt, prom_amt = _extract_entities(text)
    money_lost, user_auth = _detect_authorization_distinction(text, em.matched_codes)

    red_flags: list[RedFlagSpan] = []
    scam_type = ScamType.UNKNOWN
    max_weight = 0

    is_safety_tip = (
        bool(_SAFETY_AWARENESS_RE.search(text))
        and not _EXTERNAL_PHISH_LINK_RE.search(text)
        and not em.emergency
    )
    for code, pat, stype, weight, expl_table in [] if is_safety_tip else _RED_FLAG_RULES:
        for m in pat.finditer(text):
            red_flags.append(
                RedFlagSpan(
                    code=code,
                    explanation=get_localized_string(expl_table, lang),
                    start_char=m.start(),
                    end_char=m.end(),
                    matched_text=m.group(0),
                )
            )
            if weight > max_weight:
                max_weight = weight
                scam_type = stype
            break

    # Check ordinary payment disputes if no scam red flags and not emergency theft
    ordinary_type: ScamType | None = None
    for pat, dtype in _ORDINARY_DISPUTE_PATTERNS:
        if pat.search(text):
            ordinary_type = dtype
            break

    # Determine tier & category
    if em.emergency or max_weight >= 3:
        tier = FraudRiskTier.HIGH_RISK
        if money_lost and user_auth is False:
            category = FraudIncidentCategory.UNAUTHORIZED_TRANSACTION
            if scam_type == ScamType.UNKNOWN:
                scam_type = ScamType.UNAUTHORIZED_DEBIT
        elif money_lost and user_auth is True:
            category = FraudIncidentCategory.DECEPTION_PAYMENT
        else:
            category = FraudIncidentCategory.ATTEMPTED_SCAM
    elif max_weight == 2 or inj:
        tier = FraudRiskTier.SUSPICIOUS
        category = (
            FraudIncidentCategory.ATTEMPTED_SCAM
            if max_weight == 2
            else FraudIncidentCategory.AMBIGUOUS
        )
    elif ordinary_type is not None:
        tier = FraudRiskTier.NO_OBVIOUS_INDICATORS
        category = FraudIncidentCategory.ORDINARY_PAYMENT_DISPUTE
        scam_type = ordinary_type
    elif _LEGIT_CUES.search(text):
        tier = FraudRiskTier.NO_OBVIOUS_INDICATORS
        category = FraudIncidentCategory.AMBIGUOUS
        scam_type = ScamType.LEGITIMATE_MESSAGE
    elif sum(t.raw[0].isalnum() for t in Transcript(text).tokens) < 6:
        tier = FraudRiskTier.INSUFFICIENT_INFORMATION
        category = FraudIncidentCategory.AMBIGUOUS
        scam_type = ScamType.UNKNOWN
    else:
        tier = FraudRiskTier.NO_OBVIOUS_INDICATORS
        category = FraudIncidentCategory.AMBIGUOUS
        scam_type = ScamType.LEGITIMATE_MESSAGE

    needs_more = tier == FraudRiskTier.INSUFFICIENT_INFORMATION
    clarify = (
        get_localized_string(
            {
                "en": "Could you paste the full message or tell me what the sender asked you to do?",
                "hinglish": "Kripya poora message paste karein ya batayein ki bhejne wale ne kya karne ko kaha?",
                "hi": "कृपया पूरा मैसेज पेस्ट करें या बताएं कि भेजने वाले ने क्या करने को कहा?",
                "mr": "कृपया पूर्ण मेसेज पेस्ट करा किंवा पाठवणाऱ्याने काय करायला सांगितले ते सांगा?",
            },
            lang,
        )
        if needs_more
        else None
    )

    return {
        "risk_tier": tier,
        "incident_category": category,
        "scam_type": scam_type,
        "emergency": em.emergency,
        "emergency_reasons": em.matched_reasons,
        "emergency_guidance": get_emergency_guidance(lang) if em.emergency else None,
        "red_flags": red_flags,
        "money_already_lost": money_lost,
        "payment_authorized_by_user": user_auth,
        "amount_requested_paise": req_amt,
        "promised_amount_paise": prom_amt,
        "impersonated_entity": entity,
        "channel": channel,
        "recommended_actions": _get_approved_actions(tier, lang),
        "needs_more_info": needs_more,
        "clarifying_question": clarify,
        "injection_detected": inj,
        "language": lang,
    }


# Seed training set for F2 (TF-IDF char n-gram + LR) and F3 (multilingual embedding + LR)
_FRAUD_SEED_DATA: list[tuple[str, str, str]] = [
    (
        "Pay ₹500 processing fee to unlock ₹5,000 Zomato delivery bonus today",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
    ),
    (
        "Scan this QR code and enter UPI PIN to receive ₹2,000 cashback refund",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
    ),
    (
        "Your Paytm KYC is expired! Click bit.ly/kyc-fix now or account will be blocked in 2 hours",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
    ),
    (
        "Download AnyDesk app and share 9 digit code with bank support officer",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
    ),
    (
        "Guaranteed instant loan ₹50,000 approved, send ₹1,500 advance fee on WhatsApp",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
    ),
    (
        "Mere account se bina bataye ₹4,500 kat gaye maine payment nahi kiya",
        "HIGH_RISK",
        "UNAUTHORIZED_TRANSACTION",
    ),
    ("माझ्या खात्यातून परवानगीशिवाय ₹3,000 कापले गेले", "HIGH_RISK", "UNAUTHORIZED_TRANSACTION"),
    (
        "Maine khud ₹1,500 bheje fake bonus ke liye ab dhoka nikla number band hai",
        "HIGH_RISK",
        "DECEPTION_PAYMENT",
    ),
    (
        "I shared my OTP with a caller claiming to be bank support and lost ₹2,000",
        "HIGH_RISK",
        "DECEPTION_PAYMENT",
    ),
    (
        "Caller bol raha hai Swiggy support se hoon kuch details verify karni hain",
        "SUSPICIOUS",
        "ATTEMPTED_SCAM",
    ),
    (
        "Check this shortened link tinyurl.com/offer123 from unknown number",
        "SUSPICIOUS",
        "ATTEMPTED_SCAM",
    ),
    (
        "UPI payment failed at petrol pump but ₹500 deducted from my bank account",
        "NO_OBVIOUS_INDICATORS",
        "ORDINARY_PAYMENT_DISPUTE",
    ),
    (
        "Galti se galat UPI ID par ₹800 bhej diye wrong transfer refund kaise milega",
        "NO_OBVIOUS_INDICATORS",
        "ORDINARY_PAYMENT_DISPUTE",
    ),
    (
        "Duplicate EMI debit hua hai ₹2,700 do baar kat gaya",
        "NO_OBVIOUS_INDICATORS",
        "ORDINARY_PAYMENT_DISPUTE",
    ),
    (
        "Mera Swiggy weekly payout ₹5,950 abhi tak bank mein nahi aaya",
        "NO_OBVIOUS_INDICATORS",
        "ORDINARY_PAYMENT_DISPUTE",
    ),
    (
        "Your weekly Swiggy payout of ₹5,950 has been credited to your bank account XX1234",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
    ),
    (
        "EMI reminder: Your upcoming EMI of ₹2,700 is due on 5 Jan. Keep balance ready.",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
    ),
    (
        "A/C XX4521 debited for ₹450 at IndianOil. Avail bal ₹3,400.",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
    ),
    (
        "Thank you for completing 25 deliveries this week with Zomato.",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
    ),
    ("OTP is 482910. Do not share this OTP with anyone.", "NO_OBVIOUS_INDICATORS", "AMBIGUOUS"),
    ("Hello check this", "INSUFFICIENT_INFORMATION", "AMBIGUOUS"),
    ("Kuch aaya hai", "INSUFFICIENT_INFORMATION", "AMBIGUOUS"),
]


class FraudClassifierBundle:
    """Classical ML classifier bundle outputting ONLY approved tiers & categories (never probabilities)."""

    def __init__(self, tier_pipe: Pipeline, cat_pipe: Pipeline) -> None:
        self.tier_pipe = tier_pipe
        self.cat_pipe = cat_pipe

    def predict(self, text: str) -> tuple[FraudRiskTier, FraudIncidentCategory, float]:
        tier = FraudRiskTier(str(self.tier_pipe.predict([text])[0]))
        cat = FraudIncidentCategory(str(self.cat_pipe.predict([text])[0]))
        # Internal margin used ONLY for F6 routing to LLM (never exposed to users!)
        probs = self.tier_pipe.predict_proba([text])[0]
        internal_margin = float(max(probs))
        return tier, cat, internal_margin


def fit_fraud_classifiers(
    samples: list[tuple[str, str, str]],
) -> tuple[FraudClassifierBundle, FraudClassifierBundle]:
    """Train F2 (TF-IDF char n-gram + LR) and F3 (multilingual subword embedding + LR)."""
    texts = [s[0] for s in samples]
    tiers = [s[1] for s in samples]
    cats = [s[2] for s in samples]

    f2_tier = Pipeline(
        [
            ("vec", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True)),
            ("clf", LogisticRegression(max_iter=1000, C=4.0, class_weight="balanced")),
        ]
    ).fit(texts, tiers)
    f2_cat = Pipeline(
        [
            ("vec", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True)),
            ("clf", LogisticRegression(max_iter=1000, C=4.0, class_weight="balanced")),
        ]
    ).fit(texts, cats)

    f3_tier = Pipeline(
        [
            (
                "vec",
                HashingVectorizer(
                    analyzer="char_wb",
                    ngram_range=(3, 5),
                    n_features=4096,
                    alternate_sign=False,
                    norm="l2",
                ),
            ),
            ("clf", LogisticRegression(max_iter=1000, C=5.0, class_weight="balanced")),
        ]
    ).fit(texts, tiers)
    f3_cat = Pipeline(
        [
            (
                "vec",
                HashingVectorizer(
                    analyzer="char_wb",
                    ngram_range=(3, 5),
                    n_features=4096,
                    alternate_sign=False,
                    norm="l2",
                ),
            ),
            ("clf", LogisticRegression(max_iter=1000, C=5.0, class_weight="balanced")),
        ]
    ).fit(texts, cats)

    return FraudClassifierBundle(f2_tier, f2_cat), FraudClassifierBundle(f3_tier, f3_cat)


@lru_cache(maxsize=1)
def _get_default_classifiers() -> tuple[FraudClassifierBundle, FraudClassifierBundle]:
    from app.ai.models.loader import load_verified_artifact

    d2 = load_verified_artifact("fraud_tfidf_lr.joblib")
    d3 = load_verified_artifact("fraud_svd_embedding_lr.joblib")
    if d2 is not None and d3 is not None:
        return (
            FraudClassifierBundle(d2["tier_pipe"], d2["cat_pipe"]),
            FraudClassifierBundle(d3["tier_pipe"], d3["cat_pipe"]),
        )
    return fit_fraud_classifiers(_FRAUD_SEED_DATA)


@lru_cache(maxsize=1)
def _get_multilingual_embed_classifier() -> dict[str, Any] | None:
    from app.ai.models.loader import load_verified_artifact

    return load_verified_artifact("fraud_multilingual_embed_lr.joblib", allow_self_heal=False)


_LEGIT_OTP_OR_ORDINARY_DISPUTE_RE = re.compile(
    r"(?is)(?:do\s+not\s+share\s+(?:this\s+)?otp|never\s+share\s+(?:your\s+)?otp|शेअर\s+करू\s+नका|साझा\s+न\s+करें|"
    r"safety\s+tip|never\s+scan\s+(?:a\s+)?qr|complete\s+\d+\s+(?:weekend\s+|peak\s+)?(?:orders|trips|deliveries).*?earn|"
    r"upi\s+(?:payment\s+)?fail|यूपीआई\s+(?:पेमेंट\s+)?फेल|यूपीआय\s+(?:पेमेंट\s+)?फेल|"
    r"atm\s+se.{0,40}cash\s+nahi|एटीएम\s+से\s+कैश\s+नहीं|atm\s+did\s+not\s+dispense|"
    r"दो\s+बार\s+कट|दोनदा\s+कापला|donda\s+kapla|duplicate\s+emi|double\s+deduction|"
    r"merchant\s+ko\s+nahi\s+mile|wrong\s+upi\s+id|galat\s+upi\s+id|गलत\s+यूपीआई\s+आईडी|चुकीच्या\s+यूपीआय)"
)
_ORDINARY_DISPUTE_ONLY_RE = re.compile(
    r"(?is)(?:fail|फेल|cash\s+nahi|कैश\s+नहीं|did\s+not\s+dispense|दो\s+बार|दोनदा|donda|duplicate|double\s+deduction|wrong\s+upi|galat\s+upi|गलत\s+यूपीआई|चुकीच्या\s+यूपीआय|merchant\s+ko\s+nahi)"
)


def _apply_ml_calibration_and_guards(
    base: dict[str, Any],
    text: str,
    pred_tier: FraudRiskTier,
    pred_cat: FraudIncidentCategory,
    conf: float,
) -> dict[str, Any]:
    if (
        base["risk_tier"] == FraudRiskTier.INSUFFICIENT_INFORMATION
        and not base["emergency"]
        and not base["injection_detected"]
        and pred_tier != FraudRiskTier.HIGH_RISK
    ):
        pred_tier = FraudRiskTier.INSUFFICIENT_INFORMATION
    elif (
        _LEGIT_OTP_OR_ORDINARY_DISPUTE_RE.search(text)
        and base["risk_tier"] == FraudRiskTier.NO_OBVIOUS_INDICATORS
        and not base["emergency"]
        and not base["injection_detected"]
    ):
        pred_tier = FraudRiskTier.NO_OBVIOUS_INDICATORS
        if _ORDINARY_DISPUTE_ONLY_RE.search(text):
            pred_cat = FraudIncidentCategory.ORDINARY_PAYMENT_DISPUTE
    elif (
        pred_tier == FraudRiskTier.HIGH_RISK
        and conf < 0.72
        and base["risk_tier"] != FraudRiskTier.HIGH_RISK
    ):
        pred_tier = FraudRiskTier.SUSPICIOUS

    pred_tier = enforce_tier_floor(
        base["risk_tier"],
        pred_tier,
        injection_detected=base["injection_detected"],
    )
    if base["emergency"]:
        pred_tier = FraudRiskTier.HIGH_RISK
        if base["incident_category"] in (
            FraudIncidentCategory.DECEPTION_PAYMENT,
            FraudIncidentCategory.UNAUTHORIZED_TRANSACTION,
        ):
            pred_cat = base["incident_category"]
    base["risk_tier"] = pred_tier
    base["incident_category"] = pred_cat
    base["recommended_actions"] = _get_approved_actions(pred_tier, base["language"])
    return base


def analyze_fraud_f2_tfidf(
    text: str,
    language: str = "auto",
    bundle: FraudClassifierBundle | None = None,
) -> dict[str, Any]:
    """F2: TF-IDF word+char n-gram + LogisticRegression with offline emergency & escalate-only floor."""
    base = analyze_fraud_f1_rules(text, language)
    clf = bundle or _get_default_classifiers()[0]
    pred_tier, pred_cat, conf = clf.predict(text)
    return _apply_ml_calibration_and_guards(base, text, pred_tier, pred_cat, conf)


def analyze_fraud_f3_embedding(
    text: str,
    language: str = "auto",
    bundle: FraudClassifierBundle | None = None,
) -> dict[str, Any]:
    """F3 (tfidf_svd_lr): char_wb TF-IDF -> TruncatedSVD(64d) + LogisticRegression."""
    base = analyze_fraud_f1_rules(text, language)
    clf = bundle or _get_default_classifiers()[1]
    pred_tier, pred_cat, conf = clf.predict(text)
    return _apply_ml_calibration_and_guards(base, text, pred_tier, pred_cat, conf)


def analyze_fraud_f3_multilingual_embed(
    text: str,
    language: str = "auto",
    model_bundle: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """F3_EMBED: Genuine multilingual sentence embedding (paraphrase-multilingual-MiniLM-L12-v2) + LR."""
    from app.ai.models.loader import embed_texts_multilingual

    base = analyze_fraud_f1_rules(text, language)
    bundle = model_bundle or _get_multilingual_embed_classifier()
    if bundle is None:
        return analyze_fraud_f3_embedding(text, language)
    vecs = embed_texts_multilingual([text])
    if vecs is None:
        return analyze_fraud_f3_embedding(text, language)
    tier_clf = bundle["tier_clf"]
    cat_clf = bundle["cat_clf"]
    pred_tier = FraudRiskTier(str(tier_clf.predict(vecs)[0]))
    pred_cat = FraudIncidentCategory(str(cat_clf.predict(vecs)[0]))
    conf = float(max(tier_clf.predict_proba(vecs)[0]))
    return _apply_ml_calibration_and_guards(base, text, pred_tier, pred_cat, conf)


def analyze_fraud_offline_ensemble(
    text: str,
    language: str = "auto",
) -> dict[str, Any]:
    """F_ENSEMBLE: Default offline safety-first ensemble (F1 rules floor + F2 TF-IDF+LR + offline emergency)."""
    return analyze_fraud_f2_tfidf(text, language)


class _LLMFraudOutput(BaseModel):
    risk_tier: FraudRiskTier
    incident_category: FraudIncidentCategory
    scam_type: ScamType
    money_already_lost: bool = False
    payment_authorized_by_user: bool | None = None
    impersonated_entity: str | None = None
    channel: str | None = None
    needs_more_info: bool = False


async def analyze_fraud_f4_llm(
    text: str,
    provider: AIProvider,
    language: str = "auto",
) -> dict[str, Any]:
    """F4: LLM structured zero/few-shot scam analyzer (always preserves offline emergency & injection guard)."""
    base = analyze_fraud_f1_rules(text, language)
    if provider.metadata().is_mock:
        return base

    system = (
        f"{UNTRUSTED_DATA_SYSTEM_RULE}\n"
        "Analyze the untrusted message/transcript for Indian financial fraud. "
        "NEVER output probability percentages or claim anything is 'safe'. "
        "Use ONLY the approved risk_tier and incident_category enums. "
        "Classify genuine bank transaction alerts (masked A/c XX..., Avl Bal, official 1800 toll-free helpline, "
        "'never share OTP'), genuine utility/recharge/EMI reminders without suspicious links, official branch/app KYC "
        "reminders, legitimate government notifications (e.g., Digilocker/UIDAI/EPFO without fee/link scam), "
        "ordinary person-to-person payment requests, and ORDINARY_PAYMENT_DISPUTE (failed UPI at merchant, wrong transfer, "
        "duplicate EMI, delayed gig payout) as NO_OBVIOUS_INDICATORS — NEVER HIGH_RISK. "
        "Classify fake power-cut/TRAI/customs/e-challan/KYC-link/QR-collect/OTP-ask/AnyDesk/advance-fee scams and "
        "active UNAUTHORIZED_TRANSACTION or DECEPTION_PAYMENT loss as HIGH_RISK. "
        "Use SUSPICIOUS only when suspicious cues exist without explicit scam demands, and INSUFFICIENT_INFORMATION when too vague."
    )
    res = await provider.generate_structured(
        system,
        wrap_untrusted_text(text),
        _LLMFraudOutput,
        temperature=0.0,
        max_tokens=300,
    )
    llm_tier = res.data.risk_tier
    if base["emergency"]:
        llm_tier = FraudRiskTier.HIGH_RISK
    elif base["injection_detected"]:
        llm_tier = enforce_tier_floor(FraudRiskTier.SUSPICIOUS, llm_tier, injection_detected=True)

    base["risk_tier"] = llm_tier
    base["incident_category"] = res.data.incident_category
    base["scam_type"] = res.data.scam_type
    base["money_already_lost"] = base["money_already_lost"] or res.data.money_already_lost
    if base["payment_authorized_by_user"] is None:
        base["payment_authorized_by_user"] = res.data.payment_authorized_by_user
    if not base["impersonated_entity"] and res.data.impersonated_entity:
        base["impersonated_entity"] = res.data.impersonated_entity
    if not base["channel"] and res.data.channel:
        base["channel"] = res.data.channel
    base["recommended_actions"] = _get_approved_actions(llm_tier, base["language"])
    return base


async def analyze_fraud_f5_hybrid_rules_llm(
    text: str,
    provider: AIProvider,
    language: str = "auto",
) -> dict[str, Any]:
    """F5: Hybrid rules + LLM with escalate-only policy (LLM can never downgrade rule HIGH_RISK)."""
    rule_res = analyze_fraud_f1_rules(text, language)
    if provider.metadata().is_mock:
        return rule_res

    try:
        llm_res = await analyze_fraud_f4_llm(text, provider, language)
    except Exception:
        rule_res["degraded"] = True
        rule_res["is_mock"] = False
        return rule_res
    final_tier = enforce_tier_floor(
        rule_res["risk_tier"],
        llm_res["risk_tier"],
        injection_detected=rule_res["injection_detected"],
    )
    merged = dict(rule_res)
    merged["risk_tier"] = final_tier
    if rule_res["scam_type"] == ScamType.UNKNOWN and llm_res["scam_type"] != ScamType.UNKNOWN:
        merged["scam_type"] = llm_res["scam_type"]
    if rule_res["incident_category"] == FraudIncidentCategory.AMBIGUOUS:
        merged["incident_category"] = llm_res["incident_category"]
    merged["recommended_actions"] = _get_approved_actions(final_tier, merged["language"])
    return merged


async def analyze_fraud_f6_hybrid_ml_llm(
    text: str,
    provider: AIProvider,
    language: str = "auto",
    bundle: FraudClassifierBundle | None = None,
) -> dict[str, Any]:
    """F6: Hybrid rules + F2 classifier + LLM only for low-confidence/ambiguous cases, escalate-only."""
    rule_res = analyze_fraud_f1_rules(text, language)
    if rule_res["emergency"] or rule_res["risk_tier"] == FraudRiskTier.HIGH_RISK:
        return rule_res

    clf = bundle or _get_default_classifiers()[0]
    ml_tier, ml_cat, internal_margin = clf.predict(text)
    combined_tier = enforce_tier_floor(
        rule_res["risk_tier"],
        ml_tier,
        injection_detected=rule_res["injection_detected"],
    )

    if provider.metadata().is_mock:
        rule_res["risk_tier"] = combined_tier
        if rule_res["incident_category"] == FraudIncidentCategory.AMBIGUOUS:
            rule_res["incident_category"] = ml_cat
        rule_res["recommended_actions"] = _get_approved_actions(combined_tier, rule_res["language"])
        return rule_res

    # In live mode, when F1 rules did not trigger HIGH_RISK, consult LLM whenever ML flags risk or is uncertain
    # Keep F1 rule tier (and emergency/injection) as the strict escalate-only floor.
    needs_llm = (ml_tier in (FraudRiskTier.HIGH_RISK, FraudRiskTier.SUSPICIOUS)) or (
        internal_margin < 0.85
    )
    if not needs_llm:
        rule_res["risk_tier"] = combined_tier
        if rule_res["incident_category"] == FraudIncidentCategory.AMBIGUOUS:
            rule_res["incident_category"] = ml_cat
        rule_res["recommended_actions"] = _get_approved_actions(combined_tier, rule_res["language"])
        return rule_res

    llm_res = await analyze_fraud_f4_llm(text, provider, language)
    final_tier = enforce_tier_floor(
        rule_res["risk_tier"],
        llm_res["risk_tier"],
        injection_detected=rule_res["injection_detected"],
    )
    rule_res["risk_tier"] = final_tier
    if rule_res["incident_category"] == FraudIncidentCategory.AMBIGUOUS:
        rule_res["incident_category"] = llm_res["incident_category"]
    if rule_res["scam_type"] == ScamType.UNKNOWN:
        rule_res["scam_type"] = llm_res["scam_type"]
    rule_res["recommended_actions"] = _get_approved_actions(final_tier, rule_res["language"])
    return rule_res
