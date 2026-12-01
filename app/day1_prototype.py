
import json
from pathlib import Path
from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup


TARGET = "http://127.0.0.1:3000/"

SECURITY_HEADERS = [
    "Content-Security-Policy",
    "X-Frame-Options",
    "X-Content-Type-Options",
    "Referrer-Policy",
    "Permissions-Policy"
]


def inspect_application():
    """Inspect the fixed local training application."""

    with requests.Session() as session:
        session.trust_env = False

        response = session.get(
            TARGET,
            timeout=10,
            allow_redirects=False
        )

    soup = BeautifulSoup(
        response.text,
        "html.parser"
    )

    page_title = (
        soup.title.get_text(strip=True)
        if soup.title
        else "Unknown"
    )

    header_results = []

    for header in SECURITY_HEADERS:
        header_results.append({
            "header": header,
            "present": header in response.headers,
            "value": response.headers.get(header)
        })

    result = {
        "project": "CyberVision",
        "module": "Day 1 HTTP Inspector",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "target": TARGET,
        "page_title": page_title,
        "status_code": response.status_code,
        "content_type": response.headers.get(
            "Content-Type"
        ),
        "response_size": len(response.content),
        "header_observations": header_results
    }

    return result


def save_evidence(result):
    """Store the application observations."""

    project_root = Path(__file__).resolve().parent.parent
    evidence_folder = project_root / "evidence"
    evidence_folder.mkdir(exist_ok=True)

    output_file = evidence_folder / "day1_result.json"

    with output_file.open("w", encoding="utf-8") as file:
        json.dump(result, file, indent=4)

    return output_file


def main():
    print("=" * 50)
    print("          CYBERVISION - VERSION 0.1")
    print("=" * 50)

    try:
        result = inspect_application()

        print("\nTarget:", result["target"])
        print("Page Title:", result["page_title"])
        print("HTTP Status:", result["status_code"])
        print("Response Size:", result["response_size"])

        print("\nSecurity Header Observations")
        print("-" * 50)

        for item in result["header_observations"]:
            status = (
                "PRESENT"
                if item["present"]
                else "ABSENT"
            )

            print(f"[{status}] {item['header']}")

        output_file = save_evidence(result)

        print("\nEvidence saved:", output_file)
        print("Inspection completed successfully.")

    except requests.RequestException as error:
        print("Connection failed:", error)
        print("Ensure the local Juice Shop is running.")


if __name__ == "__main__":
    main()
