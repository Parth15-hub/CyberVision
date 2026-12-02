import json
from datetime import datetime, timezone

import requests
from app.config import EVIDENCE_DIR
from app.state import ScanState
from utils.http_client import inspect_http
from utils.html_parser import parse_html
from utils.technology import identify_technologies

SECURITY_HEADERS = [
    "Content-Security-Policy",
    "X-Frame-Options",
    "X-Content-Type-Options",
    "Referrer-Policy",
    "Permissions-Policy"
]

def inspect_security_headers(
    headers: dict
) -> dict:
    observations = {}
    for name in SECURITY_HEADERS:

        observations[name] = {
            "present": name in headers,
            "value": headers.get(name)
        }

    return observations

def create_scan_plan(
    profile: dict
) -> list[str]:
    plan = [
        "security_header_review",
        "scanner_report_import",
        "exposed_resource_evidence_review"
    ]

    if profile.get("technologies"):
        plan.append(
            "component_version_evidence_review"
        )

    if profile.get("form_count", 0) > 0:
        plan.append(
            "form_related_finding_review"
        )

    if profile.get("javascript_present"):
        plan.append(
            "javascript_rendering_limitation_review"
        )
    return plan

def save_recon_evidence(
    run_id: str,
    profile: dict,
    scan_plan: list[str]
):

    run_folder = EVIDENCE_DIR / run_id
    run_folder.mkdir(
        parents=True,
        exist_ok=True
    )

    output_file = run_folder / "recon.json"
    result = {
        "run_id": run_id,
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "target_profile": profile,
        "scan_plan": scan_plan
    }

    output_file.write_text(
        json.dumps(result, indent=4),
        encoding="utf-8"
    )
    return output_file


def recon_agent(state: ScanState) -> ScanState:
    state.current_agent = "recon"
    state.add_log(
        "recon",
        "Reconnaissance started."
    )

    try:
        http_result = inspect_http(
            state.run.target
        )
        content_type = http_result["content_type"]

        if "html" in content_type.lower():
            html_profile = parse_html(
                http_result["html"]
            )
        else:
            html_profile = parse_html("")

        technologies = identify_technologies(
            http_result["headers"],
            html_profile
        )

        profile = {
            "url": http_result["url"],
            "status_code": http_result[
                "status_code"
            ],

            "response_time_ms": http_result[
                "response_time_ms"
            ],

            "response_size": http_result[
                "response_size"
            ],

            "content_type": content_type,
            "redirect_detected": http_result[
                "redirect_detected"
            ],
            **html_profile,
            "technologies": technologies,
            "security_headers":
                inspect_security_headers(
                    http_result["headers"]
                )
        }

        if http_result["redirect_detected"]:
            profile["limitations"] = [
                "Redirect response observed. "
                "Final page was not requested."
            ]

            scan_plan = [
                "manual_lab_availability_review"
            ]

        elif not 200 <= profile["status_code"] < 300:
            profile["limitations"] = [
                "Application did not return "
                "a successful HTTP response."
            ]

            scan_plan = [
                "manual_lab_availability_review"
            ]

        else:
            profile["limitations"] = [
                "JavaScript is not executed.",
                "Technology hints are not definitive."
            ]

            scan_plan = create_scan_plan(
                profile
            )

        state.target_profile = profile
        state.scan_plan = scan_plan

        evidence_file = save_recon_evidence(
            state.run.run_id,
            profile,
            scan_plan
        )

        state.add_log(
            "recon",
            f"Evidence saved: {evidence_file.name}"
        )

        state.add_log(
            "recon",
            "Reconnaissance completed."
        )

    except (
        requests.RequestException,
        ValueError,
        OSError
    ) as error:
        state.errors.append(str(error))
        state.run.status = "failed"
        state.add_log(
            "recon",
            str(error),
            level="ERROR"
        )
        
    return state