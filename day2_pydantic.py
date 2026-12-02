from pydantic import BaseModel, Field, ValidationError


class Finding(BaseModel):

    category: str
    severity: str

    risk_score: float = Field(
        ge=0,
        le=10
    )


try:
    finding = Finding(
        category="Missing Security Header",
        severity="low",
        risk_score=3.5
    )

    print(finding.model_dump_json(indent=4))

except ValidationError as error:
    print(error)