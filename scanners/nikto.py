
import json

from pathlib import Path
from urllib.parse import urljoin

from scanners.base_scanner import BaseScanner


class NiktoScanner(BaseScanner):

    name = "nikto"


    def __init__(
        self,
        target: str
    ):

        self.target = target


    def parse_report(
        self,
        report_path: Path
    ) -> list[dict]:

        path = self.validate_report(
            report_path
        )

        with path.open(
            "r",
            encoding="utf-8"
        ) as file:

            report = json.load(file)

        findings = []

        for record in report.get(
            "vulnerabilities",
            []
        ):

            title = record.get(
                "msg",
                "Unknown finding"
            )

            findings.append({

                "title": title,

                "description": title,

                "severity": record.get(
                    "severity",
                    "info"
                ),

                "url": urljoin(
                    self.target,
                    record.get("url", "/")
                ),

                "parameter": None,

                "source": self.name,

                "external_id": str(
                    record.get("id", "")
                )

            })

        return findings
