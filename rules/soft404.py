import hashlib

def content_fingerprint(
    content: str
) -> str:
    
    return hashlib.sha256(
        content.encode("utf-8")
    ).hexdigest()


def compare_recorded_responses(
    candidate: dict,
    baseline: dict
) -> dict:

    if not candidate or not baseline:
        return {
            "comparable": False,
            "identical": None,
            "reason": "Missing evidence."
        }
    if (
        not candidate.get("complete")
        or not baseline.get("complete")
    ):
        return {
            "comparable": False,
            "identical": None,
            "reason": "Incomplete responses."
        }
    
    candidate_body = candidate.get("body")
    baseline_body = baseline.get("body")

    if (
        not isinstance(candidate_body, str)
        or not isinstance(baseline_body, str)
        or not candidate_body
        or not baseline_body
    ):

        return {
            "comparable": False,
            "identical": None,
            "reason": "Response content unavailable."
        }

    candidate_hash = content_fingerprint(
        candidate_body
    )

    baseline_hash = content_fingerprint(
        baseline_body
    )

    return {
        "comparable": True,
        "identical": (
            candidate_hash == baseline_hash
        ),
        "candidate_hash": candidate_hash,
        "baseline_hash": baseline_hash,
        "reason": "Exact content comparison."
    }