import json
import argparse
from app.models import (
    ScanRun,
    VerificationMode,
    utc_now
)

from app.state import ScanState
from app.database import (
    initialize_database,
    save_scan_run,
    update_scan_status
)

from utils.scope import get_lab_target
from agents.recon_agent import recon_agent

def main():
    parser = argparse.ArgumentParser(
        description="CyberVision Day 3"
    )

    parser.add_argument(
        "--lab",
        choices=["juice_shop", "dvwa"],
        default="juice_shop"
    )

    args = parser.parse_args()
    target = get_lab_target(args.lab)
    print("=" * 55)
    print("       CYBERVISION - VERSION 0.3")
    print("          RECONNAISSANCE AGENT")
    print("=" * 55)
    initialize_database()

    run = ScanRun(
        target=target,
        mode=VerificationMode.HYBRID,
        status="running"
    )

    save_scan_run(run)
    state = ScanState(run=run)
    state = recon_agent(state)

    if state.errors:
        print("\nReconnaissance failed.")
        for error in state.errors:
            print(error)

        update_scan_status(
            run.run_id,
            "failed",
            utc_now()
        )
        return

    profile = state.target_profile
    print("\nTARGET PROFILE")
    print("-" * 55)
    print("URL:", profile["url"])
    print("Page Title:", profile["page_title"])
    print("HTTP Status:", profile["status_code"])
    print(
        "Response Time:",
        profile["response_time_ms"],
        "ms"
    )

    print(
        "Response Size:",
        profile["response_size"],
        "bytes"
    )

    print("Forms:", profile["form_count"])
    print("Links:", profile["link_count"])
    print("Scripts:", profile["script_count"])
    print("\nTECHNOLOGY INDICATORS")
    print("-" * 55)

    if not profile["technologies"]:
        print("No reliable indicators collected.")

    for technology in profile["technologies"]:
        print(
            technology["name"],
            "-",
            technology["source"]
        )

    print("\nSECURITY HEADER OBSERVATIONS")
    print("-" * 55)

    for name, observation in (
        profile["security_headers"].items()
    ):
        status = (
            "PRESENT"
            if observation["present"]
            else "ABSENT"
        )

        print(f"[{status}] {name}")

    print("\nREVIEW PLAN")
    print("-" * 55)

    for number, item in enumerate(
        state.scan_plan,
        start=1
    ):

        print(f"{number}. {item}")

    state.run.status = "completed"
    state.run.completed_at = utc_now()

    update_scan_status(
        run.run_id,
        "completed",
        state.run.completed_at
    )

    print("\nRUN SUMMARY")
    print(
        json.dumps(
            state.summary(),
            indent=4
        )
    )
    print("\nReconnaissance stage completed.")

if __name__ == "__main__":
    main()