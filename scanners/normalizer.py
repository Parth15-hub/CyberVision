
from urllib.parse import urlsplit

from app.models import (
    Finding,
    Evidence,
    Severity,
    VulnerabilityType
)

from utils.scope import validate_target


def identify_vulnerability_type(
    title: str
) -> VulnerabilityType:

    text = title.lower()

    if (
        "security header" in text
        or "content security policy" in text
        or "referrer policy" in text
        or "x-content-type-options" in text
        or "x-frame-options" in text
    ):

        return VulnerabilityType.MISSING_HEADER

    if (
        "exposed" in text
        or "directory listing" in text
    ):

        return VulnerabilityType.EXPOSED_FILE

    if (
        "outdated" in text
        or "obsolete" in text
    ):

        return VulnerabilityType.OUTDATED_COMPONENT

    if (
        "cross-site scripting" in text
        or "reflected xss" in text
    ):

        return VulnerabilityType.XSS

    if "sql injection" in text:

        return VulnerabilityType.SQL_INJECTION

    return VulnerabilityType.OTHER


def normalize_severity(
    severity: str
) -> Severity:

    value = str(severity).strip().lower()

    try:

        return Severity(value)

    except ValueError:

        return Severity.INFO


def validate_finding_url(
    url: str,
    target: str
):

    approved = urlsplit(
        validate_target(target)
    )

    candidate = urlsplit(url)

    if (
        candidate.scheme != approved.scheme
        or candidate.netloc != approved.netloc
        or candidate.username is not None
        or candidate.password is not None
    ):

        raise ValueError(
            "Finding URL outside approved lab scope."
        )

    return candidate._replace(
        fragment=""
    ).geturl()


def normalize_finding(
    raw: dict,
    run_id: str,
    target: str
) -> Finding:

    title = str(
        raw.get("title", "Unknown finding")
    ).strip()

    source = str(
        raw.get("source", "unknown")
    )

    url = validate_finding_url(
        raw.get("url", ""),
        target
    )

    evidence = Evidence(

        description=(
            f"Imported report observation "
            f"from {source}. "
            f"External ID: "
            f"{raw.get('external_id', '')}"
        )

    )

    return Finding(

        run_id=run_id,

        vulnerability_type=(
            identify_vulnerability_type(title)
        ),

        title=title,

        url=url,

        severity=normalize_severity(
            raw.get("severity", "info")
        ),

        description=str(
            raw.get("description", "")
        ),

        parameter=raw.get("parameter"),

        source_tools=[source],

        evidence=[evidence]

    )
