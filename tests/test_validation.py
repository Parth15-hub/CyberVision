
import importlib

from app.models import (
    Finding,
    ScanRun,
    VerificationMode,
    VulnerabilityType,
    RuleOutcome,
    VerdictStatus,
    Severity
)

from app.state import ScanState

from rules.security_headers import (
    SecurityHeaderRule
)

from rules.exposed_file import (
    ExposedFileRule
)

from rules.soft404 import (
    content_fingerprint,
    compare_recorded_responses
)

from rules.registry import get_rule

from agents.validation_agent import (
    evaluate_finding
)


URL = "http://127.0.0.1:3000/"


# --------------------------------------------------
# Helper Functions
# --------------------------------------------------

def make_finding(
    title="Missing Content Security Policy",
    category=VulnerabilityType.MISSING_HEADER
):
    return Finding(
        run_id="test-run",
        vulnerability_type=category,
        title=title,
        url=URL,
        severity=Severity.LOW
    )


def make_response(
    headers=None,
    body="Example response",
    status=200,
    complete=True
):
    return {
        "status_code": status,
        "headers": headers or {},
        "body": body,
        "complete": complete
    }


def make_context(response):
    return {
        "responses": {
            URL: response
        }
    }


# --------------------------------------------------
# Test 1: Missing Header Confirmed
# --------------------------------------------------

def test_missing_header_confirmed():

    finding = make_finding()

    context = make_context(
        make_response()
    )

    result = SecurityHeaderRule().evaluate(
        finding,
        context
    )

    assert result.outcome == RuleOutcome.CONFIRMED


# --------------------------------------------------
# Test 2: Present Header Refuted
# --------------------------------------------------

def test_present_header_refuted():

    finding = make_finding()

    context = make_context(
        make_response(
            headers={
                "Content-Security-Policy":
                    "default-src 'self'"
            }
        )
    )

    result = SecurityHeaderRule().evaluate(
        finding,
        context
    )

    assert result.outcome == RuleOutcome.REFUTED


# --------------------------------------------------
# Test 3: Case-Insensitive Headers
# --------------------------------------------------

def test_case_insensitive_headers():

    context = make_context(
        make_response(
            headers={
                "content-security-policy":
                    "default-src 'self'"
            }
        )
    )

    result = SecurityHeaderRule().evaluate(
        make_finding(),
        context
    )

    assert result.outcome == RuleOutcome.REFUTED


# --------------------------------------------------
# Test 4: Missing Response
# --------------------------------------------------

def test_missing_response_undecided():

    result = SecurityHeaderRule().evaluate(
        make_finding(),
        {}
    )

    assert result.outcome == RuleOutcome.UNDECIDED


# --------------------------------------------------
# Test 5: Redirect Response
# --------------------------------------------------

def test_redirect_undecided():

    context = make_context(
        make_response(status=302)
    )

    result = SecurityHeaderRule().evaluate(
        make_finding(),
        context
    )

    assert result.outcome == RuleOutcome.UNDECIDED


# --------------------------------------------------
# Test 6: Identical SHA-256 Fingerprints
# --------------------------------------------------

def test_identical_fingerprints():

    assert (
        content_fingerprint("Example")
        == content_fingerprint("Example")
    )


# --------------------------------------------------
# Test 7: Different SHA-256 Fingerprints
# --------------------------------------------------

def test_different_fingerprints():

    assert (
        content_fingerprint("Example A")
        != content_fingerprint("Example B")
    )


# --------------------------------------------------
# Test 8: Incomplete Response Comparison
# --------------------------------------------------

def test_incomplete_response_comparison():

    result = compare_recorded_responses(
        make_response(complete=False),
        make_response()
    )

    assert result["comparable"] is False


# --------------------------------------------------
# Test 9: Soft-404 Refuted
# --------------------------------------------------

def test_soft404_refuted():

    finding = make_finding(
        title="Potential exposed resource",
        category=VulnerabilityType.EXPOSED_FILE
    )

    context = make_context(
        make_response(body="Generic page")
    )

    context["not_found_baseline"] = (
        make_response(body="Generic page")
    )

    result = ExposedFileRule().evaluate(
        finding,
        context
    )

    assert result.outcome == RuleOutcome.REFUTED


# --------------------------------------------------
# Test 10: Real HTTP 404 Refuted
# --------------------------------------------------

def test_real_404_refuted():

    finding = make_finding(
        title="Potential exposed resource",
        category=VulnerabilityType.EXPOSED_FILE
    )

    context = make_context(
        make_response(status=404)
    )

    result = ExposedFileRule().evaluate(
        finding,
        context
    )

    assert result.outcome == RuleOutcome.REFUTED


# --------------------------------------------------
# Test 11: Unsupported Vulnerability Category
# Updated for Day 6
# --------------------------------------------------

def test_unimplemented_rule():

    finding = make_finding(
        title="Unsupported finding category",
        category=VulnerabilityType.OTHER
    )

    assert get_rule(
        finding.vulnerability_type
    ) is None

    verdict = evaluate_finding(
        finding,
        {}
    )

    assert verdict.status == VerdictStatus.LIKELY

    assert (
        verdict.rule_outcome == RuleOutcome.UNDECIDED
    )


# --------------------------------------------------
# Test 12: Validation Agent Integration
# --------------------------------------------------

def test_validation_agent(
    monkeypatch,
    tmp_path
):

    module = importlib.import_module(
        "agents.validation_agent"
    )

    saved = []

    monkeypatch.setattr(
        module,
        "EVIDENCE_DIR",
        tmp_path
    )

    monkeypatch.setattr(
        module,
        "save_verdict",
        lambda verdict: saved.append(verdict)
    )

    run = ScanRun(
        target=URL,
        mode=VerificationMode.RULES_ONLY
    )

    state = ScanState(run=run)

    finding = make_finding()

    finding.run_id = run.run_id

    state.findings.append(finding)

    result = module.validation_agent(
        state,
        make_context(make_response())
    )

    assert not result.errors

    assert len(result.verdicts) == 1

    assert len(saved) == 1

    assert (
        result.verdicts[0].status
        == VerdictStatus.CONFIRMED
    )

    assert (
        tmp_path
        / run.run_id
        / "validation.json"
    ).exists()
