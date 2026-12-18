"""Evidence retrieval and conservative policy claim verification heuristics."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from enum import Enum

from .nli import predict_nli


class Verdict(str, Enum):
    SUPPORTED = "SUPPORTED"
    PARTIALLY_SUPPORTED = "PARTIALLY_SUPPORTED"
    CONTRADICTED = "CONTRADICTED"
    UNSUPPORTED_ASSUMPTION = "UNSUPPORTED_ASSUMPTION"
    NOT_ENOUGH_EVIDENCE = "NOT_ENOUGH_EVIDENCE"


@dataclass(frozen=True)
class ClaimResult:
    claim: str
    verdict: Verdict
    evidence: list[str]
    nli_prediction: dict | None
    rule_findings: list[str]
    explanation: str

    def to_dict(self) -> dict:
        result = asdict(self)
        result["verdict"] = self.verdict.value
        return result


STOPWORDS = set("a an and are as at be been being by can could did do does for from had has have if in into is it may might must of on or our shall should than that the their then this to was were will with would you your we".split())
WORD_RE = re.compile(r"[a-z]+(?:'[a-z]+)?|\d+(?:\.\d+)?%?", re.I)
SYNONYMS = {
    "send": "return", "sending": "return", "sent": "return", "ship": "return",
    "buyers": "customer", "buyer": "customer", "customers": "customer", "goods": "item", "items": "item",
    "receipt": "proof", "receipts": "proof", "show": "include", "shows": "include", "accompanied": "include",
    "later": "within", "than": "within", "back": "return", "residents": "resident",
    "moneyback": "refund", "reimburse": "refund", "reimbursed": "refund", "reimbursement": "refund",
    "purchase": "buy", "bought": "buy", "purchased": "buy", "within": "within",
    "required": "mandatory", "must": "mandatory", "mandatory": "mandatory",
    "optional": "optional", "may": "optional", "can": "optional",
    "business": "business", "working": "business", "calendar": "calendar",
}
NEGATIONS = {"no", "not", "never", "cannot", "can't", "without", "doesn't", "isn't", "won't", "neither"}
CONDITIONS = {"if", "unless", "only", "eligible", "eligibility", "provided", "except", "exception", "when", "after", "before", "subject"}
UNIVERSALS = {"all", "every", "everyone", "always", "anyone", "guaranteed", "automatically"}
ACTION_WORDS = {"cover", "covers", "covered", "include", "includes", "including", "provide", "provides", "allow", "allows", "accept", "accepts", "receive", "receives", "refund", "refunds", "require", "requires", "return", "returns", "reimburse", "reimburses", "offer", "offers"}


def _sentences(text: str) -> list[str]:
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+|\n+", text.strip()) if part.strip()]


def _words(text: str) -> list[str]:
    return [word.lower() for word in WORD_RE.findall(text)]


def _concepts(text: str) -> set[str]:
    return {SYNONYMS.get(word, word) for word in _words(text) if word not in STOPWORDS}


def _number_units(text: str) -> set[tuple[str, str]]:
    pattern = re.compile(r"\b(\d+(?:\.\d+)?)\s*(calendar\s+days?|business\s+days?|working\s+days?|days?|weeks?|months?|years?|hours?|dollars?|%|percent)\b", re.I)
    found = set()
    for number, unit in pattern.findall(text):
        unit = re.sub(r"\s+", " ", unit.lower())
        if unit.startswith("working"):
            unit = "business days"
        found.add((number, unit.rstrip("s")))
    # Catch standalone numerals and dates too; keep these distinct from quantities.
    for date in _dates(text):
        found.add((date, "date"))
    return found


def _dates(text: str) -> set[str]:
    months = "january|february|march|april|may|june|july|august|september|october|november|december"
    month_dates = re.findall(rf"\b(?:{months})\s+\d{{1,2}}(?:st|nd|rd|th)?(?:,?\s+\d{{4}})?\b", text, re.I)
    numeric_dates = re.findall(r"\b(?:\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{2,4})\b", text)
    return {date.lower() for date in month_dates + numeric_dates}


def _rank_evidence(claim: str, passages: list[str]) -> list[tuple[float, str]]:
    wanted = _concepts(claim)
    if not wanted:
        return []
    ranked = []
    for passage in passages:
        available = _concepts(passage)
        overlap = wanted & available
        score = len(overlap) / len(wanted)
        if score >= 0.15:
            ranked.append((score, passage))
    return sorted(ranked, key=lambda row: row[0], reverse=True)[:3]


def _has_negation(text: str) -> bool:
    normalized = re.sub(r"\bno later than\b", "", text.lower())
    return bool(set(_words(normalized)) & NEGATIONS)


def _lexical_polarity_conflict(claim: str, evidence: str) -> bool:
    antonyms = {"unopened": "opened", "ineligible": "eligible", "inactive": "active", "nonrefundable": "refundable", "disabled": "enabled", "unavailable": "available", "uncovered": "covered"}
    claim_words, evidence_words = set(_words(claim)), set(_words(evidence))
    return any((negative in claim_words and positive in evidence_words) or (positive in claim_words and negative in evidence_words) for negative, positive in antonyms.items())


def _rule_findings(claim: str, evidence: list[str]) -> tuple[list[str], bool, bool]:
    """Return findings, hard contradiction, and omitted-condition flags."""
    if not evidence:
        return [], False, False
    ev = " ".join(evidence).lower()
    cl = claim.lower()
    findings: list[str] = []
    contradiction = False
    missing_condition = False

    claim_nums, evidence_nums = _number_units(claim), _number_units(ev)
    period_underspecified = False
    if claim_nums and evidence_nums:
        for number, unit in claim_nums:
            matching_value = {(n, u) for n, u in evidence_nums if n == number}
            if not matching_value:
                findings.append(f"Numerical mismatch: claim says {number} {unit}; evidence gives a different value.")
                contradiction = True
            elif unit not in {u for _, u in matching_value}:
                evidence_units = {u for _, u in matching_value}
                if unit == "day" or evidence_units == {"day"}:
                    findings.append(f"Period specificity mismatch: claim says {unit}, while evidence specifies {', '.join(sorted(evidence_units))}.")
                    period_underspecified = True
                else:
                    findings.append(f"Unit or time-period mismatch: claim says {unit}; evidence says {', '.join(sorted(evidence_units))}.")
                    contradiction = True

    claim_dates, evidence_dates = _dates(claim), _dates(ev)
    if claim_dates and evidence_dates and claim_dates.isdisjoint(evidence_dates):
        findings.append("Date mismatch: the specific date in the claim differs from the reference.")
        contradiction = True

    if _has_negation(claim) != _has_negation(ev) or _lexical_polarity_conflict(claim, ev):
        findings.append("Negation differs between claim and relevant evidence.")
        contradiction = True

    for a, b in (("before", "after"), ("after", "before")):
        if re.search(rf"\b{a}\b", cl) and re.search(rf"\b{b}\b", ev):
            findings.append(f"Timing direction mismatch: claim says '{a}' while evidence says '{b}'.")
            contradiction = True

    reference_points = {"purchase", "delivery", "shipment", "ships", "enrollment", "approval", "notice", "arrival", "application"}
    claim_points = set(_words(cl)) & reference_points
    evidence_points = set(_words(ev)) & reference_points
    if claim_points and evidence_points and claim_points.isdisjoint(evidence_points) and re.search(r"\b(before|after|within|from)\b", cl) and re.search(r"\b(before|after|within|from)\b", ev):
        findings.append("Date reference mismatch: claim and evidence measure the period from different events.")
        contradiction = True

    if ("must" in cl or "required" in cl or "mandatory" in cl) and re.search(r"\b(may|optional|can)\b", ev):
        findings.append("Requirement strength mismatch: claim makes an optional policy mandatory.")
        contradiction = True
    if re.search(r"\b(may|optional|can)\b", cl) and re.search(r"\b(must|required|mandatory)\b", ev):
        findings.append("Requirement strength mismatch: evidence makes this mandatory, while claim describes it as optional.")
        contradiction = True

    ev_words, cl_words = set(_words(ev)), set(_words(cl))
    if (ev_words & UNIVERSALS) and not (cl_words & UNIVERSALS):
        # Narrow reference scope is not itself a contradiction; retain as a caution.
        findings.append("Evidence contains broad scope language; verify the exact eligible population.")
    if (cl_words & UNIVERSALS) and not (ev_words & UNIVERSALS):
        findings.append("Unsupported scope expansion: claim says all/every/always, but evidence is narrower or silent.")

    condition_phrases = re.findall(r"\b(?:if|unless|only|provided|except|when|eligible|before|after|who)\b[^.;,]*", ev)
    condition_concepts: set[str] = set()
    for phrase in condition_phrases:
        condition_concepts |= _concepts(phrase)
    condition_concepts -= {"if", "unless", "only", "provided", "except", "when", "eligible", "who"}
    if condition_concepts and not condition_concepts <= _concepts(claim):
        findings.append("Claim omits a condition or exception stated in the evidence.")
        missing_condition = True

    unsupported_promises = {"free", "full", "guaranteed", "automatic", "immediately", "unconditional"}
    extra_promises = (cl_words & unsupported_promises) - ev_words
    if extra_promises:
        findings.append("Unsupported assumption or added promise: " + ", ".join(sorted(extra_promises)) + ".")

    return findings, contradiction, missing_condition or period_underspecified


def extract_claims(answer: str) -> list[str]:
    """Split clear multi-clause answers while preserving claim wording.

    This deliberately avoids aggressive general-purpose parsing. It handles
    sentence and semicolon boundaries and common coordinated clauses beginning
    with an explicit subject or a recognizable policy action.
    """
    claims: list[str] = []
    for sentence in _sentences(answer):
        for part in re.split(r"\s*;\s*|,\s+but\s+|\s+but\s+|,\s+and\s+(?=(?:the|this|these|they|it|customers|members|users|residents|refunds|credits)\b)", sentence, flags=re.I):
            part = part.strip(" ,")
            if not part:
                continue
            and_match = re.search(r"\s+and\s+(?=(?:must|may|can|will|should|receive|retain|include|cover|provide|allow|require|offer|refund|reimburse|are|is)\b)", part, re.I)
            if and_match:
                left, right = part[:and_match.start()].strip(), part[and_match.end():].strip()
                modal = re.search(r"\b(must|may|can|will|should)\b", left, re.I)
                if modal and right:
                    prefix = left[:modal.end()]
                    claims.extend([left, f"{prefix} {right}"])
                    continue
            claims.append(part)
    return claims


def verify(reference: str, answer: str) -> list[ClaimResult]:
    """Verify claims with retrieved evidence, explicit rules, and optional NLI."""
    passages = _sentences(reference)
    results: list[ClaimResult] = []
    for claim in extract_claims(answer):
        ranked = _rank_evidence(claim, passages)
        evidence = [text for _, text in ranked]
        findings, rule_contradiction, missing_condition = _rule_findings(claim, evidence[:1])
        nli = predict_nli(" ".join(evidence[:2]), claim) if evidence else None
        coverage = ranked[0][0] if ranked else 0.0
        claim_words = set(_words(claim))
        assumption = any(word in claim_words for word in {"free", "full", "guaranteed", "automatically", "unconditional", "all", "every", "always"})
        ungrounded_assumption = assumption and (not any(f.startswith("Unsupported assumption") for f in findings) or any(f.startswith("Unsupported scope expansion") for f in findings)) and evidence

        if ungrounded_assumption:
            verdict = Verdict.UNSUPPORTED_ASSUMPTION
            explanation = "The claim adds a broad promise, scope, or entitlement that the retrieved evidence does not establish."
        elif not evidence or coverage < 0.25:
            verdict = Verdict.NOT_ENOUGH_EVIDENCE
            explanation = "No sufficiently relevant passage was retrieved; the claim cannot be verified from this reference."
        elif rule_contradiction:
            verdict = Verdict.CONTRADICTED
            explanation = "A deterministic consistency check found a factual mismatch in the retrieved evidence."
        elif nli and nli.get("label") == "CONTRADICTION" and nli.get("score", 0) >= 0.8:
            verdict = Verdict.CONTRADICTED
            explanation = "The local NLI model predicts contradiction with the retrieved evidence; review the passage and prediction."
        elif missing_condition:
            verdict = Verdict.PARTIALLY_SUPPORTED
            explanation = "The evidence is relevant, but the claim leaves out a condition or exception that limits it."
        elif nli and nli.get("label") == "ENTAILMENT" and nli.get("score", 0) >= 0.8 and coverage >= 0.35:
            verdict = Verdict.SUPPORTED
            explanation = "The local NLI model predicts entailment and no deterministic contradiction was found. NLI is fallible; check the evidence below."
        elif nli and nli.get("label") == "NEUTRAL":
            verdict = Verdict.PARTIALLY_SUPPORTED if coverage >= 0.45 else Verdict.NOT_ENOUGH_EVIDENCE
            explanation = "The NLI model does not find clear entailment; lexical overlap alone is not enough to call this supported."
        elif coverage >= 0.78 and not any(f.startswith("Unsupported scope expansion") or f.startswith("Unsupported assumption") for f in findings):
            verdict = Verdict.SUPPORTED
            explanation = "Key claim concepts and constraints are represented in the retrieved policy evidence, with no mismatch detected by the available rules."
        elif coverage >= 0.35:
            verdict = Verdict.PARTIALLY_SUPPORTED
            explanation = "The evidence supports part of the claim, but does not establish every detail."
        else:
            verdict = Verdict.NOT_ENOUGH_EVIDENCE
            explanation = "The retrieved evidence is too weak to verify this claim; matching words do not establish support."

        if not findings:
            findings = ["No configured rule detected a number, timing, polarity, scope, or condition mismatch."]
        results.append(ClaimResult(claim, verdict, evidence, nli, findings, explanation))
    return results


def summarize(results: list[ClaimResult]) -> dict[str, int]:
    counts = {verdict.value: 0 for verdict in Verdict}
    for result in results:
        counts[result.verdict.value] += 1
    counts["total"] = len(results)
    return counts
