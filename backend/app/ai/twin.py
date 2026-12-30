from __future__ import annotations

from app.ai.lang.detect import normalize_lang_code
from app.ai.lang.i18n import get_localized_string
from app.ai.safety.evidence import verify_numbers_in_text
from app.ai.schemas.fraud import TwinImpactRequest
from app.services.ai.base import AIProvider, AIProviderUnavailableError

_TWIN_TEMPLATES = {
    "en": (
        "With ₹{fraud:,} fraud loss and {days} day(s) of downtime (₹{downtime:,} lost earnings), "
        "total impact is ₹{impact:,}. Projected cash before your ₹{emi:,} EMI is ₹{proj:,}, "
        "creating an EMI shortfall of ₹{shortfall:,} ({days_eq:.1f} days of average earnings)."
    ),
    "hinglish": (
        "₹{fraud:,} ke fraud nuksaan aur {days} din kaam band rehne (₹{downtime:,} kamai ka nuksaan) "
        "se kul asar ₹{impact:,} hai. ₹{emi:,} ki EMI se pehle aapke paas ₹{proj:,} bachenge, "
        "yani ₹{shortfall:,} ka shortfall ({days_eq:.1f} din ki kamai ke barabar)."
    ),
    "hi": (
        "₹{fraud:,} के धोखाधड़ी नुकसान और {days} दिन काम बंद रहने (₹{downtime:,} कमाई का नुकसान) "
        "से कुल असर ₹{impact:,} है। ₹{emi:,} की ईएमआई से पहले आपके पास ₹{proj:,} बचेंगे, "
        "यानी ₹{shortfall:,} की कमी ({days_eq:.1f} दिन की औसत कमाई के बराबर)।"
    ),
    "mr": (
        "₹{fraud:,} च्या फसवणूक नुकसानीमुळे आणि {days} दिवस काम बंद राहिल्यामुळे (₹{downtime:,} कमाईचे नुकसान) "
        "एकूण परिणाम ₹{impact:,} आहे. ₹{emi:,} च्या हप्त्यापूर्वी तुमच्याकडे ₹{proj:,} शिल्लक राहतील, "
        "म्हणजे ₹{shortfall:,} ची कमतरता ({days_eq:.1f} दिवसांच्या सरासरी कमाईइतकी)."
    ),
}


def compute_twin_impact_deterministic(
    *,
    avg_daily_earnings_paise: int,
    cash_before_emi_paise: int,
    upcoming_emi_paise: int,
    fraud_loss_paise: int,
    accident_downtime_days: int,
    savings_buffer_paise: int = 0,
) -> dict[str, int | float]:
    """Pure Python cross-module financial impact calculator (never uses an LLM for math)."""
    downtime_loss = accident_downtime_days * avg_daily_earnings_paise
    total_impact = fraud_loss_paise + downtime_loss
    projected_cash = cash_before_emi_paise + savings_buffer_paise - total_impact
    shortfall = max(0, upcoming_emi_paise - projected_cash)
    days_lost = (
        round(total_impact / avg_daily_earnings_paise, 2) if avg_daily_earnings_paise > 0 else 0.0
    )
    return {
        "avg_daily_earnings_paise": avg_daily_earnings_paise,
        "cash_before_emi_paise": cash_before_emi_paise,
        "upcoming_emi_paise": upcoming_emi_paise,
        "fraud_loss_paise": fraud_loss_paise,
        "downtime_earnings_lost_paise": downtime_loss,
        "total_impact_paise": total_impact,
        "projected_cash_after_impact_paise": projected_cash,
        "emi_shortfall_paise": shortfall,
        "days_of_earnings_lost": days_lost,
    }


async def build_twin_impact_explanation(
    req: TwinImpactRequest,
    computed: dict[str, int | float],
    provider: AIProvider | None = None,
) -> tuple[str, bool]:
    """Generate a localized explanation with numeric post-verification and deterministic fallback."""
    lang = normalize_lang_code(req.language)
    fraud_rs = int(computed["fraud_loss_paise"]) // 100
    downtime_rs = int(computed["downtime_earnings_lost_paise"]) // 100
    impact_rs = int(computed["total_impact_paise"]) // 100
    emi_rs = int(computed["upcoming_emi_paise"]) // 100
    proj_rs = int(computed["projected_cash_after_impact_paise"]) // 100
    shortfall_rs = int(computed["emi_shortfall_paise"]) // 100
    days_eq = float(computed["days_of_earnings_lost"])

    template_text = get_localized_string(
        _TWIN_TEMPLATES,
        lang,
        fraud=fraud_rs,
        days=req.accident_downtime_days,
        downtime=downtime_rs,
        impact=impact_rs,
        emi=emi_rs,
        proj=proj_rs,
        shortfall=shortfall_rs,
        days_eq=days_eq,
    )

    if provider is None or provider.metadata().is_mock:
        return template_text, True

    allowed = {
        float(fraud_rs),
        float(req.accident_downtime_days),
        float(downtime_rs),
        float(impact_rs),
        float(emi_rs),
        float(proj_rs),
        float(abs(proj_rs)),
        float(shortfall_rs),
        round(days_eq, 1),
        round(days_eq, 2),
        float(int(computed["cash_before_emi_paise"]) // 100),
        float(int(computed["avg_daily_earnings_paise"]) // 100),
    }
    try:
        res = await provider.generate_text(
            f"Write a short, empathetic 2-sentence explanation in {lang} of this financial impact. "
            "Use ONLY the exact numbers provided. Do not invent any new numbers or percentages.",
            f"Facts (INR): fraud_loss={fraud_rs}, downtime_days={req.accident_downtime_days}, "
            f"downtime_loss={downtime_rs}, total_impact={impact_rs}, upcoming_emi={emi_rs}, "
            f"projected_cash={proj_rs}, emi_shortfall={shortfall_rs}, days_of_earnings_lost={days_eq:.1f}.",
            temperature=0.1,
            max_tokens=200,
        )
        ok, _ = verify_numbers_in_text(res.text, allowed)
        if ok and res.text.strip():
            return res.text.strip(), True
    except AIProviderUnavailableError:
        pass
    return template_text, True
