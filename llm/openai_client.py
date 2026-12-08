
from openai import OpenAI

from app.models import Finding

from llm.config import LLMConfig

from llm.base_client import BaseLLMClient

from llm.schemas import (
    LLMDecision,
    LLMResult
)

from llm.prompts import (
    SYSTEM_PROMPT,
    build_review_prompt
)


class OpenAILLMClient(BaseLLMClient):

    def __init__(
        self,
        config: LLMConfig
    ):

        if not config.api_key:

            raise ValueError(
                "OPENAI_API_KEY is not configured."
            )

        if not config.model:

            raise ValueError(
                "OPENAI_MODEL is not configured."
            )

        self.config = config

        self.client = OpenAI(

            api_key=config.api_key,

            timeout=30.0,

            max_retries=0

        )


    def review(
        self,
        finding: Finding,
        rule_explanation: str = ""
    ) -> LLMResult:

        prompt = build_review_prompt(
            finding,
            rule_explanation
        )

        response = self.client.responses.create(

            model=self.config.model,

            instructions=SYSTEM_PROMPT,

            input=prompt,

            max_output_tokens=(
                self.config.max_output_tokens
            ),

            store=False,

            text={

                "format": {

                    "type": "json_schema",

                    "name": "security_review",

                    "schema": (
                        LLMDecision.model_json_schema()
                    ),

                    "strict": True

                }

            }

        )

        if not response.output_text:

            raise ValueError(
                "No usable structured model output."
            )

        decision = (
            LLMDecision.model_validate_json(
                response.output_text
            )
        )

        usage = response.usage

        return LLMResult(

            decision=decision,

            provider="openai",

            model=response.model,

            input_tokens=(
                usage.input_tokens
                if usage else 0
            ),

            output_tokens=(
                usage.output_tokens
                if usage else 0
            ),

            simulated=False

        )
