from __future__ import annotations

from pydantic import BaseModel

from app.ai.lang.detect import normalize_lang_code
from app.ai.schemas.fraud import QuizOption, QuizQuestion
from app.services.ai.base import AIProvider, AIProviderUnavailableError

_STATIC_QUIZ_BANK: dict[str, list[QuizQuestion]] = {
    "en": [
        QuizQuestion(
            id="q_qr_en",
            scam_type="qr_collect_request",
            question="A caller says you won a ₹3,000 delivery bonus and asks you to scan a QR code and enter your UPI PIN to receive it. What should you do?",
            options=[
                QuizOption(id="a", text="Scan the QR and enter the PIN quickly"),
                QuizOption(
                    id="b",
                    text="Refuse and disconnect — you never enter a UPI PIN to receive money",
                ),
                QuizOption(id="c", text="Share your OTP instead of scanning"),
                QuizOption(id="d", text="Send ₹10 first to test"),
            ],
            correct_option_id="b",
            explanation="Entering your UPI PIN or scanning a payment QR always sends money OUT of your account, never into it.",
        ),
        QuizQuestion(
            id="q_anydesk_en",
            scam_type="remote_access_app",
            question="Someone claiming to be delivery partner support asks you to install AnyDesk to fix a payout delay. What is the safest response?",
            options=[
                QuizOption(id="a", text="Install AnyDesk and read out the code"),
                QuizOption(
                    id="b",
                    text="Do not install any screen-sharing app; check payout status only inside the official partner app",
                ),
                QuizOption(id="c", text="Send them a photo of your debit card"),
                QuizOption(id="d", text="Give them your bank password"),
            ],
            correct_option_id="b",
            explanation="Remote-access apps let scammers view your screen and OTPs. Official support never asks for them.",
        ),
        QuizQuestion(
            id="q_1930_en",
            scam_type="unauthorized_debit",
            question="If ₹4,000 is debited from your bank account without your permission, what should you do first?",
            options=[
                QuizOption(id="a", text="Wait 7 days to see if it returns"),
                QuizOption(id="b", text="Search Google for a random customer care number"),
                QuizOption(
                    id="c",
                    text="Call 1930 immediately, report on cybercrime.gov.in, and contact your bank via its official app/card-back number",
                ),
                QuizOption(id="d", text="Share your OTP with the caller who offers a refund"),
            ],
            correct_option_id="c",
            explanation="Calling 1930 quickly increases the chance of freezing the fraudulent transfer before it is withdrawn.",
        ),
    ],
    "hinglish": [
        QuizQuestion(
            id="q_qr_hi_en",
            scam_type="qr_collect_request",
            question="Koi caller kehta hai ki aapko ₹3,000 delivery bonus mila hai aur paise paane ke liye QR code scan karke UPI PIN daalo. Aap kya karenge?",
            options=[
                QuizOption(id="a", text="Turant QR scan karke UPI PIN daal denge"),
                QuizOption(
                    id="b",
                    text="Mana karke call kaat denge — paise receive karne ke liye kabhi UPI PIN nahi dalte",
                ),
                QuizOption(id="c", text="QR ke badle OTP bata denge"),
                QuizOption(id="d", text="Test karne ke liye ₹10 bhej denge"),
            ],
            correct_option_id="b",
            explanation="UPI PIN dalne ya QR scan karne se paise aapke account se katte hain, aate nahi.",
        ),
        QuizQuestion(
            id="q_anydesk_hi_en",
            scam_type="remote_access_app",
            question="Koi khud ko partner support batakar payout theek karne ke liye AnyDesk install karne ko kehta hai. Sahi kadam kya hai?",
            options=[
                QuizOption(id="a", text="AnyDesk install karke 9-digit code bata dena"),
                QuizOption(
                    id="b",
                    text="Koi screen-sharing app install mat karein; sirf official partner app mein payout check karein",
                ),
                QuizOption(id="c", text="Apne debit card ki photo bhej dena"),
                QuizOption(id="d", text="Bank password bata dena"),
            ],
            correct_option_id="b",
            explanation="Screen-sharing apps se scammer aapki screen aur OTP dekh sakta hai. Asli support kabhi yeh nahi maangta.",
        ),
        QuizQuestion(
            id="q_1930_hi_en",
            scam_type="unauthorized_debit",
            question="Agar aapke account se bina ijazat ₹4,000 kat jayein, toh sabse pehle kya karna chahiye?",
            options=[
                QuizOption(id="a", text="7 din intezaar karna"),
                QuizOption(id="b", text="Google par anjaan customer care number dhundhna"),
                QuizOption(
                    id="c",
                    text="Turant 1930 par call karna, cybercrime.gov.in par report karna aur official bank number par sampark karna",
                ),
                QuizOption(id="d", text="Refund bolne wale caller ko OTP batana"),
            ],
            correct_option_id="c",
            explanation="Jaldi 1930 par call karne se fraud ka paisa freeze hone ka mauka badh jata hai.",
        ),
    ],
    "hi": [
        QuizQuestion(
            id="q_qr_hi",
            scam_type="qr_collect_request",
            question="कोई कॉलर कहता है कि आपको ₹3,000 डिलीवरी बोनस मिला है और पैसे पाने के लिए क्यूआर कोड स्कैन कर यूपीआई पिन डालें। आप क्या करेंगे?",
            options=[
                QuizOption(id="a", text="तुरंत क्यूआर स्कैन कर पिन डाल देंगे"),
                QuizOption(id="b", text="मना कर कॉल काट देंगे — पैसे पाने के लिए कभी यूपीआई पिन नहीं डालते"),
                QuizOption(id="c", text="ओटीपी साझा कर देंगे"),
                QuizOption(id="d", text="₹10 भेजकर जांच करेंगे"),
            ],
            correct_option_id="b",
            explanation="क्यूआर स्कैन करने या यूपीआई पिन डालने से पैसे खाते से कटते हैं, आते नहीं।",
        ),
        QuizQuestion(
            id="q_anydesk_hi",
            scam_type="remote_access_app",
            question="कोई खुद को सपोर्ट अधिकारी बताकर AnyDesk ऐप इंस्टॉल करने को कहे तो क्या करें?",
            options=[
                QuizOption(id="a", text="ऐप इंस्टॉल कर कोड बता दें"),
                QuizOption(id="b", text="ऐसा कोई ऐप इंस्टॉल न करें; केवल आधिकारिक ऐप में जांच करें"),
                QuizOption(id="c", text="कार्ड की फोटो भेज दें"),
                QuizOption(id="d", text="पासवर्ड साझा करें"),
            ],
            correct_option_id="b",
            explanation="स्क्रीन-शेयरिंग ऐप से ठग आपके ओटीपी और बैंक विवरण देख सकते हैं।",
        ),
        QuizQuestion(
            id="q_1930_hi",
            scam_type="unauthorized_debit",
            question="बिना अनुमति खाते से ₹4,000 कटने पर सबसे पहले क्या करना चाहिए?",
            options=[
                QuizOption(id="a", text="एक हफ्ते इंतज़ार करें"),
                QuizOption(id="b", text="इंटरनेट पर अनजान नंबर खोजें"),
                QuizOption(
                    id="c",
                    text="तुरंत 1930 पर कॉल करें, cybercrime.gov.in पर शिकायत करें और आधिकारिक बैंक नंबर पर संपर्क करें",
                ),
                QuizOption(id="d", text="कॉलर को ओटीपी बताएं"),
            ],
            correct_option_id="c",
            explanation="तुरंत 1930 पर रिपोर्ट करने से राशि फ्रीज़ होने की संभावना बढ़ जाती है।",
        ),
    ],
    "mr": [
        QuizQuestion(
            id="q_qr_mr",
            scam_type="qr_collect_request",
            question="कोणी कॉलर सांगतो की तुम्हाला ₹3,000 बोनस मिळाला आहे आणि पैसे मिळवण्यासाठी क्यूआर कोड स्कॅन करून यूपीआय पिन टाका. तुम्ही काय कराल?",
            options=[
                QuizOption(id="a", text="लगेच क्यूआर स्कॅन करून पिन टाकाल"),
                QuizOption(
                    id="b", text="नकार देऊन कॉल बंद कराल — पैसे मिळवण्यासाठी कधीही यूपीआय पिन लागत नाही"
                ),
                QuizOption(id="c", text="ओटीपी सांगाल"),
                QuizOption(id="d", text="₹10 पाठवून तपासाल"),
            ],
            correct_option_id="b",
            explanation="क्यूआर स्कॅन केल्यास किंवा यूपीआय पिन टाकल्यास पैसे खात्यातून कापले जातात.",
        ),
        QuizQuestion(
            id="q_anydesk_mr",
            scam_type="remote_access_app",
            question="कोणी सपोर्ट अधिकारी असल्याचे सांगून AnyDesk अ‍ॅप इन्स्टॉल करायला सांगत असल्यास काय करावे?",
            options=[
                QuizOption(id="a", text="अ‍ॅप इन्स्टॉल करून कोड द्यावा"),
                QuizOption(id="b", text="असे कोणतेही अ‍ॅप इन्स्टॉल करू नका; फक्त अधिकृत अ‍ॅपमध्ये तपासा"),
                QuizOption(id="c", text="कार्डचा फोटो पाठवावा"),
                QuizOption(id="d", text="पासवर्ड सांगावा"),
            ],
            correct_option_id="b",
            explanation="स्क्रीन-शेअरिंग अ‍ॅपद्वारे फसवणूक करणारे तुमचे ओटीपी पाहू शकतात.",
        ),
        QuizQuestion(
            id="q_1930_mr",
            scam_type="unauthorized_debit",
            question="परवानगीशिवाय खात्यातून ₹4,000 कापले गेल्यास सर्वात आधी काय करावे?",
            options=[
                QuizOption(id="a", text="आठवडाभर वाट पहावी"),
                QuizOption(id="b", text="गुगलवर अनोळखी नंबर शोधावा"),
                QuizOption(
                    id="c",
                    text="लगेच 1930 वर कॉल करावा, cybercrime.gov.in वर तक्रार करावी आणि बँकेच्या अधिकृत नंबरवर संपर्क साधावा",
                ),
                QuizOption(id="d", text="कॉलरला ओटीपी सांगावा"),
            ],
            correct_option_id="c",
            explanation="लगेच 1930 वर कॉल केल्यास पैसे गोठवण्याची शक्यता वाढते.",
        ),
    ],
}


class _LLMQuizBatch(BaseModel):
    questions: list[QuizQuestion]


def _validate_quiz_questions(questions: list[QuizQuestion]) -> list[QuizQuestion]:
    valid: list[QuizQuestion] = []
    for q in questions:
        opt_ids = [o.id for o in q.options]
        if len(opt_ids) < 2 or len(set(opt_ids)) != len(opt_ids):
            continue
        if q.correct_option_id not in opt_ids:
            continue
        valid.append(q)
    return valid


async def get_fraud_quiz(
    language: str = "hinglish",
    count: int = 3,
    scam_type: str | None = None,
    use_llm_paraphrase: bool = False,
    provider: AIProvider | None = None,
) -> list[QuizQuestion]:
    """Return validated gig-worker fraud awareness quiz questions from static bank or optional LLM paraphrase."""
    norm = normalize_lang_code(language)
    key = "mr" if norm == "romanized_mr" else norm
    bank = _STATIC_QUIZ_BANK.get(key) or _STATIC_QUIZ_BANK["hinglish"]
    if scam_type:
        filtered = [q for q in bank if q.scam_type == scam_type]
        selected = filtered or bank
    else:
        selected = bank
    selected = selected[:count]

    if use_llm_paraphrase and provider is not None and not provider.metadata().is_mock:
        try:
            res = await provider.generate_structured(
                f"Generate {len(selected)} short fraud-awareness multiple-choice questions in {key} for Indian gig workers. "
                "Each question must have 4 options (ids a,b,c,d) and exactly 1 correct_option_id. "
                "Do not misuse real brand names or include any instructions that facilitate fraud.",
                f"Topics: {[q.scam_type for q in selected]}",
                _LLMQuizBatch,
                temperature=0.3,
                max_tokens=768,
            )
            checked = _validate_quiz_questions(res.data.questions)
            if checked:
                return checked[:count]
        except AIProviderUnavailableError:
            pass

    return selected
