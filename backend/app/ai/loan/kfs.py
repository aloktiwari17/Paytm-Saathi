from __future__ import annotations

import io
import asyncio
from threading import Lock
import re
from typing import Any

from PIL import Image, ImageOps
from pydantic import BaseModel
from pypdf import PdfReader

from app.ai.lang.numbers import parse_amount_to_paise
from app.ai.safety.evidence import verify_evidence_span
from app.ai.safety.injection import UNTRUSTED_DATA_SYSTEM_RULE, wrap_untrusted_text
from app.ai.schemas.common import ExtractedField
from app.ai.schemas.loan import KFSFields, KFSValidationIssue
from app.services.ai.base import AIProvider, MediaInput

from app.ai.ocr import recognize, check_size, UnreadableImage

_pdf_lock = Lock()

try:
    import pypdfium2 as pdfium
except ImportError:  # pragma: no cover
    pdfium = None  # type: ignore[assignment]

DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def compute_reducing_balance_emi_paise(
    principal_paise: int,
    annual_rate_pct: float,
    num_instalments: int,
) -> int:
    """Deterministic reducing-balance EMI calculation in integer paise."""
    if principal_paise <= 0 or num_instalments <= 0:
        return 0
    if annual_rate_pct <= 0:
        return int(round(principal_paise / num_instalments))
    r = (annual_rate_pct / 100.0) / 12.0
    factor = (1.0 + r) ** num_instalments
    emi = principal_paise * r * factor / (factor - 1.0)
    return int(round(emi))


def compute_kfs_verification_status(
    fields: KFSFields,
    issues: list[KFSValidationIssue],
) -> str:
    """Distinguish verified, inconsistent, uncertain (OCR/low-confidence), and incomplete KFS documents."""
    if any(i.severity == "inconsistent" for i in issues):
        return "inconsistent"
    core = (fields.principal_paise, fields.emi_paise, fields.tenure_months)
    if any(c.value is None for c in core):
        return "incomplete"
    if any(i.severity == "uncertain" for i in issues) or any(
        getattr(fields, k).value is not None and getattr(fields, k).confidence_flag == "low"
        for k in (
            "principal_paise",
            "annual_interest_rate_pct",
            "apr_pct",
            "emi_paise",
            "total_repayment_paise",
            "total_interest_paise",
        )
    ):
        return "uncertain"
    return "verified"


def validate_kfs_arithmetic(fields: KFSFields) -> list[KFSValidationIssue]:
    """Deterministic arithmetic cross-validator that distinguishes OCR uncertainty from real financial inconsistency."""
    issues: list[KFSValidationIssue] = []

    principal = fields.principal_paise.value
    rate = fields.annual_interest_rate_pct.value
    apr = fields.apr_pct.value
    n_field = (
        fields.num_instalments if fields.num_instalments.value is not None else fields.tenure_months
    )
    n = n_field.value
    emi = fields.emi_paise.value
    total_repay = fields.total_repayment_paise.value
    total_int = fields.total_interest_paise.value
    proc_fee = fields.processing_fee_paise.value or 0

    def _any_low(*efs: ExtractedField) -> bool:
        return any(ef.confidence_flag == "low" for ef in efs)

    # 1. Recompute EMI via reducing-balance formula (tolerance: max(3%, ₹50))
    if (
        isinstance(principal, int)
        and isinstance(rate, (int, float))
        and isinstance(n, int)
        and isinstance(emi, int)
    ):
        expected_emi = compute_reducing_balance_emi_paise(principal, float(rate), n)
        tol = max(5000, int(expected_emi * 0.03))
        if abs(emi - expected_emi) > tol:
            is_ocr_uncertain = _any_low(
                fields.principal_paise, fields.annual_interest_rate_pct, n_field, fields.emi_paise
            )
            issues.append(
                KFSValidationIssue(
                    code="OCR_UNCERTAINTY" if is_ocr_uncertain else "EMI_FORMULA_MISMATCH",
                    field="emi_paise",
                    severity="uncertain" if is_ocr_uncertain else "inconsistent",
                    message=(
                        f"OCR/extraction uncertainty on EMI (₹{emi / 100:,.2f}) vs reducing-balance estimate "
                        f"(₹{expected_emi / 100:,.2f}); please confirm the printed number."
                        if is_ocr_uncertain
                        else (
                            f"Extracted EMI (₹{emi / 100:,.2f}) differs from reducing-balance estimate "
                            f"(₹{expected_emi / 100:,.2f}) for principal ₹{principal / 100:,.2f}, "
                            f"{rate}% p.a., {n} months."
                        )
                    ),
                    expected_value=expected_emi,
                    extracted_value=emi,
                )
            )
            fields.emi_paise.confidence_flag = "low"
            fields.emi_paise.needs_confirmation = True

    # 2. Total repayment == EMI * n (tolerance: max(1.5%, ₹50))
    if isinstance(emi, int) and isinstance(n, int) and isinstance(total_repay, int):
        expected_total = emi * n
        tol = max(5000, int(expected_total * 0.015))
        if abs(total_repay - expected_total) > tol:
            is_ocr_uncertain = _any_low(fields.emi_paise, n_field, fields.total_repayment_paise)
            issues.append(
                KFSValidationIssue(
                    code="OCR_UNCERTAINTY" if is_ocr_uncertain else "TOTAL_REPAYMENT_MISMATCH",
                    field="total_repayment_paise",
                    severity="uncertain" if is_ocr_uncertain else "inconsistent",
                    message=(
                        f"OCR/extraction uncertainty on total repayment (₹{total_repay / 100:,.2f}) vs EMI × {n} "
                        f"(₹{expected_total / 100:,.2f}); please confirm the printed number."
                        if is_ocr_uncertain
                        else (
                            f"Extracted total repayment (₹{total_repay / 100:,.2f}) does not match "
                            f"EMI × {n} (₹{expected_total / 100:,.2f})."
                        )
                    ),
                    expected_value=expected_total,
                    extracted_value=total_repay,
                )
            )
            fields.total_repayment_paise.confidence_flag = "low"
            fields.total_repayment_paise.needs_confirmation = True

    # 3. Total interest == total_repayment - principal
    if isinstance(principal, int) and isinstance(total_repay, int) and isinstance(total_int, int):
        expected_int = total_repay - principal
        tol = max(5000, int(max(expected_int, 1) * 0.03))
        if abs(total_int - expected_int) > tol:
            is_ocr_uncertain = _any_low(
                fields.principal_paise, fields.total_repayment_paise, fields.total_interest_paise
            )
            issues.append(
                KFSValidationIssue(
                    code="OCR_UNCERTAINTY" if is_ocr_uncertain else "TOTAL_INTEREST_MISMATCH",
                    field="total_interest_paise",
                    severity="uncertain" if is_ocr_uncertain else "inconsistent",
                    message=(
                        f"OCR/extraction uncertainty on total interest (₹{total_int / 100:,.2f}) vs "
                        f"total repayment minus principal (₹{expected_int / 100:,.2f}); please confirm."
                        if is_ocr_uncertain
                        else (
                            f"Extracted total interest (₹{total_int / 100:,.2f}) differs from "
                            f"total repayment minus principal (₹{expected_int / 100:,.2f})."
                        )
                    ),
                    expected_value=expected_int,
                    extracted_value=total_int,
                )
            )
            fields.total_interest_paise.confidence_flag = "low"
            fields.total_interest_paise.needs_confirmation = True

    # 4. APR consistency: when upfront fees > 0, APR must be >= nominal annual interest rate
    if isinstance(rate, (int, float)) and isinstance(apr, (int, float)):
        if isinstance(proc_fee, int) and proc_fee > 0 and float(apr) + 0.05 < float(rate):
            is_ocr_uncertain = _any_low(
                fields.annual_interest_rate_pct, fields.apr_pct, fields.processing_fee_paise
            )
            issues.append(
                KFSValidationIssue(
                    code="OCR_UNCERTAINTY" if is_ocr_uncertain else "APR_LOWER_THAN_RATE",
                    field="apr_pct",
                    severity="uncertain" if is_ocr_uncertain else "inconsistent",
                    message=(
                        f"OCR/extraction uncertainty on APR ({apr}%) vs nominal rate ({rate}%); please confirm."
                        if is_ocr_uncertain
                        else (
                            f"Extracted APR ({apr}%) is lower than nominal interest rate ({rate}%) "
                            f"despite upfront processing fee ₹{proc_fee / 100:,.2f}."
                        )
                    ),
                    expected_value=rate,
                    extracted_value=apr,
                )
            )
            fields.apr_pct.confidence_flag = "low"
            fields.apr_pct.needs_confirmation = True

    return issues


def _find_missing_kfs_fields(fields: KFSFields) -> list[str]:
    missing: list[str] = []
    for name in KFSFields.model_fields:
        ef: ExtractedField = getattr(fields, name)
        if ef.value is None or ef.value == "":
            missing.append(name)
    return missing


# Label regexes for K1 deterministic KFS extraction (en / hi / mr + RBI Annex-A table rows)
_KFS_PATTERNS: list[tuple[str, str, list[str]]] = [
    (
        "lender_name",
        "str",
        [
            r"(?i)(?:name\s+of\s+(?:the\s+)?(?:lender|regulated\s+entity|re)|lender(?:\s*name)?|regulated\s+entity|re\s+name|bank\s*/\s*nbfc|ऋणदाता|कर्जदाता)(?:\s*[:\-–|]\s*|\s+)(.+)",
        ],
    ),
    (
        "loan_type",
        "str",
        [
            r"(?i)(?:loan\s*type|product\s*name|type\s+of\s+loan|facility\s+type|ऋण\s*प्रकार|कर्ज\s*प्रकार)(?:\s*[:\-–|]\s*|\s+)(.+)",
        ],
    ),
    (
        "principal_paise",
        "money",
        [
            r"(?i)(?:sanctioned\s+loan\s+amount|loan\s*amount(?:\s*\(in\s*rupees\))?|principal(?:\s*amount)?|sanctioned\s*amount|amount\s+financed|मूलधन|कर्ज\s*रक्कम)(?:\s*[:\-–|]\s*|\s+)(.+)",
        ],
    ),
    (
        "annual_interest_rate_pct",
        "pct",
        [
            r"(?i)(?:annual\s+interest\s+rate|rate\s+of\s+interest(?:\s*\([^)]*\))?|interest\s*rate(?:\s*\([^)]*\))?|roi\s*\(?p\.?a\.?\)?|ब्याज\s*दर|व्याजदर)(?:\s*[:\-–|]\s*|\s+)(.+)",
        ],
    ),
    (
        "apr_pct",
        "pct",
        [
            r"(?i)(?:\(\s*apr\s*\)|annual\s+percentage\s+rate(?:\s*\(apr\))?|apr(?:\s*\([^)]*\))?|effective\s+annualised\s+rate|वार्षिक\s+प्रतिशत\s+दर|एपीआर)(?:\s*[:\-–|]\s*|\s+)(.+)",
        ],
    ),
    (
        "tenure_months",
        "int",
        [
            r"(?i)(?:loan\s*tenure(?:\s*\([^)]*\))?|tenure(?:\s*\([^)]*\))?|loan\s+term|duration|अवधि|कालावधी)(?:\s*[:\-–|]\s*|\s+)(.+)",
        ],
    ),
    (
        "num_instalments",
        "int",
        [
            r"(?i)(?:number\s+of\s+instal?ments|no\.?\s*of\s*(?:emis?|instal?ments)|total\s+instal?ments|instal?ments|किस्तों\s+की\s+संख्या|हप्त्यांची\s+संख्या)(?:\s*[:\-–|]\s*|\s+)(.+)",
        ],
    ),
    (
        "emi_paise",
        "money",
        [
            r"(?i)^(?!.*(?:penal|overdue|bounce|cheque|late\s*fee))(?:[\d.]+\s+)?(?:equated\s+monthly\s+instal?ment(?:\s*\(emi\))?|monthly\s*(?:emi|instal?ment)|emi(?:\s*amount)?|instal?ment\s*amount|मासिक\s*किस्त|मासिक\s*हप्ता)(?:\s*[:\-–|]\s*|\s+)(.+)",
        ],
    ),
    (
        "first_due_date",
        "str",
        [
            r"(?i)(?:first\s*(?:emi|due|instal?ment)\s*date|commencement\s*date|start\s+date\s+of\s+emi|पहली\s*किस्त\s*तिथि|पहिला\s*हप्ता\s*दिनांक)(?:\s*[:\-–|]\s*|\s+)(.+)",
        ],
    ),
    (
        "due_date_pattern",
        "str",
        [
            r"(?i)(?:due\s*date\s*pattern|repayment\s*schedule|repayment\s*frequency|emi\s+due\s+day|भुगतान\s*चक्र)(?:\s*[:\-–|]\s*|\s+)(.+)",
        ],
    ),
    (
        "total_interest_paise",
        "money",
        [
            r"(?i)(?:total\s*interest(?:\s*charge|\s*payable)?(?:\s*during\s+the\s+entire\s+tenor)?|कुल\s*ब्याज|एकूण\s*व्याज)(?:\s*[:\-–|]\s*|\s+)(.+)",
        ],
    ),
    (
        "total_repayment_paise",
        "money",
        [
            r"(?i)(?:total\s*(?:amount\s*to\s*be\s*paid|repayment|payable)(?:\s*by\s+the\s+borrower)?|कुल\s*भुगतान|एकूण\s*परतफेड)(?:\s*[:\-–|]\s*|\s+)(.+)",
        ],
    ),
    (
        "processing_fee_paise",
        "money",
        [
            r"(?i)(?:processing\s*(?:fee|charges?)|upfront\s+processing\s+fee|प्रोसेसिंग\s*फीस|प्रक्रिया\s*शुल्क)(?:\s*[:\-–|]\s*|\s+)(.+)",
        ],
    ),
    (
        "insurance_other_charges_paise",
        "money",
        [
            r"(?i)(?:insurance(?:\s*/\s*other)?\s*charges|other\s*upfront\s*charges|credit\s+shield\s*/\s*insurance|बीमा\s*शुल्क|विमा\s*शुल्क)(?:\s*[:\-–|]\s*|\s+)(.+)",
        ],
    ),
    (
        "penal_late_fee",
        "str",
        [
            r"(?i)(?:penal\s*(?:charges?|interest)|late\s*(?:payment\s*)?(?:fee|charges?)|overdue\s+charges?|विलंब\s*शुल्क|दंड\s*व्याज)(?:\s*[:\-–|]\s*|\s+)(.+)",
        ],
    ),
    (
        "bounce_charge_paise",
        "money",
        [
            r"(?i)(?:(?:cheque\s*/\s*nach\s*/\s*e-?mandate\s*)?bounce\s*charges?|dishonour\s*charges?|बाउंस\s*चार्ज|बाऊन्स\s*शुल्क)(?:\s*[:\-–|]\s*|\s+)(.+)",
        ],
    ),
    (
        "foreclosure_prepayment_terms",
        "str",
        [
            r"(?i)(?:foreclosure(?:\s*charges|\s*terms)?|prepayment(?:\s*terms|\s*charges)?|part[\s-]?payment|प्रीपेमेंट|पूर्वभुगतान)(?:\s*[:\-–|]\s*|\s+)(.+)",
        ],
    ),
    (
        "cooling_off_period",
        "str",
        [
            r"(?i)(?:cooling[\s-]?off(?:\s*/\s*look[\s-]?up)?\s*period|look[\s-]?up\s+period|कूलिंग[\s-]?ऑफ)(?:\s*[:\-–|]\s*|\s+)(.+)",
        ],
    ),
    (
        "grievance_nodal_contact",
        "str",
        [
            r"(?i)(?:grievance(?:\s*redressal)?(?:\s*officer)?|nodal\s*officer|शिकायत\s*अधिकारी|तक्रार\s*निवारण)(?:\s*[:\-–|]\s*|\s+)(.+)",
        ],
    ),
    (
        "recovery_agent_clause",
        "str",
        [
            r"(?i)(?:recovery\s*agent|collection\s*agent|lsp\s*/\s*recovery|रिकवरी\s*एजेंट|वसुली\s*एजंट)(?:\s*[:\-–|]\s*|\s+)(.+)",
        ],
    ),
]


def _parse_pct(raw: str) -> float | None:
    ascii_raw = raw.translate(DEVANAGARI_DIGITS)
    m = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*%?", ascii_raw)
    if not m:
        return None
    try:
        return float(m.group(1))
    except ValueError:
        return None


def _parse_int(raw: str) -> int | None:
    ascii_raw = raw.translate(DEVANAGARI_DIGITS)
    m = re.search(r"([0-9]+)", ascii_raw)
    if not m:
        return None
    return int(m.group(1))


def _coerce_k1_value(kind: str, raw_val: str) -> Any:
    if kind == "str":
        return raw_val
    if kind == "money":
        amt = parse_amount_to_paise(raw_val)
        return amt.amount_paise if amt else None
    if kind == "pct":
        return _parse_pct(raw_val)
    if kind == "int":
        return _parse_int(raw_val)
    return None


def extract_kfs_k1_rules(
    text: str, *, source: str = "document"
) -> tuple[KFSFields, list[str], list[KFSValidationIssue]]:
    """K1: Deterministic regex/layout rules (single-line + multi-line RBI table) + arithmetic validator."""
    fields = KFSFields()
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]

    for field_name, kind, patterns in _KFS_PATTERNS:
        for idx, ln in enumerate(lines):
            if field_name == "annual_interest_rate_pct" and re.search(r"\(\s*APR\s*\)", ln, re.I):
                continue
            matched_val: Any = None
            evidence: str | None = None
            for pat in patterns:
                m = re.search(pat, ln)
                if m:
                    raw_val = m.group(1).strip()
                    evidence = ln
                    matched_val = _coerce_k1_value(kind, raw_val)
                    break
            # Multi-line table layout support: label ends the line, value is on the next line
            if matched_val is None and idx + 1 < len(lines):
                for pat in patterns:
                    label_only_pat = pat.replace(r"(?:\s*[:\-–|]\s*|\s+)(.+)", r"\s*[:\-–|]?\s*$")
                    if re.search(label_only_pat, ln):
                        nxt = lines[idx + 1]
                        cand_val = _coerce_k1_value(kind, nxt)
                        if cand_val is not None:
                            matched_val = cand_val
                            evidence = f"{ln} {nxt}"
                            break
            if matched_val is not None:
                setattr(
                    fields,
                    field_name,
                    ExtractedField(
                        value=matched_val,
                        evidence=evidence,
                        confidence_flag="ok",
                        needs_confirmation=False,
                        source=source,  # type: ignore[arg-type]
                    ),
                )
                break

    # Backfill num_instalments from tenure_months if omitted
    if fields.num_instalments.value is None and isinstance(fields.tenure_months.value, int):
        fields.num_instalments = ExtractedField(
            value=fields.tenure_months.value,
            evidence=fields.tenure_months.evidence,
            confidence_flag="ok",
            needs_confirmation=False,
            source=source,  # type: ignore[arg-type]
        )

    issues = validate_kfs_arithmetic(fields)
    missing = _find_missing_kfs_fields(fields)
    return fields, missing, issues


class _LLMKFSOutput(BaseModel):
    lender_name: str | None = None
    lender_name_evidence: str | None = None
    loan_type: str | None = None
    loan_type_evidence: str | None = None
    principal_rupees: float | None = None
    principal_evidence: str | None = None
    annual_interest_rate_pct: float | None = None
    interest_rate_evidence: str | None = None
    apr_pct: float | None = None
    apr_evidence: str | None = None
    tenure_months: int | None = None
    tenure_evidence: str | None = None
    num_instalments: int | None = None
    emi_rupees: float | None = None
    emi_evidence: str | None = None
    first_due_date: str | None = None
    first_due_date_evidence: str | None = None
    due_date_pattern: str | None = None
    total_interest_rupees: float | None = None
    total_interest_evidence: str | None = None
    total_repayment_rupees: float | None = None
    total_repayment_evidence: str | None = None
    processing_fee_rupees: float | None = None
    processing_fee_evidence: str | None = None
    insurance_other_charges_rupees: float | None = None
    penal_late_fee: str | None = None
    bounce_charge_rupees: float | None = None
    foreclosure_prepayment_terms: str | None = None
    cooling_off_period: str | None = None
    grievance_nodal_contact: str | None = None
    recovery_agent_clause: str | None = None


def _llm_output_to_kfs_fields(
    out: _LLMKFSOutput,
    source_text: str,
    *,
    source: str = "document",
) -> KFSFields:
    fields = KFSFields()

    def _set(name: str, val: Any, ev: str | None, is_money: bool = False) -> None:
        if val is None or val == "":
            return
        final_val = int(round(float(val) * 100)) if is_money else val
        ev_ok = verify_evidence_span(ev, source_text) if source_text else bool(ev)
        setattr(
            fields,
            name,
            ExtractedField(
                value=final_val,
                evidence=ev,
                confidence_flag="ok" if ev_ok else "low",
                needs_confirmation=not ev_ok,
                source=source,  # type: ignore[arg-type]
            ),
        )

    _set("lender_name", out.lender_name, out.lender_name_evidence)
    _set("loan_type", out.loan_type, out.loan_type_evidence)
    _set("principal_paise", out.principal_rupees, out.principal_evidence, is_money=True)
    _set("annual_interest_rate_pct", out.annual_interest_rate_pct, out.interest_rate_evidence)
    _set("apr_pct", out.apr_pct, out.apr_evidence)
    _set("tenure_months", out.tenure_months, out.tenure_evidence)
    _set("num_instalments", out.num_instalments or out.tenure_months, out.tenure_evidence)
    _set("emi_paise", out.emi_rupees, out.emi_evidence, is_money=True)
    _set("first_due_date", out.first_due_date, out.first_due_date_evidence)
    _set("due_date_pattern", out.due_date_pattern, out.due_date_pattern)
    _set(
        "total_interest_paise",
        out.total_interest_rupees,
        out.total_interest_evidence,
        is_money=True,
    )
    _set(
        "total_repayment_paise",
        out.total_repayment_rupees,
        out.total_repayment_evidence,
        is_money=True,
    )
    _set(
        "processing_fee_paise",
        out.processing_fee_rupees,
        out.processing_fee_evidence,
        is_money=True,
    )
    _set(
        "insurance_other_charges_paise",
        out.insurance_other_charges_rupees,
        str(out.insurance_other_charges_rupees)
        if out.insurance_other_charges_rupees is not None
        else None,
        is_money=True,
    )
    _set("penal_late_fee", out.penal_late_fee, out.penal_late_fee)
    _set(
        "bounce_charge_paise",
        out.bounce_charge_rupees,
        str(out.bounce_charge_rupees) if out.bounce_charge_rupees is not None else None,
        is_money=True,
    )
    _set(
        "foreclosure_prepayment_terms",
        out.foreclosure_prepayment_terms,
        out.foreclosure_prepayment_terms,
    )
    _set("cooling_off_period", out.cooling_off_period, out.cooling_off_period)
    _set("grievance_nodal_contact", out.grievance_nodal_contact, out.grievance_nodal_contact)
    _set("recovery_agent_clause", out.recovery_agent_clause, out.recovery_agent_clause)
    return fields


def _merge_kfs_backfill(primary: KFSFields, fallback: KFSFields) -> KFSFields:
    """Fill any missing fields in primary from fallback without overwriting extracted primary fields."""
    merged = primary.model_copy(deep=True)
    for name in KFSFields.model_fields:
        p_ef: ExtractedField = getattr(merged, name)
        f_ef: ExtractedField = getattr(fallback, name)
        if (p_ef.value is None or p_ef.value == "") and f_ef.value is not None and f_ef.value != "":
            setattr(merged, name, f_ef.model_copy(deep=True))
    return merged


async def extract_kfs_k2_llm(
    text: str,
    provider: AIProvider,
) -> tuple[KFSFields, list[str], list[KFSValidationIssue]]:
    """K2: Single-shot LLM structured extraction without repair re-ask."""
    system = (
        f"{UNTRUSTED_DATA_SYSTEM_RULE}\n"
        "Extract Key Facts Statement (KFS) loan fields from the document (any Indian bank/NBFC/digital lender layout). "
        "NEVER invent values. If a field is absent, return null. "
        "Quote exact verbatim evidence snippets from the document. Express all monetary amounts in INR rupees (not paise)."
    )
    res = await provider.generate_structured(
        system,
        wrap_untrusted_text(text),
        _LLMKFSOutput,
        temperature=0.0,
        max_tokens=1024,
    )
    fields = _llm_output_to_kfs_fields(res.data, text)
    missing = _find_missing_kfs_fields(fields)
    return fields, missing, []


async def extract_kfs_k3_validated(
    text: str,
    provider: AIProvider,
) -> tuple[KFSFields, list[str], list[KFSValidationIssue]]:
    """K3: Hybrid LLM structured extraction + rule backfill + deterministic arithmetic validator + 1 repair re-ask."""
    fields, _, _ = await extract_kfs_k2_llm(text, provider)
    k1_fields, _, _ = extract_kfs_k1_rules(text)
    fields = _merge_kfs_backfill(fields, k1_fields)
    issues = validate_kfs_arithmetic(fields)
    if issues and not provider.metadata().is_mock:
        issue_summary = "\n".join(f"- {i.field}: {i.message}" for i in issues)
        repair_system = (
            f"{UNTRUSTED_DATA_SYSTEM_RULE}\n"
            "Re-check the KFS document carefully because an arithmetic verification flagged discrepancies:\n"
            f"{issue_summary}\n"
            "If the document itself has inconsistent numbers, keep the exact numbers printed in the document. "
            "If you misread a digit, correct it."
        )
        res2 = await provider.generate_structured(
            repair_system,
            wrap_untrusted_text(text),
            _LLMKFSOutput,
            temperature=0.0,
            max_tokens=1024,
        )
        fields = _merge_kfs_backfill(_llm_output_to_kfs_fields(res2.data, text), k1_fields)
        issues = validate_kfs_arithmetic(fields)
    missing = _find_missing_kfs_fields(fields)
    return fields, missing, issues


def _preprocess_image_for_ocr(img: Image.Image) -> Image.Image:
    """Normalize EXIF orientation, upscale low-res phone photos, and boost contrast for OCR."""
    check_size(*img.size)
    img = ImageOps.exif_transpose(img).convert("RGB")
    if img.width < 1200:
        scale = min(1200 / img.width, 3200 / img.height)
        img = img.resize((int(img.width * scale), int(img.height * scale)), Image.Resampling.LANCZOS)
    return ImageOps.autocontrast(ImageOps.grayscale(img))


def _ocr_pil_image(img: Image.Image, language="auto") -> str:
    return recognize(_preprocess_image_for_ocr(img), language)[0]


def render_pdf_pages_to_png(file_bytes: bytes, *, max_pages: int = 4, scale: float = 2.0):
    # PDFium does not support concurrent calls across worker threads.
    with _pdf_lock:
        try:
            return _render_pages(file_bytes, max_pages=max_pages, scale=scale)
        except Exception as exc:
            raise UnreadableImage("PDF cannot be rendered") from exc


def _render_pages(
    file_bytes: bytes,
    *,
    max_pages: int = 4,
    scale: float = 2.0,
) -> list[bytes]:
    """Render PDF pages to PNG bytes via pypdfium2 for scanned-PDF OCR and multimodal vision."""
    if pdfium is None:
        return []
    pngs: list[bytes] = []
    doc = pdfium.PdfDocument(file_bytes)
    try:
        n_pages = min(len(doc), max_pages)
        for i in range(n_pages):
            page = doc[i]
            check_size(*(int(v * scale) for v in page.get_size()))
            bitmap = page.render(scale=scale)
            pil_img = bitmap.to_pil()
            buf = io.BytesIO()
            pil_img.save(buf, format="PNG")
            pngs.append(buf.getvalue())
            page.close()
    finally:
        doc.close()
    return pngs


def extract_text_from_pdf_or_image(file_bytes: bytes, mime_type: str, language="auto") -> str:
    """Extract text from native PDF (pypdf), scanned PDF (pypdfium2 + local OCR), or image (local OCR)."""
    is_pdf = "pdf" in mime_type.lower() or file_bytes[:4] == b"%PDF"
    if is_pdf:
        try:
            reader = PdfReader(io.BytesIO(file_bytes))
            pages_text = [p.extract_text() or "" for p in reader.pages]
            joined = "\n".join(pages_text).strip()
            if joined and all(t.strip() for t in pages_text):
                return joined
        except Exception:
            joined = ""
        # Use the text layer on digital pages and OCR only where it is missing.
        page_pngs = render_pdf_pages_to_png(file_bytes, max_pages=4, scale=2.0)
        if page_pngs:
            ocr_pages = []
            for i, png in enumerate(page_pngs):
                if joined and pages_text[i].strip():
                    ocr_pages.append(pages_text[i])
                else:
                    with Image.open(io.BytesIO(png)) as page:
                        ocr_pages.append(_ocr_pil_image(page, language))
            ocr_joined = "\n".join(p for p in ocr_pages if p).strip()
            if ocr_joined:
                return ocr_joined
        if not joined:
            raise UnreadableImage("No readable PDF pages")
        return joined

    try:
        with Image.open(io.BytesIO(file_bytes)) as img:
            return _ocr_pil_image(img, language)
    except (OSError, Image.DecompressionBombError) as exc:
        raise UnreadableImage("Invalid document") from exc


async def extract_kfs_k4_ocr(
    file_bytes: bytes,
    mime_type: str,
    provider: AIProvider | None = None,
    language: str = "auto",
) -> tuple[KFSFields, list[str], list[KFSValidationIssue], str]:
    """K4 (OCR path): Native PDF / Scanned PDF / Photo OCR -> K3 (or K1 if offline/mock)."""
    extracted_text = await asyncio.to_thread(extract_text_from_pdf_or_image, file_bytes, mime_type, language)
    if provider is None or provider.metadata().is_mock:
        fields, missing, issues = extract_kfs_k1_rules(extracted_text, source="ocr")
        return fields, missing, issues, extracted_text
    fields, missing, issues = await extract_kfs_k3_validated(extracted_text, provider)
    return fields, missing, issues, extracted_text


async def extract_kfs_k4_multimodal(
    file_bytes: bytes,
    mime_type: str,
    provider: AIProvider,
    language: str = "auto",
) -> tuple[KFSFields, list[str], list[KFSValidationIssue]]:
    """K4 (Multimodal path): Direct multimodal LLM extraction on images OR rendered PDF pages + arithmetic validator."""
    is_pdf = "pdf" in mime_type.lower() or file_bytes[:4] == b"%PDF"
    media_inputs: list[MediaInput] = []
    if is_pdf:
        for png in await asyncio.to_thread(render_pdf_pages_to_png, file_bytes):
            media_inputs.append(MediaInput(data=png, mime_type="image/png"))
    else:
        media_inputs.append(MediaInput(data=file_bytes, mime_type=mime_type or "image/png"))

    ocr_text = await asyncio.to_thread(extract_text_from_pdf_or_image, file_bytes, mime_type, language)
    if not media_inputs:
        fields, missing, issues = await extract_kfs_k3_validated(ocr_text, provider)
        return fields, missing, issues

    system = (
        f"{UNTRUSTED_DATA_SYSTEM_RULE}\n"
        "Extract Key Facts Statement (KFS) loan fields directly from the attached document page image(s). "
        "Handle any Indian bank/NBFC table layout, scanned copy, or mobile photograph. "
        "NEVER invent values. Return null for missing fields. Quote verbatim evidence snippets from the document. "
        "Express all monetary amounts in INR rupees (not paise)."
    )
    res = await provider.generate_structured(
        system,
        "Extract all KFS fields from this loan document.",
        _LLMKFSOutput,
        images=media_inputs,
        temperature=0.0,
        max_tokens=1024,
    )
    fields = _llm_output_to_kfs_fields(res.data, ocr_text, source="ocr")
    if ocr_text:
        k1_fields, _, _ = extract_kfs_k1_rules(ocr_text, source="ocr")
        fields = _merge_kfs_backfill(fields, k1_fields)
    issues = validate_kfs_arithmetic(fields)
    missing = _find_missing_kfs_fields(fields)
    return fields, missing, issues
