
import json

from copy import deepcopy
from pathlib import Path

import pytest

from app.models import (
    Finding,
    RuleOutcome,
    VulnerabilityType
)

from rules.registry import (
    get_rule,
    available_rules
)

from agents.validation_agent import (
    evaluate_finding
)


FIXTURE_DIR = (
    Path(__file__).resolve().parent.parent
    / "experiments"
    / "day6_fixtures"
)


def load_context():

    return json.loads(
        (
            FIXTURE_DIR
            / "verification_context.json"
        ).read_text(encoding="utf-8")
    )


def load_findings():

    raw = json.loads(
        (
            FIXTURE_DIR / "findings.json"
        ).read_text(encoding="utf-8")
    )

    return {
        item["title"]: Finding.model_validate({
            **item,
            "run_id": "day6-test"
        })
        for item in raw
    }


def test_all_five_rules_registered():

    assert len(available_rules()) == 5

    for category in [
        VulnerabilityType.MISSING_HEADER,
        VulnerabilityType.EXPOSED_FILE,
        VulnerabilityType.OUTDATED_COMPONENT,
        VulnerabilityType.XSS,
        VulnerabilityType.SQL_INJECTION
    ]:

        assert get_rule(category) is not None


@pytest.mark.parametrize(
    "title, expected",
    [
        (
            "Affected training component",
            RuleOutcome.CONFIRMED
        ),
        (
            "Unaffected training component",
            RuleOutcome.REFUTED
        ),
        (
            "Unknown training component version",
            RuleOutcome.UNDECIDED
        ),
        (
            "Reviewed XSS positive case",
            RuleOutcome.CONFIRMED
        ),
        (
            "Reviewed XSS negative case",
            RuleOutcome.REFUTED
        ),
        (
            "Incomplete XSS evidence",
            RuleOutcome.UNDECIDED
        ),
        (
            "Reviewed SQL injection positive case",
            RuleOutcome.CONFIRMED
        ),
        (
            "Reviewed SQL injection negative case",
            RuleOutcome.REFUTED
        ),
        (
            "Incomplete SQL injection evidence",
            RuleOutcome.UNDECIDED
        )
    ]
)
def test_fixture_decisions(title, expected):

    finding = load_findings()[title]

    context = load_context()

    verdict = evaluate_finding(
        finding,
        context
    )

    assert verdict.rule_outcome == expected


def test_missing_context():

    finding = load_findings()[
        "Reviewed XSS positive case"
    ]

    verdict = evaluate_finding(
        finding,
        {}
    )

    assert (
        verdict.rule_outcome
        == RuleOutcome.UNDECIDED
    )


def test_contradictory_evidence():

    title = "Reviewed XSS positive case"

    finding = load_findings()[title]

    context = deepcopy(load_context())

    context["xss_evidence"][title][
        "contradicts_claim"
    ] = True

    verdict = evaluate_finding(
        finding,
        context
    )

    assert (
        verdict.rule_outcome
        == RuleOutcome.UNDECIDED
    )


def test_evidence_parameter_mismatch():

    title = "Reviewed SQL injection positive case"

    finding = load_findings()[title]

    context = load_context()

    context["sqli_evidence"][title][
        "parameter"
    ] = "different_parameter"

    verdict = evaluate_finding(
        finding,
        context
    )

    assert (
        verdict.rule_outcome
        == RuleOutcome.UNDECIDED
    )


def test_deterministic_consistency():

    finding = load_findings()[
        "Affected training component"
    ]

    context = load_context()

    results = [
        evaluate_finding(finding, context)
        for _ in range(10)
    ]

    outcomes = {
        result.rule_outcome
        for result in results
    }

    explanations = {
        result.explanation
        for result in results
    }

    assert outcomes == {
        RuleOutcome.CONFIRMED
    }

    assert len(explanations) == 1
