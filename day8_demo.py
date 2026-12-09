
import argparse
import json

from app.config import (
    BASE_DIR,
    EVIDENCE_DIR
)

from app.models import (
    ScanRun,
    VerificationMode
)

from app.state import ScanState

from app.database import (
    initialize_database,
    save_scan_run
)

from llm.config import get_llm_config

from llm.factory import create_llm_client

from workflow.graph import build_workflow

from risk.prioritization import summarize_risks


def load_context(
    offline: bool
) -> dict:

    if offline:

        path = (
            BASE_DIR
            / "experiments"
            / "day6_fixtures"
            / "verification_context.json"
        )

        return json.loads(
            path.read_text(
                encoding="utf-8"
            )
        )

    # Do not use synthetic observations
    # as evidence for a live target.

    return {
        "dataset_type":
            "local_recon_with_saved_reports",

        "target":
            "http://127.0.0.1:3000",

        "responses": {}
    }


def print_risk_results(
    scan: ScanState
):

    findings_by_id = {
        finding.finding_id: finding
        for finding in scan.findings
    }

    verdicts_by_id = {
        verdict.finding_id: verdict
        for verdict in scan.verdicts
    }

    print("\nPRIORITIZED RISK RESULTS")

    print("-" * 95)

    print(
        f"{'Finding':<44}"
        f"{'Verdict':<15}"
        f"{'Score':<10}"
        f"{'Priority'}"
    )

    for assessment in scan.risk_scores:

        finding = findings_by_id[
            assessment.finding_id
        ]

        verdict = verdicts_by_id[
            assessment.finding_id
        ]

        print(
            f"{finding.title[:42]:<44}"
            f"{verdict.status.value:<15}"
            f"{assessment.final_score:<10.2f}"
            f"{assessment.severity.value}"
        )


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--mode",
        choices=["M0", "M1", "M2", "M3"],
        default="M3"
    )

    parser.add_argument(
        "--live",
        action="store_true",
        help=(
            "Use authorized local Juice Shop recon "
            "and saved scanner reports."
        )
    )

    parser.add_argument(
        "--show-graph",
        action="store_true"
    )

    args = parser.parse_args()

    offline = not args.live

    print("=" * 65)

    print("          CYBERVISION - VERSION 0.8")

    print("      LANGGRAPH MULTI-AGENT WORKFLOW")

    print("=" * 65)

    initialize_database()

    config = get_llm_config()

    # Today's integrated demo uses mock reviews.
    config = config.model_copy(
        update={"provider": "mock"}
    )

    client = create_llm_client(config)

    context = load_context(offline)

    run = ScanRun(
        target=context["target"],
        mode=VerificationMode(args.mode),
        status="running"
    )

    save_scan_run(run)

    scan = ScanState(
        run=run
    )

    print(
        "\nVerification mode:",
        run.mode.value
    )

    print(
        "Execution:",
        "Offline" if offline else "Local laboratory"
    )

    print(
        "LLM provider:",
        config.provider
    )

    graph = build_workflow(
        client,
        config
    )

    if args.show_graph:

        mermaid = graph.get_graph().draw_mermaid()

        print("\nGRAPH DEFINITION")
        print(mermaid)

        graph_path = (
            EVIDENCE_DIR
            / "cybervision_workflow.mmd"
        )

        graph_path.write_text(
            mermaid,
            encoding="utf-8"
        )

    result = graph.invoke({
        "scan": scan,
        "context": context,
        "offline": offline,
        "visited_nodes": []
    })

    final_scan = result["scan"]

    print("\nEXECUTION PATH")

    print(
        "START -> "
        + " -> ".join(result["visited_nodes"])
        + " -> END"
    )

    if final_scan.risk_scores:

        print_risk_results(
            final_scan
        )

    print("\nRISK SUMMARY")

    print(
        json.dumps(
            summarize_risks(
                final_scan.risk_scores
            ),
            indent=4
        )
    )

    print("\nRUN SUMMARY")

    print(
        json.dumps(
            final_scan.summary(),
            indent=4
        )
    )

    if final_scan.errors:

        print("\nERRORS")

        for error in final_scan.errors:

            print("-", error)

    print(
        "\nFinal status:",
        final_scan.run.status
    )


if __name__ == "__main__":

    main()
