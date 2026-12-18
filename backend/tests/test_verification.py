import pytest

from app.verification import Verdict, extract_claims, summarize, verify
from scenarios import EDGE_CASES, SCENARIOS


@pytest.mark.parametrize("case", SCENARIOS, ids=lambda case: case["name"])
def test_challenging_scenarios(case):
    actual = [result.verdict.value for result in verify(case["reference"], case["answer"])]
    assert actual == case["expected"]


@pytest.mark.parametrize("case", EDGE_CASES, ids=lambda case: case["name"])
def test_policy_edge_cases(case):
    actual = verify(case["reference"], case["answer"])
    assert [result.verdict.value for result in actual] == [case["expected"]]
    assert actual[0].evidence
    assert actual[0].rule_findings


def test_compound_claims_are_split_and_independently_checked():
    claims = extract_claims("Members may request a refund, and the credit is optional; all members qualify.")
    assert len(claims) == 3


def test_every_result_has_auditable_fields_and_summary():
    results = verify("Returns are accepted within 30 days.", "Returns are accepted within 60 days.")
    serialized = results[0].to_dict()
    assert serialized["verdict"] == Verdict.CONTRADICTED.value
    assert {"claim", "evidence", "nli_prediction", "rule_findings", "explanation"} <= serialized.keys()
    assert summarize(results)["total"] == 1


def test_no_evidence_does_not_become_supported_from_similarity_alone():
    result = verify("Cats may sleep on couches.", "Cats require federal pet tax.")[0]
    assert result.verdict == Verdict.NOT_ENOUGH_EVIDENCE


def test_nli_is_optional(monkeypatch):
    from app.nli import predict_nli

    monkeypatch.setenv("NLI_ENABLED", "false")
    assert predict_nli("Evidence", "Claim") is None
