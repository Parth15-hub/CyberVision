from app.models import Finding
from llm.base_client import BaseLLMClient
from llm.schemas import (
    LLMDecision,
    LLMResult
)

class MockLLMClient(BaseLLMClient):
    def review(
        self,
        finding: Finding,
        rule_explanation: str = ""
    ) -> LLMResult:

        decision = LLMDecision(
            status="likely",
            confidence=0.4,
            explanation=(
                "Simulated advisory assessment. "
                "Additional independently verified "
                "evidence is required."
            )
        )

        return LLMResult(
            decision=decision,
            provider="mock",
            model="mock-reviewer-v1",
            input_tokens=0,
            output_tokens=0,
            simulated=True
        )