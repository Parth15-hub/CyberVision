from collections import Counter
from app.models import RiskAssessment

def prioritize_findings(
    assessments: list[RiskAssessment]
) -> list[RiskAssessment]:
    return sorted(
        assessments,
        key=lambda item: (
            -item.final_score,
            -item.base_score,
            item.finding_id
        )
    )

def summarize_risks(
    assessments: list[RiskAssessment]
) -> dict:
    counts = Counter(
        assessment.severity.value
        for assessment in assessments
    )

    highest_score = max(
        (
            item.final_score
            for item in assessments
        ),
        default=0.0
    )

    average_score = (
        sum(
            item.final_score
            for item in assessments
        ) / len(assessments)
        if assessments
        else 0.0
    )

    return {
        "total_assessments": len(assessments),
        "critical": counts["critical"],
        "high": counts["high"],
        "medium": counts["medium"],
        "low": counts["low"],
        "info": counts["info"],
        "highest_score": highest_score,
        "average_score": round(
            average_score,
            2
        )
    }