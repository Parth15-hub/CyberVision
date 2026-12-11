
from pathlib import Path

from jinja2 import (
    Environment,
    FileSystemLoader,
    select_autoescape
)

from app.config import BASE_DIR

def generate_html_report(
    data: dict,
    output_path: Path
) -> Path:

    environment = Environment(

        loader=FileSystemLoader(
            str(BASE_DIR / "templates")
        ),

        autoescape=select_autoescape(
            ["html", "xml"],
            default_for_string=True
        )
    )

    template = environment.get_template(
        "security_report.html"
    )

    rendered = template.render(**data)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    output_path.write_text(
        rendered,
        encoding="utf-8"
    )

    return output_path