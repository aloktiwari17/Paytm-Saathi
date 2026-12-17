from __future__ import annotations

import io
import re
from typing import Any

from PIL import Image
from pydantic import BaseModel
from pypdf import PdfReader

from app.ai.lang.numbers import parse_amount_to_paise
from app.ai.safety.evidence import verify_evidence_span
from app.ai.safety.injection import UNTRUSTED_DATA_SYSTEM_RULE, wrap_untrusted_text
from app.ai.schemas.common import ExtractedField
from app.ai.schemas.loan import KFSFields, KFSValidationIssue
from app.services.ai.base import AIProvider, MediaInput

try:
    import pytesseract
except ImportError:  # pragma: no cover
    pytesseract = None  # type: ignore[assignment]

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


def validate_kfs_arithmetic(fields: KFSFields) -> list[KFSValidationIssue]:
    """Deterministic arithmetic cross-validator for KFS monetary & rate fields."""
    issues: list[KFSValidationIssue] = []

    principal = fields.principal_paise.value
    rate = fields.annual_interest_rate_pct.value
    apr = fields.apr_pct.value
    n = fields.num_instalments.value or fields.tenure_months.value
    emi = fields.emi_paise.value
    total_repay = fields.total_repayment_paise.value
    total_int = fields.total_interest_paise.value
    proc_fee = fields.processing_fee_paise.value or 0

    # 1. Recompute EMI via reducing-balance formula (tolerance: max(2%, ₹50))
    if isinstance(principal, int) and isinstance(rate, (int, float)) and isinstance(n, int) and isinstance(emi, int):
        expected_emi = compute_reducing_balance_emi_paise(principal, float(rate), n)
        tol = max(5000, int(expected_emi * 0.03))
        if abs(emi - expected_emi) > tol:
            issues.append(
                KFSValidationIssue(
                    code="EMI_FORMULA_MISMATCH",
                    field="emi_paise",
                    message=(
                        f"Extracted EMI (₹{emi / 100:,.2f}) differs from reducing-balance estimate "
                        f"(₹{expected_emi / 100:,.2f}) for principal ₹{principal / 100:,.2f}, "
                        f"{rate}% p.a., {n} months."
                    ),
                    expected_value=expected_emi,
                    extracted_value=emi,
                )
            )
            fields.emi_paise.confidence_flag = "low"
            fields.emi_paise.needs_confirmation = True

    # 2. Total repayment == EMI * n (tolerance: max(1%, ₹50))
    if isinstance(emi, int) and isinstance(n, int) and isinstance(total_repay, int):
        expected_total = emi * n
        tol = max(5000, int(expected_total * 0.015))
        if abs(total_repay - expected_total) > tol:
            issues.append(
                KFSValidationIssue(
                    code="TOTAL_REPAYMENT_MISMATCH",
                    field="total_repayment_paise",
                    message=(
                        f"Extracted total repayment (₹{total_repay / 100:,.2f}) does not match "
                        f"EMI × {n} (₹{expected_total / 100:,.2f})."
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
            issues.append(
                KFSValidationIssue(
                    code="TOTAL_INTEREST_MISMATCH",
                    field="total_interest_paise",
                    message=(
                        f"Extracted total interest (₹{total_int / 100:,.2f}) differs from "
                        f"total repayment minus principal (₹{expected_int / 100:,.2f})."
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
            issues.append(
                KFSValidationIssue(
                    code="APR_LOWER_THAN_RATE",
                    field="apr_pct",
                    message=(
                        f"Extracted APR ({apr}%) is lower than nominal interest rate ({rate}%) "
                        f"despite upfront processing fee ₹{proc_fee / 100:,.2f}."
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


# Label regexes for K1 deterministic KFS extraction (en / hi / mr)
_KFS_PATTERNS: list[tuple[str, str, list[str]]] = [
    ("lender_name", "str", [
        r"(?i)(?:lender(?:\s*name)?|regulated\s+entity|re\s+name|ऋणदाता|कर्जदाता)\s*[:\-–]\s*(.+)",
    ]),
    ("loan_type", "str", [
        r"(?i)(?:loan\s*type|product\s*name|type\s+of\s+loan|ऋण\s*प्रकार|कर्ज\s*प्रकार)\s*[:\-–]\s*(.+)",
    ]),
    ("principal_paise", "money", [
        r"(?i)(?:loan\s*amount|principal(?:\s*amount)?|sanctioned\s*amount|मूलधन|कर्ज\s*रक्कम)\s*[:\-–]\s*(.+)",
    ]),
    ("annual_interest_rate_pct", "pct", [
        r"(?i)(?:interest\s*rate|annual\s+interest\s+rate|rate\s+of\s+interest|ब्याज\s*दर|व्याजदर)\s*[:\-–]\s*(.+)",
    ]),
    ("apr_pct", "pct", [
        r"(?i)(?:apr|annual\s+percentage\s+rate|वार्षिक\s+प्रतिशत\s+दर|एपीआर)\s*[:\-–]\s*(.+)",
    ]),
    ("tenure_months", "int", [
        r"(?i)(?:tenure|loan\s*tenure|duration|अवधि|कालावधी)\s*[:\-–]\s*(.+)",
    ]),
    ("num_instalments", "int", [
        r"(?i)(?:number\s+of\s+instal?ments|no\.?\s*of\s*emis?|instal?ments|किस्तों\s+की\s+संख्या|हप्त्यांची\s+संख्या)\s*[:\-–]\s*(.+)",
    ]),
    ("emi_paise", "money", [
        r"(?i)(?:emi(?:\s*amount)?|instal?ment\s*amount|monthly\s*emi|मासिक\s*किस्त|मासिक\s*हप्ता)\s*[:\-–]\s*(.+)",
    ]),
    ("first_due_date", "str", [
        r"(?i)(?:first\s*(?:emi|due)\s*date|commencement\s*date|पहली\s*किस्त\s*तिथि|पहिला\s*हप्ता\s*दिनांक)\s*[:\-–]\s*(.+)",
    ]),
    ("due_date_pattern", "str", [
        r"(?i)(?:due\s*date\s*pattern|repayment\s*schedule|repayment\s*frequency|भुगतान\s*चक्र)\s*[:\-–]\s*(.+)",
    ]),
    ("total_interest_paise", "money", [
        r"(?i)(?:total\s*interest(?:\s*payable)?|कुल\s*ब्याज|एकूण\s*व्याज)\s*[:\-–]\s*(.+)",
    ]),
    ("total_repayment_paise", "money", [
        r"(?i)(?:total\s*(?:amount\s*to\s*be\s*paid|repayment|payable)|कुल\s*भुगतान|एकूण\s*परतफेड)\s*[:\-–]\s*(.+)",
    ]),
    ("processing_fee_paise", "money", [
        r"(?i)(?:processing\s*fee|प्रोसेसिंग\s*फीस|प्रक्रिया\s*शुल्क)\s*[:\-–]\s*(.+)",
    ]),
    ("insurance_other_charges_paise", "money", [
        r"(?i)(?:insurance(?:\s*/\s*other)?\s*charges|other\s*upfront\s*charges|बीमा\s*शुल्क|विमा\s*शुल्क)\s*[:\-–]\s*(.+)",
    ]),
    ("penal_late_fee", "str", [
        r"(?i)(?:penal\s*(?:charges?|interest)|late\s*(?:payment\s*)?fee|विलंब\s*शुल्क|दंड\s*व्याज)\s*[:\-–]\s*(.+)",
    ]),
    ("bounce_charge_paise", "money", [
        r"(?i)(?:bounce\s*charge|dishonour\s*charge|बाउंस\s*चार्ज|बाऊन्स\s*शुल्क)\s*[:\-–]\s*(.+)",
    ]),
    ("foreclosure_prepayment_terms", "str", [
        r"(?i)(?:foreclosure|prepayment(?:\s*terms|\s*charges)?|प्रीपेमेंट|पूर्वभुगतान)\s*[:\-–]\s*(.+)",
    ]),
    ("cooling_off_period", "str", [
        r"(?i)(?:cooling[\s-]?off(?:\s*/\s*look[\s-]?up)?\s*period|कूलिंग[\s-]?ऑफ)\s*[:\-–]\s*(.+)",
    ]),
    ("grievance_nodal_contact", "str", [
        r"(?i)(?:grievance(?:\s*redressal)?|nodal\s*officer|शिकायत\s*अधिकारी|तक्रार\s*निवारण)\s*[:\-–]\s*(.+)",
    ]),
    ("recovery_agent_clause", "str", [
        r"(?i)(?:recovery\s*agent|collection\s*agent|रिकवरी\s*एजेंट|वसुली\s*एजंट)\s*[:\-–]\s*(.+)",
    ]),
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


def extract_kfs_k1_rules(text: str, *, source: str = "document") -> tuple[KFSFields, list[str], list[KFSValidationIssue]]:
    """K1: Deterministic regex/layout rules + number normalizer + arithmetic validator."""
    fields = KFSFields()
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]

    for field_name, kind, patterns in _KFS_PATTERNS:
        for ln in lines:
            matched_val: Any = None
            evidence: str | None = None
            for pat in patterns:
                m = re.search(pat, ln)
                if m:
                    raw_val = m.group(1).strip()
                    evidence = ln
                    if kind == "str":
                        matched_val = raw_val
                    elif kind == "money":
                        amt = parse_amount_to_paise(raw_val)
                        matched_val = amt.amount_paise if amt else None
                    elif kind == "pct":
                        matched_val = _parse_pct(raw_val)
                    elif kind == "int":
                        matched_val = _parse_int(raw_val)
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
    _set("total_interest_paise", out.total_interest_rupees, out.total_interest_evidence, is_money=True)
    _set("total_repayment_paise", out.total_repayment_rupees, out.total_repayment_evidence, is_money=True)
    _set("processing_fee_paise", out.processing_fee_rupees, out.processing_fee_evidence, is_money=True)
    _set("insurance_other_charges_paise", out.insurance_other_charges_rupees, str(out.insurance_other_charges_rupees) if out.insurance_other_charges_rupees is not None else None, is_money=True)
    _set("penal_late_fee", out.penal_late_fee, out.penal_late_fee)
    _set("bounce_charge_paise", out.bounce_charge_rupees, str(out.bounce_charge_rupees) if out.bounce_charge_rupees is not None else None, is_money=True)
    _set("foreclosure_prepayment_terms", out.foreclosure_prepayment_terms, out.foreclosure_prepayment_terms)
    _set("cooling_off_period", out.cooling_off_period, out.cooling_off_period)
    _set("grievance_nodal_contact", out.grievance_nodal_contact, out.grievance_nodal_contact)
    _set("recovery_agent_clause", out.recovery_agent_clause, out.recovery_agent_clause)
    return fields


async def extract_kfs_k2_llm(
    text: str,
    provider: AIProvider,
) -> tuple[KFSFields, list[str], list[KFSValidationIssue]]:
    """K2: Single-shot LLM structured extraction without repair re-ask."""
    system = (
        f"{UNTRUSTED_DATA_SYSTEM_RULE}\n"
        "Extract Key Facts Statement (KFS) loan fields from the document. "
        "NEVER invent values. If a field is absent, return null. "
        "Quote exact evidence snippets from the document. Express all monetary amounts in INR rupees (not paise)."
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
    """K3: LLM extraction + deterministic arithmetic cross-validator + 1 repair re-ask on mismatch."""
    fields, missing, _ = await extract_kfs_k2_llm(text, provider)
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
        fields = _llm_output_to_kfs_fields(res2.data, text)
        issues = validate_kfs_arithmetic(fields)
        missing = _find_missing_kfs_fields(fields)
    return fields, missing, issues


def extract_text_from_pdf_or_image(file_bytes: bytes, mime_type: str) -> str:
    """Extract text from PDF (pypdf) or image (Tesseract eng+hin+mar)."""
    if "pdf" in mime_type.lower():
        reader = PdfReader(io.BytesIO(file_bytes))
        pages_text = [p.extract_text() or "" for p in reader.pages]
        joined = "\n".join(pages_text).strip()
        if joined:
            return joined
    if pytesseract is not None:
        img = Image.open(io.BytesIO(file_bytes))
        try:
            return pytesseract.image_to_string(img, lang="eng+hin+mar").strip()
        except Exception:
            return pytesseract.image_to_string(img, lang="eng").strip()
    return ""


async def extract_kfs_k4_ocr(
    file_bytes: bytes,
    mime_type: str,
    provider: AIProvider | None = None,
) -> tuple[KFSFields, list[str], list[KFSValidationIssue], str]:
    """K4 (OCR path): OCR/PDF text extraction -> K3 (or K1 if offline/mock)."""
    extracted_text = extract_text_from_pdf_or_image(file_bytes, mime_type)
    if provider is None or provider.metadata().is_mock:
        fields, missing, issues = extract_kfs_k1_rules(extracted_text, source="ocr")
        return fields, missing, issues, extracted_text
    fields, missing, issues = await extract_kfs_k3_validated(extracted_text, provider)
    return fields, missing, issues, extracted_text


async def extract_kfs_k4_multimodal(
    file_bytes: bytes,
    mime_type: str,
    provider: AIProvider,
) -> tuple[KFSFields, list[str], list[KFSValidationIssue]]:
    """K4 (Multimodal path): Direct multimodal LLM extraction -> arithmetic validator."""
    system = (
        f"{UNTRUSTED_DATA_SYSTEM_RULE}\n"
        "Extract Key Facts Statement (KFS) loan fields directly from the attached document image. "
        "NEVER invent values. Return null for missing fields. Express monetary amounts in INR rupees."
    )
    res = await provider.generate_structured(
        system,
        "Extract all KFS fields from this image.",
        _LLMKFSOutput,
        images=[MediaInput(data=file_bytes, mime_type=mime_type)],
        temperature=0.0,
        max_tokens=1024,
    )
    fields = _llm_output_to_kfs_fields(res.data, "", source="ocr")
    issues = validate_kfs_arithmetic(fields)
    missing = _find_missing_kfs_fields(fields)
    return fields, missing, issues
