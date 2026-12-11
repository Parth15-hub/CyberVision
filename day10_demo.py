
import json

import httpx

BASE_URL = "http://127.0.0.1:8000"

def main():

    print("=" * 65)
    print("        CYBERVISION - VERSION 1.0")
    print("        DASHBOARD AND REPORTING")
    print("=" * 65)

    try:

        with httpx.Client(

            base_url=BASE_URL,

            timeout=60.0,

            trust_env=False

        ) as client:

            print("\n[1/5] Checking backend...")

            response = client.get(
                "/api/health"
            )

            response.raise_for_status()

            print(response.json())

            print("\n[2/5] Checking dashboard...")

            response = client.get(
                "/dashboard"
            )

            response.raise_for_status()

            print("Dashboard available.")

            print("\n[3/5] Executing M3 workflow...")

            response = client.post(

                "/api/scans",

                json={
                    "lab": "juice_shop",
                    "mode": "M3",
                    "offline": True
                }

            )

            response.raise_for_status()

            result = response.json()

            print(
                json.dumps(result, indent=4)
            )

            if result["status"] != "completed":

                raise RuntimeError(
                    "Assessment did not complete."
                )

            run_id = result["run_id"]

            if "reporting" not in result["visited_nodes"]:

                raise RuntimeError(
                    "Reporting node was not executed."
                )

            print("\n[4/5] Checking HTML report...")

            response = client.get(
                f"/api/scans/{run_id}/reports/html"
            )

            response.raise_for_status()

            assert "CyberVision" in response.text

            print(
                "HTML report available:",
                len(response.content),
                "bytes"
            )

            print("\n[5/5] Checking PDF report...")

            response = client.get(
                f"/api/scans/{run_id}/reports/pdf"
            )

            response.raise_for_status()

            if not response.content.startswith(
                b"%PDF"
            ):

                raise RuntimeError(
                    "Invalid PDF response."
                )

            print(
                "PDF report available:",
                len(response.content),
                "bytes"
            )

            print("\n" + "=" * 65)

            print(
                "DAY 10 DEMONSTRATION COMPLETED"
            )

            print("=" * 65)

            print(
                "Dashboard:",
                BASE_URL + "/dashboard"
            )

            print(
                "Run ID:",
                run_id
            )

    except Exception as error:

        print("\nERROR:", str(error))

        raise SystemExit(1)

if __name__ == "__main__":

    main()