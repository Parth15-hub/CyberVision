from abc import ABC, abstractmethod
from pathlib import Path

class BaseScanner(ABC):

    name: str
    @abstractmethod
    def parse_report(
        self,
        report_path: Path
    ) -> list[dict]:
        """Read a saved scanner report."""
        raise NotImplementedError

    def validate_report(
        self,
        report_path: Path
    ) -> Path:
        path = Path(report_path)
        if not path.is_file():

            raise FileNotFoundError(
                f"Report not found: {path}"
            )
        return path