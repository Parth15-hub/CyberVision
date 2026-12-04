
from pathlib import Path
from collections import Counter

import pytest

from app.models import (
    Severity,
    VulnerabilityType,
    ScanRun,
    VerificationMode
)

from app.state import ScanState

from scanners.nuclei import NucleiScanner
from scanners.nikto import NiktoScanner

from scanners.normalizer import (
    identify_vulnerability_type,
    normalize_severity,
    normalize_finding
)

from scanners.deduplicator import (
    merge_duplicate_findings
)


REPORT_DIR = (

    Path(__file__).resolve().parent.parent

    / "experiments"

    / "scanner_reports"

)

TARGET = "http://127.0.0.1:3000"


def make_finding(

    title="Missing Content Security Policy",

    source="nuclei",

    severity="low"

):

    return normalize_finding(

        {

            "title": title,

            "url": TARGET + "/",

            "severity": severity,

            "source": source

        },

        "test-run",

        TARGET

    )


def test_nuclei_parser():

    findings = NucleiScanner().parse_report(

        REPORT_DIR
        / "nuclei_sample.jsonl"

    )

    assert len(findings) == 4

    assert findings[0]["source"] == "nuclei"


def test_nikto_parser():

    findings = NiktoScanner(
        TARGET
    ).parse_report(

        REPORT_DIR
        / "nikto_sample.json"

    )

    assert len(findings) == 3


def test_missing_report(tmp_path):

    with pytest.raises(FileNotFoundError):

        NucleiScanner().parse_report(

            tmp_path / "missing.jsonl"

        )


def test_vulnerability_classification():

    result = identify_vulnerability_type(

        "Missing Content Security Policy"

    )

    assert (

        result

        == VulnerabilityType.MISSING_HEADER

    )


def test_severity_normalization():

    assert (

        normalize_severity("HIGH")

        == Severity.HIGH

    )

    assert (

        normalize_severity("unknown")

        == Severity.INFO

    )


def test_finding_normalization():

    finding = make_finding()

    assert finding.run_id == "test-run"

    assert finding.source_tools == ["nuclei"]

    assert finding.severity == Severity.LOW


def test_external_finding_rejected():

    with pytest.raises(ValueError):

        normalize_finding(

            {

                "title": "Test finding",

                "url": "https://example.com/",

                "source": "sample"

            },

            "test-run",

            TARGET

        )


def test_duplicate_merging():

    first = make_finding(
        source="nuclei"
    )

    second = make_finding(
        source="nikto",
        severity="info"
    )

    unique = merge_duplicate_findings(

        [first, second]

    )

    assert len(unique) == 1

    assert set(

        unique[0].source_tools

    ) == {"nuclei", "nikto"}

    assert len(unique[0].evidence) == 2

    assert unique[0].severity == Severity.LOW

    assert first.source_tools == ["nuclei"]


def test_distinct_headers_not_merged():

    first = make_finding(

        title="Missing Content Security Policy"

    )

    second = make_finding(

        title="Missing Referrer Policy"

    )

    unique = merge_duplicate_findings(

        [first, second]

    )

    assert len(unique) == 2


def test_scanning_agent(

    monkeypatch,

    tmp_path

):

    from agents import scanning_agent as module

    saved_findings = []

    monkeypatch.setattr(

        module,

        "EVIDENCE_DIR",

        tmp_path

    )

    monkeypatch.setattr(

        module,

        "save_finding",

        lambda finding: saved_findings.append(
            finding
        )

    )

    run = ScanRun(

        target=TARGET,

        mode=VerificationMode.HYBRID

    )

    state = ScanState(run=run)

    result = module.scanning_agent(

        state,

        REPORT_DIR

    )

    assert not result.errors

    assert len(result.findings) == 5

    assert len(saved_findings) == 5

    assert (

        tmp_path

        / run.run_id

        / "scanning.json"

    ).exists()

    counts = Counter(

        finding.vulnerability_type.value

        for finding in result.findings

    )

    assert counts["missing_security_header"] == 3
