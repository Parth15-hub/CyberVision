
from pathlib import Path


PROJECT_NAME = "CyberVision"
VERSION = "0.2.0"

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"
EVIDENCE_DIR = BASE_DIR / "evidence"
REPORTS_DIR = BASE_DIR / "reports"

DATABASE_PATH = DATA_DIR / "cybervision.db"

LAB_TARGETS = {
    "juice_shop": "http://127.0.0.1:3000",
    "dvwa": "http://127.0.0.1:4280"
}

REQUEST_TIMEOUT = 10


def initialize_directories():

    for directory in [
        DATA_DIR,
        EVIDENCE_DIR,
        REPORTS_DIR
    ]:
        directory.mkdir(
            parents=True,
            exist_ok=True
        )


initialize_directories()
