
import json
import httpx


BASE_URL = "http://127.0.0.1:8000"


def main():

    print("=" * 60)
    print("       CYBERVISION - VERSION 0.9")
    print("           FASTAPI BACKEND")
    print("=" * 60)

    try:

        with httpx.Client(
            base_url=BASE_URL,
            timeout=60.0,
            trust_env=False
        ) as client:

            print("\n[1/7] Testing backend health...")

            response = client.get("/api/health")
            response.raise_for_status()
            print(response.json())

            print("\n[2/7] Retrieving modes...")

            response = client.get("/api/modes")
            response.raise_for_status()

            for mode in response.json():
                print(mode["mode"], "-", mode["name"])

            print("\n[3/7] Creating M3 scan...")

            response = client.post(
                "/api/scans",
                json={
                    "lab": "juice_shop",
                    "mode": "M3",
                    "offline": True
                }
            )

            response.raise_for_status()

            scan = response.json()

            print(json.dumps(scan, indent=4))

            if scan["status"] != "completed":
                raise RuntimeError("Scan did not complete.")

            run_id = scan["run_id"]

            print("\n[4/7] Retrieving findings...")

            response = client.get(
                f"/api/scans/{run_id}/findings"
            )

            response.raise_for_status()

            print(
                "Total findings:",
                response.json()["total"]
            )

            print("\n[5/7] Retrieving verdicts...")

            response = client.get(
                f"/api/scans/{run_id}/verdicts"
            )

            response.raise_for_status()

            print(
                "Total verdicts:",
                response.json()["total"]
            )

            print("\n[6/7] Retrieving risks...")

            response = client.get(
                f"/api/scans/{run_id}/risks"
            )

            response.raise_for_status()

            print(
                json.dumps(
                    response.json()["summary"],
                    indent=4
                )
            )

            print("\n[7/7] Retrieving workflow...")

            response = client.get(
                f"/api/scans/{run_id}/workflow"
            )

            response.raise_for_status()

            print(
                " -> ".join(
                    response.json()["visited_nodes"]
                )
            )

            print("\n" + "=" * 60)
            print("ALL API DEMONSTRATIONS COMPLETED")
            print("=" * 60)

    except httpx.ConnectError:

        print("\nERROR: Backend server is not running.")
        print("Start the server using:")
        print(
            "python -m uvicorn api.main:app "
            "--host 127.0.0.1 --port 8000"
        )
        raise SystemExit(1)

    except httpx.HTTPStatusError as error:

        print("\nHTTP ERROR:", error.response.status_code)
        print(error.response.text)
        raise SystemExit(1)

    except Exception as error:

        print("\nERROR:", str(error))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
