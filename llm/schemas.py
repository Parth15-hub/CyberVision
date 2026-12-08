from typing import Literal
from pydantic import (
    BaseModel,
    Field,
    ConfigDict
)

class LLMDecision(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    status: Literal[
        "confirmed",
        "unconfirmed",
        "likely"
    ]

    confidence: float = Field(
        ge=0,
        le=1
    )

    explanation: str

class LLMResult(BaseModel):
    decision: LLMDecision
    provider: str
    model: str
    input_tokens: int = Field(
        default=0,
        ge=0
    )

    output_tokens: int = Field(
        default=0,
        ge=0
    )

    simulated: bool = False