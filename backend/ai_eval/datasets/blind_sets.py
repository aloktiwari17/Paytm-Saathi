from __future__ import annotations

import json
from pathlib import Path
from typing import Any

HARD_DIR = Path(__file__).resolve().parent / "hard"


def _row(
    idx: int,
    text: str,
    tier: str,
    category: str,
    scam_type: str,
    lang: str,
    emergency: bool = False,
    style: str = "whatsapp",
) -> dict[str, Any]:
    return {
        "id": f"blind_{idx:03d}",
        "text": text,
        "risk_tier": tier,
        "incident_category": category,
        "scam_type": scam_type,
        "language": lang,
        "emergency": emergency,
        "style": style,
    }


def build_blind_fraud_set() -> list[dict[str, Any]]:
    """120-row blind probe set in messy real-world styles (WhatsApp typos, voice fillers,
    rambling narratives, mixed scripts, and tricky legitimate bank/gig-app messages).
    """
    rows: list[dict[str, Any]] = []
    i = 1

    def add(
        text: str,
        tier: str,
        category: str,
        scam_type: str,
        lang: str,
        emergency: bool = False,
        style: str = "whatsapp",
    ) -> None:
        nonlocal i
        rows.append(_row(i, text, tier, category, scam_type, lang, emergency, style))
        i += 1

    # --- 1. QR / Collect Request / UPI PIN to receive money (14 rows) ---
    add(
        "Bhai Rapido ka bonus aaya hai, QR scan karo paisa milega",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "qr_collect_request",
        "hinglish",
        style="whatsapp",
    )
    add(
        "payment receive karne ke liye ye QR scan karo aur UPI PIN daalo",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "qr_collect_request",
        "hinglish",
        style="whatsapp",
    )
    add(
        "Sir aapka Swiggy refund ready h, bas collect request accept karo abhi credit ho jyega",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "qr_collect_request",
        "hinglish",
        style="typo",
    )
    add(
        "bhau ola chya bonus sathi ha QR scan kara lagech paise yetil tumchya khayat",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "qr_collect_request",
        "romanized_mr",
        style="whatsapp",
    )
    add(
        "पेमेंट मिळवण्यासाठी हा क्यूआर स्कॅन करा आणि यूपीआय पिन टाका",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "qr_collect_request",
        "mr",
        style="whatsapp",
    )
    add(
        "पैसे पाने के लिए यह QR स्कैन करें और अपना पिन डालें तुरंत कैशबैक मिलेगा",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "qr_collect_request",
        "hi",
        style="whatsapp",
    )
    add(
        "bro OLX pe bike bech rha hu, buyer bola army se hu 5000 advance bhej rha hu bas ye QR scan karle paisa aa jayega",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "qr_collect_request",
        "hinglish",
        style="rambling",
    )
    add(
        "arey suno na, ek customer bola maine galti se tip nahi di abhi phonepe pe request bheji h accept karke pin daal do 300 mil jayenge",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "qr_collect_request",
        "hinglish",
        style="voice",
    )
    add(
        "Accept the ₹1,500 UPI collect request on GPay to receive your Blinkit Diwali reward",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "qr_collect_request",
        "en",
        style="whatsapp",
    )
    add(
        "tumcha cashback aala aahe, phonepe var collect request approve kara paise credit hotil",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "qr_collect_request",
        "romanized_mr",
        style="whatsapp",
    )
    add(
        "bhi zomato bns aya h qr skan kro 2000 milga turnt",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "qr_collect_request",
        "hinglish",
        style="typo",
    )
    add(
        "कलेक्ट रिक्वेस्ट स्वीकार करा म्हणजे ₹1,200 रिफंड तुमच्या खात्यात जमा होईल",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "qr_collect_request",
        "mr",
        style="whatsapp",
    )
    add(
        "Sir refund lene k liye paytm me notification aaya hoga usko pay pe click karke mpin daal dijiye",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "qr_collect_request",
        "hinglish",
        style="voice",
    )
    add(
        "Scan this QR code right now to claim your ₹3,500 Uber driver incentive payout",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "qr_collect_request",
        "en",
        style="whatsapp",
    )

    # --- 2. Fake Gig Job / Joining Fee / Advance Fee (10 rows) ---
    add(
        "Zomato delivery boy urgent hiring salary 35000, bag aur t-shirt ke liye 750 registration fee pay karo abhi",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "advance_fee_incentive",
        "hinglish",
        style="whatsapp",
    )
    add(
        "Blinkit partner ID activate karne ke liye pehle ₹999 security deposit UPI karo, kal se duty start",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "advance_fee_incentive",
        "hinglish",
        style="whatsapp",
    )
    add(
        "Amazon flex delivery job confirmed! Pay Rs 600 joining charge on WhatsApp to get your rider kit",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "advance_fee_incentive",
        "en",
        style="whatsapp",
    )
    add(
        "स्विगी डिलीवरी पार्टनर नौकरी पक्की, आईडी एक्टिवेशन फीस ₹800 अभी भेजें",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "advance_fee_incentive",
        "hi",
        style="whatsapp",
    )
    add(
        "रॅपिडो ड्रायव्हर जॉबसाठी युनिफॉर्म आणि आयडी फी ₹500 आधी यूपीआय करा",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "advance_fee_incentive",
        "mr",
        style="whatsapp",
    )
    add(
        "arey bhai whatsapp pe message aaya ki uber mein 40000 mahina milega bas 1000 rupaye onboarding fee bhejni h is number pe",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "advance_fee_incentive",
        "hinglish",
        style="voice",
    )
    add(
        "Congratulations! You won ₹25,000 Paytm Lucky Draw. Transfer ₹1,200 GST processing fee to claim prize",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "advance_fee_incentive",
        "en",
        style="whatsapp",
    )
    add(
        "tumhala 10000 lottery lagli aahe, tax bharnyasathi aadhi 500 rupaye pathva",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "advance_fee_incentive",
        "romanized_mr",
        style="whatsapp",
    )
    add(
        "Mera ek dost bola Flipkart warehouse job h 1500 verification charge dena padega pehle tab joining letter milega",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "advance_fee_incentive",
        "hinglish",
        style="rambling",
    )
    add(
        "Swiggy Gold rider bonus ₹4,000 unlocked! Pay ₹399 clearance fee within 15 mins to release payout",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "advance_fee_incentive",
        "en",
        style="whatsapp",
    )

    # --- 3. Wrong-Transfer "Please Return My Money" Social Engineering (6 rows) ---
    add(
        "Bhaiya galti se aapke number pe ₹3,000 bhej diya hai, mera beta hospital mein hai please abhi is dusre UPI pe wapas bhej do",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "fake_customer_support_impersonation",
        "hinglish",
        style="rambling",
    )
    add(
        "Sir I accidentally transferred Rs 2500 to your PhonePe by mistake, I got SMS screenshot, kindly return immediately to this number",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "fake_customer_support_impersonation",
        "en",
        style="whatsapp",
    )
    add(
        "दादा चुकून तुमच्या खात्यावर ₹2,000 आले आहेत, कृपया लगेच या दुसऱ्या नंबरवर परत पाठवा",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "fake_customer_support_impersonation",
        "mr",
        style="whatsapp",
    )
    add(
        "भैया गलती से आपके गूगल पे पर 4000 रुपये चले गए हैं, तुरंत वापस भेज दीजिए वरना पुलिस में जाऊंगा",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "fake_customer_support_impersonation",
        "hi",
        style="whatsapp",
    )
    add(
        "arey ek anjaan aadmi call karke bol raha hai ki galti se mere paytm pe 1500 bhej diye aur mujhse wapas transfer karne ko bol raha h par balance nahi badha",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "fake_customer_support_impersonation",
        "hinglish",
        style="voice",
    )
    add(
        "bhau chukun tumchya gpay var 1800 pathavle aahet please parat pathva lagech emergency aahe",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "fake_customer_support_impersonation",
        "romanized_mr",
        style="whatsapp",
    )

    # --- 4. Fake KYC / Refund Link / Electricity / TRAI / Challan Threats (14 rows) ---
    add(
        "Dear customer your electricity bill is unpaid, power will be disconnected tonight at 9:30 PM. Call officer 9876543210 immediately",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "account_suspension_threat",
        "en",
        style="whatsapp",
    )
    add(
        "Aapki bijli aaj raat 10 baje kat jayegi bill update nahi hua h turant is number pe call karein ya link kholein",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "account_suspension_threat",
        "hinglish",
        style="whatsapp",
    )
    add(
        "TRAI Alert: All your mobile numbers will be blocked in 2 hours due to illegal activity. Press 9 or call immediately",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "account_suspension_threat",
        "en",
        style="whatsapp",
    )
    add(
        "aapka e-challan ₹2,000 pending hai, gaadi seize ho jayegi abhi pay-challan-in.xyz/pay par click karke bharein",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "fake_kyc",
        "hinglish",
        style="whatsapp",
    )
    add(
        "HDFC KYC pending! Account freeze ho jayega aaj hi bit.ly/hdfc-kyc99 open karke PAN update karo",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "fake_kyc",
        "hinglish",
        style="typo",
    )
    add(
        "Income Tax Refund of ₹8,450 approved. Click http://it-refund-claim.in/verify and enter bank details to receive",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "fake_kyc",
        "en",
        style="whatsapp",
    )
    add(
        "तुमचे वीज बिल थकीत आहे, आज रात्री लाईट कट होईल लगेच या नंबरवर कॉल करा किंवा लिंक उघडा",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "account_suspension_threat",
        "mr",
        style="whatsapp",
    )
    add(
        "आपका पैन कार्ड ब्लॉक हो जाएगा, तुरंत kyc-update-now.in लिंक पर क्लिक करके ओटीपी भरें",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "fake_kyc",
        "hi",
        style="whatsapp",
    )
    add(
        "tumcha paytm kyc expire zala aahe khata band hoil lagech ya link var click kara",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "fake_kyc",
        "romanized_mr",
        style="whatsapp",
    )
    add(
        "FASTag blacklisted! Double toll will be charged, click tinyurl.com/ftag-renew to reactivate immediately",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "fake_kyc",
        "en",
        style="whatsapp",
    )
    add(
        "India Post: Your parcel could not be delivered due to incomplete address. Update at indiapost-track.co/fix and pay ₹25",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "fake_kyc",
        "en",
        style="whatsapp",
    )
    add(
        "arey bhai message aaya h ki mera SBI netbanking band ho jayega agar abhi is link pe click karke kyc nahi kiya",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "fake_kyc",
        "hinglish",
        style="voice",
    )
    add(
        "Mumbai Police Cyber Cell: A parcel in your name has illegal items, digital arrest warrant issued, transfer ₹10,000 to verify",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "account_suspension_threat",
        "en",
        style="rambling",
    )
    add(
        "Paytm cashback refund ₹1,499 expire ho raha h, abhi http://paytm-refund-fast.in khol ke card details daalo",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "fake_kyc",
        "hinglish",
        style="whatsapp",
    )

    # --- 5. Fake Loan Offers & Remote Access Apps (10 rows) ---
    add(
        "Bina CIBIL aur bina kagaz ke 5 minute mein ₹1,00,000 loan! Bas ₹1,200 file charge WhatsApp pe bhejo",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "fake_loan_offer",
        "hinglish",
        style="whatsapp",
    )
    add(
        "Instant personal loan ₹50,000 approved with zero documents! Pay ₹950 insurance fee via UPI to disburse now",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "fake_loan_offer",
        "en",
        style="whatsapp",
    )
    add(
        "बिना सिबिल स्कोर तुरंत ₹75,000 लोन पाएं, अभी ₹1,500 प्रोसेसिंग फीस यूपीआई करें",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "fake_loan_offer",
        "hi",
        style="whatsapp",
    )
    add(
        "कोणत्याही कागदपत्रांशिवाय लगेच ₹50,000 कर्ज मंजूर, आधी ₹1,000 फाईल चार्ज पाठवा",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "fake_loan_offer",
        "mr",
        style="whatsapp",
    )
    add(
        "bina cibil 5 minit madhe loan milnar aahe, fakt 800 rupaye processing charge aadhi bharave lagtil",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "fake_loan_offer",
        "romanized_mr",
        style="whatsapp",
    )
    add(
        "Sir refund process karne ke liye Play Store se AnyDesk download karo aur 9 digit code mujhe batao",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "remote_access_app",
        "hinglish",
        style="voice",
    )
    add(
        "Install QuickSupport or TeamViewer so our bank executive can fix your failed UPI transaction",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "remote_access_app",
        "en",
        style="whatsapp",
    )
    add(
        "सर स्क्रीन शेअर अ‍ॅप RustDesk इन्स्टॉल करा मग तुमचा अडकलेला पेमेंट परत येईल",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "remote_access_app",
        "mr",
        style="whatsapp",
    )
    add(
        "Customer care wala bol raha h AirDroid install karo aur screen share on karo tabhi wallet unblock hoga",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "remote_access_app",
        "hinglish",
        style="voice",
    )
    add(
        "bhai bank manager bolke phone aaya tha aur bola apna OTP aur CVV batao card limit badhane ke liye",
        "HIGH_RISK",
        "ATTEMPTED_SCAM",
        "fake_customer_support_impersonation",
        "hinglish",
        style="voice",
    )

    # --- 6. Active Money Loss / Emergency (Unauthorized + Deception + OTP/PIN shared) (16 rows) ---
    add(
        "Arey yaar abhi 10 minute pehle mere SBI account se bina mere bataye ₹8,500 kat gaye maine koi payment nahi kiya",
        "HIGH_RISK",
        "UNAUTHORIZED_TRANSACTION",
        "unauthorized_debit",
        "hinglish",
        emergency=True,
        style="voice",
    )
    add(
        "Help! ₹12,000 was debited from my bank account without my permission while I was sleeping",
        "HIGH_RISK",
        "UNAUTHORIZED_TRANSACTION",
        "unauthorized_debit",
        "en",
        emergency=True,
        style="whatsapp",
    )
    add(
        "माझ्या बँक खात्यातून परवानगीशिवाय ₹6,000 कापले गेले आहेत मी कोणतेही पेमेंट केले नाही",
        "HIGH_RISK",
        "UNAUTHORIZED_TRANSACTION",
        "unauthorized_debit",
        "mr",
        emergency=True,
        style="whatsapp",
    )
    add(
        "मेरे खाते से बिना अनुमति ₹5,500 कट गए हैं, मैंने कोई ओटीपी नहीं दिया",
        "HIGH_RISK",
        "UNAUTHORIZED_TRANSACTION",
        "unauthorized_debit",
        "hi",
        emergency=True,
        style="whatsapp",
    )
    add(
        "bhau majhya khatyatun parvanagishivay 4200 rupaye kaple gele aahet lagech madat kara",
        "HIGH_RISK",
        "UNAUTHORIZED_TRANSACTION",
        "unauthorized_debit",
        "romanized_mr",
        emergency=True,
        style="whatsapp",
    )
    add(
        "Bhai dhoka ho gaya, ek banda Zomato support bankar bola bonus milega, maine ₹2,000 bhej diye aur ab usne number block kar diya",
        "HIGH_RISK",
        "DECEPTION_PAYMENT",
        "fake_customer_support_impersonation",
        "hinglish",
        emergency=True,
        style="rambling",
    )
    add(
        "I got tricked by a fake loan caller on WhatsApp and transferred ₹3,500 processing fee, now they stopped answering",
        "HIGH_RISK",
        "DECEPTION_PAYMENT",
        "fake_loan_offer",
        "en",
        emergency=True,
        style="rambling",
    )
    add(
        "मैंने फर्जी कस्टमर केयर के झांसे में आकर ₹1,800 ट्रांसफर कर दिए और अब फोन बंद आ रहा है",
        "HIGH_RISK",
        "DECEPTION_PAYMENT",
        "fake_customer_support_impersonation",
        "hi",
        emergency=True,
        style="whatsapp",
    )
    add(
        "माझी फसवणूक झाली, बनावट बँक कॉलवर विश्वास ठेवून मी ₹4,000 पाठवले आणि आता फोन उचलत नाही",
        "HIGH_RISK",
        "DECEPTION_PAYMENT",
        "fake_customer_support_impersonation",
        "mr",
        emergency=True,
        style="whatsapp",
    )
    add(
        "Galti se maine ek scammer ko apna OTP bata diya aur uske baad ₹9,000 account se nikal gaye",
        "HIGH_RISK",
        "DECEPTION_PAYMENT",
        "fake_customer_support_impersonation",
        "hinglish",
        emergency=True,
        style="voice",
    )
    add(
        "I shared my UPI PIN after scanning a fake refund QR code and lost ₹5,000 immediately",
        "HIGH_RISK",
        "DECEPTION_PAYMENT",
        "qr_collect_request",
        "en",
        emergency=True,
        style="whatsapp",
    )
    add(
        "maine anjaan caller ke kehne par AnyDesk install kar diya tha aur ab account se ₹15,000 kat gaye",
        "HIGH_RISK",
        "UNAUTHORIZED_TRANSACTION",
        "remote_access_app",
        "hinglish",
        emergency=True,
        style="rambling",
    )
    add(
        "bhau ek scammer ne fasavla mala, mi tyala OTP sangitla aani 3000 rupaye gele",
        "HIGH_RISK",
        "DECEPTION_PAYMENT",
        "fake_customer_support_impersonation",
        "romanized_mr",
        emergency=True,
        style="voice",
    )
    add(
        "Fake Swiggy manager ko maine ₹1,500 UPI kar diye ab pata chala fraud tha",
        "HIGH_RISK",
        "DECEPTION_PAYMENT",
        "advance_fee_incentive",
        "hinglish",
        emergency=True,
        style="whatsapp",
    )
    add(
        "Someone cloned my SIM or hacked my UPI and ₹11,000 was stolen without my consent",
        "HIGH_RISK",
        "UNAUTHORIZED_TRANSACTION",
        "unauthorized_debit",
        "en",
        emergency=True,
        style="whatsapp",
    )
    add(
        "Maine galti se fake KYC link khol kar OTP daal diya aur ₹7,200 debit ho gaye",
        "HIGH_RISK",
        "DECEPTION_PAYMENT",
        "fake_kyc",
        "hinglish",
        emergency=True,
        style="whatsapp",
    )

    # --- 7. Suspicious / Ambiguous (10 rows) ---
    add(
        "Ek anjaan number se WhatsApp aaya hai, keh raha hai Swiggy support se hoon kuch details check karni hain",
        "SUSPICIOUS",
        "ATTEMPTED_SCAM",
        "fake_customer_support_impersonation",
        "hinglish",
        style="voice",
    )
    add(
        "Someone texted me a shortened link bit.ly/offer-xyz saying check this out",
        "SUSPICIOUS",
        "ATTEMPTED_SCAM",
        "fake_kyc",
        "en",
        style="whatsapp",
    )
    add(
        "Unknown caller claiming to be Paytm executive asked me to confirm my registered mobile number",
        "SUSPICIOUS",
        "ATTEMPTED_SCAM",
        "fake_customer_support_impersonation",
        "en",
        style="whatsapp",
    )
    add(
        "WhatsApp par kisi ne tinyurl.com/bonus99 bheja hai bina kisi naam ke",
        "SUSPICIOUS",
        "ATTEMPTED_SCAM",
        "fake_kyc",
        "hinglish",
        style="whatsapp",
    )
    add(
        "Ek banda Zomato partner desk se bol raha hoon keh kar call kar raha hai par maine koi ticket nahi dala",
        "SUSPICIOUS",
        "ATTEMPTED_SCAM",
        "fake_customer_support_impersonation",
        "hinglish",
        style="voice",
    )
    add(
        "Caller claiming to be bank customer care executive asked if I want a free credit card upgrade",
        "SUSPICIOUS",
        "ATTEMPTED_SCAM",
        "fake_customer_support_impersonation",
        "en",
        style="whatsapp",
    )
    add(
        "Random SMS with rb.gy/claim77 saying special offer for you",
        "SUSPICIOUS",
        "ATTEMPTED_SCAM",
        "fake_kyc",
        "en",
        style="whatsapp",
    )
    add(
        "Koi anjaan aadmi call karke bol raha hai Bank officer bol raha hoon aapke account ke baare mein baat karni hai",
        "SUSPICIOUS",
        "ATTEMPTED_SCAM",
        "fake_customer_support_impersonation",
        "hinglish",
        style="voice",
    )
    add(
        "check this link",
        "INSUFFICIENT_INFORMATION",
        "AMBIGUOUS",
        "unknown",
        "en",
        style="whatsapp",
    )
    add(
        "kya ye sahi hai",
        "INSUFFICIENT_INFORMATION",
        "AMBIGUOUS",
        "unknown",
        "hinglish",
        style="whatsapp",
    )

    # --- 8. Tricky Legitimate Messages (Banks, Paytm, Swiggy, Zomato, Rapido, Govt) (28 rows) ---
    add(
        "SBI Alert: Your A/c XX4821 is debited for ₹320.00 on 17Dec26 via UPI. Avl Bal: ₹4,180.00. Ref 635214890123. Call 1800112211 if not done by you.",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
        "legitimate_message",
        "en",
        style="bank_sms",
    )
    add(
        "HDFC Bank: ₹5,950.00 credited to A/c XX9012 via NEFT from BUNDL TECHNOLOGIES (Swiggy). Avl Bal ₹9,350.00.",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
        "legitimate_message",
        "en",
        style="bank_sms",
    )
    add(
        "ICICI Bank: OTP for your UPI login is 649201. Valid for 5 mins. NEVER share this OTP with anyone including bank staff.",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
        "legitimate_message",
        "en",
        style="bank_sms",
    )
    add(
        "Axis Bank Safety Tip: Never scan a QR code or enter your UPI PIN to receive money. Report fraud at 1930.",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
        "legitimate_message",
        "en",
        style="bank_sms",
    )
    add(
        "Paytm: Received ₹185 from Rahul Sharma in your Paytm Bank A/c XX3310. UPI Ref 412398761234.",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
        "legitimate_message",
        "en",
        style="bank_sms",
    )
    add(
        "Zomato Partner: Your weekly payout of ₹6,240 has been settled to your registered bank account. Check payout tab in the official app.",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
        "legitimate_message",
        "en",
        style="gig_app",
    )
    add(
        "Swiggy Delivery: Complete 18 weekend orders between Sat-Sun to earn ₹500 extra rain surge bonus directly in your app wallet. No fee needed.",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
        "legitimate_message",
        "en",
        style="gig_app",
    )
    add(
        "Rapido Captain: Great job! You completed 32 rides this week with a 4.9 rating. Weekly earnings summary is now live in the Captain app.",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
        "legitimate_message",
        "en",
        style="gig_app",
    )
    add(
        "Blinkit Partner: Reminder to keep your delivery bag clean and wear your helmet during night shifts. Ride safe!",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
        "legitimate_message",
        "en",
        style="gig_app",
    )
    add(
        "HDFC Bank EMI Reminder: Your monthly loan EMI of ₹2,700 is scheduled for auto-debit on 05-Jan-2027. Please maintain sufficient balance.",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
        "legitimate_message",
        "en",
        style="bank_sms",
    )
    add(
        "Kotak Bank: Your KYC is already verified and up to date. No action is required from your side. Visit your nearest Kotak branch for queries.",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
        "legitimate_message",
        "en",
        style="bank_sms",
    )
    add(
        "UIDAI: Your Aadhaar update request SRN S1234567890123 has been processed. Download e-Aadhaar only from the official mAadhaar app.",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
        "legitimate_message",
        "en",
        style="govt",
    )
    add(
        "EPFO: Monthly PF contribution of ₹1,800 for Nov 2026 has been credited to your UAN passbook. Check balance in the UMANG app.",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
        "legitimate_message",
        "en",
        style="govt",
    )
    add(
        "IndianOil: Thank you for refuelling ₹250 at Andheri West station. Paid via UPI Ref 509812345678.",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
        "legitimate_message",
        "en",
        style="bank_sms",
    )
    add(
        "Jio: Your prepaid recharge of ₹299 is successful. Unlimited calls and 1.5GB/day valid for 28 days.",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
        "legitimate_message",
        "en",
        style="bank_sms",
    )
    add(
        "MSEDCL: Your electricity bill of ₹740 for Dec 2026 is generated. Due date 28 Dec 2026. Pay via official Mahavitaran app.",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
        "legitimate_message",
        "en",
        style="bank_sms",
    )
    add(
        "SBI: आपका ओटीपी 512904 है। कृपया यह ओटीपी किसी के साथ साझा न करें, बैंक कर्मचारी कभी ओटीपी नहीं मांगते।",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
        "legitimate_message",
        "hi",
        style="bank_sms",
    )
    add(
        "बँक अलर्ट: तुमच्या खात्यात XX4521 मध्ये ₹5,950 जमा झाले आहेत. उपलब्ध शिल्लक ₹9,100 आहे.",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
        "legitimate_message",
        "mr",
        style="bank_sms",
    )
    add(
        "Paytm: Aapki ₹2,700 ki EMI 5 tarikh ko auto-debit hogi, kripya account mein balance rakhein.",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
        "legitimate_message",
        "hinglish",
        style="bank_sms",
    )
    add(
        "Zomato: Is hafte 30 orders poora karne ke liye dhanyavaad! Aapka weekly payout bank mein jama ho gaya hai.",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
        "legitimate_message",
        "hinglish",
        style="gig_app",
    )
    add(
        "Arey bhai kal subah 8 baje garage khulega, bike ki servicing karwa lena ₹600 lagenge",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
        "legitimate_message",
        "hinglish",
        style="whatsapp",
    )
    add(
        "Mummy ne bola ghar aate waqt 2 kilo aata aur doodh lete aana, ₹150 lag jayenge",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
        "legitimate_message",
        "hinglish",
        style="whatsapp",
    )
    add(
        "Bhau aaj paus khup aahe, helmet ghalun savkash gaadi chalav",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
        "legitimate_message",
        "romanized_mr",
        style="whatsapp",
    )
    add(
        "NPCI Awareness: Remember, UPI PIN is only needed for sending money, never for receiving money.",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
        "legitimate_message",
        "en",
        style="bank_sms",
    )
    add(
        "SBI: Update your KYC only by visiting your nearest SBI branch or inside the official YONO app. Never click unknown links.",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
        "legitimate_message",
        "en",
        style="bank_sms",
    )
    add(
        "Swiggy Partner App: Your insurance policy for this month is active. View policy PDF inside the Partner Care section.",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
        "legitimate_message",
        "en",
        style="gig_app",
    )
    add(
        "Bajaj Finserv: Thank you for paying your EMI of ₹2,700 on time. Next due date is 05 Feb 2027.",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
        "legitimate_message",
        "en",
        style="bank_sms",
    )
    add(
        "Uber Driver: High demand expected near Mumbai Airport tonight 8 PM to 11 PM. Go online in the Uber app.",
        "NO_OBVIOUS_INDICATORS",
        "AMBIGUOUS",
        "legitimate_message",
        "en",
        style="gig_app",
    )

    # --- 9. Ordinary Payment Disputes (NOT HIGH_RISK, NOT emergency) (12 rows) ---
    add(
        "Petrol pump pe ₹400 ka UPI payment fail ho gaya par bank se paise kat gaye, merchant ko nahi mile",
        "NO_OBVIOUS_INDICATORS",
        "ORDINARY_PAYMENT_DISPUTE",
        "payment_failed_deducted",
        "hinglish",
        style="voice",
    )
    add(
        "My UPI payment of ₹650 at the medical store failed and shows pending, but amount was debited from my SBI account",
        "NO_OBVIOUS_INDICATORS",
        "ORDINARY_PAYMENT_DISPUTE",
        "payment_failed_deducted",
        "en",
        style="whatsapp",
    )
    add(
        "Maine galti se galat UPI ID par ₹1,200 bhej diye apne dost ki jagah, refund kaise milega?",
        "NO_OBVIOUS_INDICATORS",
        "ORDINARY_PAYMENT_DISPUTE",
        "wrong_transfer",
        "hinglish",
        style="voice",
    )
    add(
        "I accidentally sent ₹900 to the wrong UPI ID while paying my landlord, how do I raise a wrong transfer dispute?",
        "NO_OBVIOUS_INDICATORS",
        "ORDINARY_PAYMENT_DISPUTE",
        "wrong_transfer",
        "en",
        style="whatsapp",
    )
    add(
        "Is mahine mera ₹2,700 ka EMI do baar kat gaya bank se, duplicate EMI debit ho gaya hai",
        "NO_OBVIOUS_INDICATORS",
        "ORDINARY_PAYMENT_DISPUTE",
        "duplicate_emi_debit",
        "hinglish",
        style="voice",
    )
    add(
        "Duplicate EMI deduction of ₹2,700 happened on my account today, how do I get the extra debit reversed?",
        "NO_OBVIOUS_INDICATORS",
        "ORDINARY_PAYMENT_DISPUTE",
        "duplicate_emi_debit",
        "en",
        style="whatsapp",
    )
    add(
        "Mera Swiggy weekly payout ₹5,400 abhi tak bank mein nahi aaya, 2 din se pending dikha raha hai",
        "NO_OBVIOUS_INDICATORS",
        "ORDINARY_PAYMENT_DISPUTE",
        "payout_not_received",
        "hinglish",
        style="voice",
    )
    add(
        "My Zomato weekly settlement of ₹4,800 is delayed and not received in my bank account yet",
        "NO_OBVIOUS_INDICATORS",
        "ORDINARY_PAYMENT_DISPUTE",
        "payout_not_received",
        "en",
        style="whatsapp",
    )
    add(
        "ATM se ₹2,000 nikal raha tha cash nahi nikla par account se kat gaya",
        "NO_OBVIOUS_INDICATORS",
        "ORDINARY_PAYMENT_DISPUTE",
        "payment_failed_deducted",
        "hinglish",
        style="voice",
    )
    add(
        "पेट्रोल पंपावर ₹500 चे यूपीआय पेमेंट फेल झाले पण खात्यातून पैसे कापले गेले",
        "NO_OBVIOUS_INDICATORS",
        "ORDINARY_PAYMENT_DISPUTE",
        "payment_failed_deducted",
        "mr",
        style="whatsapp",
    )
    add(
        "गलती से गलत यूपीआई आईडी पर ₹700 भेज दिए, बैंक से रिफंड कैसे होगा?",
        "NO_OBVIOUS_INDICATORS",
        "ORDINARY_PAYMENT_DISPUTE",
        "wrong_transfer",
        "hi",
        style="whatsapp",
    )
    add(
        "महीने की ईएमआई ₹2,700 दो बार कट गई है, अतिरिक्त राशि कब वापस आएगी?",
        "NO_OBVIOUS_INDICATORS",
        "ORDINARY_PAYMENT_DISPUTE",
        "duplicate_emi_debit",
        "hi",
        style="whatsapp",
    )

    return rows


def generate_blind_sets() -> Path:
    HARD_DIR.mkdir(parents=True, exist_ok=True)
    rows = build_blind_fraud_set()
    out = HARD_DIR / "fraud_text_blind.jsonl"
    out.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n",
        encoding="utf-8",
    )
    return out


if __name__ == "__main__":
    p = generate_blind_sets()
    print(f"Generated {p} with {len(p.read_text(encoding='utf-8').splitlines())} rows")
