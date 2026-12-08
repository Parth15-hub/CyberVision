from app.state import ScanState
from llm.config import LLMConfig
from llm.schemas import LLMResult

def calculate_cost(
    input_tokens: int,
    output_tokens: int,
    input_price_per_million: float,
    output_price_per_million: float
) -> float:
    input_cost = (
        input_tokens
        * input_price_per_million
        / 1_000_000
    )

    output_cost = (
        output_tokens
        * output_price_per_million
        / 1_000_000
    )
    return input_cost + output_cost

def can_call_llm(
    state: ScanState,
    config: LLMConfig
) -> bool:
    return state.llm_calls < config.max_calls


def record_llm_usage(
    state: ScanState,
    result: LLMResult,
    config: LLMConfig
):
    state.input_tokens += result.input_tokens
    state.output_tokens += result.output_tokens
    if result.simulated:
        return

    cost = calculate_cost(
        result.input_tokens,
        result.output_tokens,
        config.input_price_per_million,
        config.output_price_per_million
    )
    state.estimated_cost += cost