from llm.config import LLMConfig
from llm.base_client import BaseLLMClient
from llm.mock_client import MockLLMClient

def create_llm_client(
    config: LLMConfig
) -> BaseLLMClient:
    if config.provider == "mock":
        return MockLLMClient()

    if config.provider == "openai":
        from llm.openai_client import (
            OpenAILLMClient
        )

        return OpenAILLMClient(config)

    raise ValueError(
        f"Unsupported provider: {config.provider}"
    )