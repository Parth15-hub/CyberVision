
import json
from pathlib import Path

from scanners.base_scanner import BaseScanner


class NucleiScanner(BaseScanner):

    name = "nuclei"


    def parse_report(
        self,
        report_path: Path
    ) -> list[dict]:

        path = self.validate_report(
            report_path
        )

        findings = []

        with path.open(
            "r",
            encoding="utf-8"
        ) as file:

            for line_number, line in enumerate(
                file,
                start=1
            ):

                line = line.strip()

                if not line:
                    continue

                try:

                    record = json.loads(line)

                except json.JSONDecodeError as error:

                    raise ValueError(
                        f"Invalid JSON on line "
                        f"{line_number}"
                    ) from error

                if not isinstance(record, dict):

                    raise ValueError(
                        f"Expected object on line "
                        f"{line_number}"
                    )

                info = record.get("info", {})

                findings.append({

                    "title": info.get(
                        "name",
                        "Unknown finding"
                    ),

                    "description": info.get(
                        "description",
                        ""
                    ),

                    "severity": info.get(
                        "severity",
                        "info"
                    ),

                    "url": record.get(
                        "matched-at",
                        ""
                    ),

                    "parameter": record.get(
                        "parameter"
                    ),

                    "source": self.name,

                    "external_id": record.get(
                        "template-id",
                        ""
                    )

                })

        return findings
