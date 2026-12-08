
import argparse
import json

from collections import Counter

from app.config import (
    BASE_DIR,
    EVIDENCE_DIR
)

from app.models import (
    Finding,
    ScanRun,
    VerificationMode,
    VerdictStatus,
    utc_now
)

from app.state import ScanState

from app.database import (
    initialize_database,
    save_scan_run,
    save_finding,
    update_scan_status
)

from llm.config import get_llm_config

from llm.factory import create_llm_client

from agents.hybrid_validation_agent import (
    hybrid_validation_agent
)


FIXTURE_DIR = (

    BASE_DIR

    / "experiments"

    / "day6_fixtures"

)


def load_json(filename):

    return json.loads(

        (FIXTURE_DIR / filename).read_text(
            encoding="utf-8"
        )

    )


def execute_mode(
    mode,
    raw_findings,
    context,
    client,
    config
):

    run = ScanRun(

        target=context["target"],

        mode=mode,

        status="running"

    )

    save_scan_run(run)

    state = ScanState(run=run)

    state.target_profile = {

        "dataset_type": "synthetic",

        "llm_provider": config.provider

    }

    for raw in raw_findings:

        finding = Finding.model_validate({

            **raw,

            "run_id": run.run_id,

            "source_tools": ["day7_fixture"]

        })

        save_finding(finding)

        state.findings.append(finding)

    state = hybrid_validation_agent(

        state,

        context,

        client,

        config

    )

    if state.errors:

        state.run.status = "failed"

    else:

        state.run.status = "completed"

    state.run.completed_at = utc_now()

    update_scan_status(

        run.run_id,

        state.run.status,

        state.run.completed_at

    )

    counts = Counter(

        verdict.status.value

        for verdict in state.verdicts

    )

    sources = Counter(

        verdict.decision_source.value

        for verdict in state.verdicts

    )

    summary = {

        "run_id": run.run_id,

        "mode": mode.value,

        "provider": config.provider,

        "total_findings": len(state.findings),

        "confirmed": counts["confirmed"],

        "unconfirmed": counts["unconfirmed"],

        "likely": counts["likely"],

        "rule_decisions": sources["rule"],

        "llm_reviews": state.llm_calls,

        "input_tokens": state.input_tokens,

        "output_tokens": state.output_tokens,

        "estimated_cost": state.estimated_cost,

        "status": state.run.status,

        "errors": state.errors

    }

    run_directory = (

        EVIDENCE_DIR / run.run_id

    )

    run_directory.mkdir(

        parents=True,

        exist_ok=True

    )

    (run_directory / "state.json").write_text(

        state.model_dump_json(indent=4),

        encoding="utf-8"

    )

    (run_directory / "mode_summary.json").write_text(

        json.dumps(summary, indent=4),

        encoding="utf-8"

    )

    return summary


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(

        "--mode",

        choices=["M0", "M1", "M2", "M3", "all"],

        default="all"

    )

    args = parser.parse_args()

    print("=" * 60)
    print("        CYBERVISION - VERSION 0.7")
    print("          RULES BEFORE REASONING")
    print("=" * 60)

    initialize_database()

    config = get_llm_config()

    client = create_llm_client(config)

    print("\nLLM Provider:", config.provider)

    raw_findings = load_json("findings.json")

    context = load_json(
        "verification_context.json"
    )

    modes = (

        list(VerificationMode)

        if args.mode == "all"

        else [VerificationMode(args.mode)]

    )

    results = []

    for mode in modes:

        print(
            f"\nRunning verification mode: "
            f"{mode.value}"
        )

        summary = execute_mode(

            mode,

            raw_findings,

            context,

            client,

            config

        )

        results.append(summary)

        print(
            "Status:",
            summary["status"]
        )

        print(
            "LLM review attempts:",
            summary["llm_reviews"]
        )

    print("\nMODE COMPARISON")

    print("-" * 85)

    print(

        f"{'Mode':<8}"

        f"{'Total':<8}"

        f"{'Conf.':<8}"

        f"{'Unconf.':<10}"

        f"{'Likely':<9}"

        f"{'LLM':<8}"

        f"{'Cost ($)':<14}"

        f"{'Status'}"

    )

    for result in results:

        print(

            f"{result['mode']:<8}"

            f"{result['total_findings']:<8}"

            f"{result['confirmed']:<8}"

            f"{result['unconfirmed']:<10}"

            f"{result['likely']:<9}"

            f"{result['llm_reviews']:<8}"

            f"{result['estimated_cost']:<14.6f}"

            f"{result['status']}"

        )

    comparison_file = (

        EVIDENCE_DIR

        / "day7_mode_comparison.json"

    )

    comparison_file.write_text(

        json.dumps(results, indent=4),

        encoding="utf-8"

    )

    print(
        "\nComparison saved:",
        comparison_file
    )


if __name__ == "__main__":

    main()
