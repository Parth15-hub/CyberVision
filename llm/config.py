import os
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from typing import Literal
from app.config import BASE_DIR

load_dotenv(BASE_DIR / ".env")

class LLMConfig(BaseModel):
    provider: Literal["mock", "openai"] = "mock"
    api_key: str = Field(
        default="",
        repr=False
    )

    model: str = ""
    max_calls: int = Field(
        default=20,
        ge=0,
        le=100
    )

    max_output_tokens: int = Field(
        default=500,
        ge=100,
        le=2000
    )

    input_price_per_million: float = Field(
        default=0,
        ge=0
    )

    output_price_per_million: float = Field(
        default=0,
        ge=0
    )

def get_llm_config() -> LLMConfig:
    return LLMConfig(
        provider=os.getenv(
            "LLM_PROVIDER", "mock"
        ).lower(),

        api_key=os.getenv(
            "OPENAI_API_KEY", ""
        ),

        model=os.getenv(
            "OPENAI_MODEL", ""
        ),

        max_calls=int(
            os.getenv("LLM_MAX_CALLS", "20")
        ),

        max_output_tokens=int(
            os.getenv("LLM_MAX_OUTPUT_TOKENS", "500")
        ),

        input_price_per_million=float(
            os.getenv("LLM_INPUT_PRICE_PER_MILLION", "0")
        ),

        output_price_per_million=float(
            os.getenv("LLM_OUTPUT_PRICE_PER_MILLION", "0")
        )
    )