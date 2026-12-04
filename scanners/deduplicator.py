from app.models import Finding, Severity

SEVERITY_RANK = {
    Severity.INFO: 0,
    Severity.LOW: 1,
    Severity.MEDIUM: 2,
    Severity.HIGH: 3,
    Severity.CRITICAL: 4
}

def finding_key(
    finding: Finding
) -> tuple:
    normalized_title = " ".join(
        finding.title.lower().split()
    )

    return (
        finding.run_id,
        finding.vulnerability_type.value,
        finding.url,
        finding.parameter or "",
        normalized_title
    )

def merge_duplicate_findings(
    findings: list[Finding]
) -> list[Finding]:
    unique = {}
    for original in findings:
        finding = original.model_copy(
            deep=True
        )

        key = finding_key(finding)
        if key not in unique:
            unique[key] = finding
            continue

        existing = unique[key]
        existing.source_tools = sorted(
            set(existing.source_tools)
            | set(finding.source_tools)
        )

        existing.evidence.extend(
            finding.evidence
        )

        if (
            SEVERITY_RANK[finding.severity]
            > SEVERITY_RANK[existing.severity]
        ):
            existing.severity = finding.severity

    return list(unique.values())