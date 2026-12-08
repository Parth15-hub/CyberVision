from abc import ABC, abstractmethod
from app.models import Finding
from llm.schemas import LLMResult

class BaseLLMClient(ABC):
    @abstractmethod
    def review(
        self,
        finding: Finding,
        rule_explanation: str = ""
    ) -> LLMResult:
        raise NotImplementedError