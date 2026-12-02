from bs4 import BeautifulSoup

def parse_html(html: str) -> dict:
    """Extract basic metadata from supplied HTML."""
    soup = BeautifulSoup(
        html,
        "html.parser"
    )
    title = (
        soup.title.get_text(strip=True)
        if soup.title
        else "Unknown"
    )

    forms = soup.find_all("form")
    links = soup.find_all("a")
    scripts = soup.find_all("script")

    generator = soup.find(
        "meta",
        attrs={"name": "generator"}
    )

    generator_value = (
        generator.get("content", "")
        if generator
        else None
    )

    form_methods = []
    for form in forms:
        method = form.get(
            "method",
            "get"
        ).upper()
        form_methods.append(method)

    return {
        "page_title": title,
        "form_count": len(forms),
        "link_count": len(links),
        "script_count": len(scripts),
        "form_methods": form_methods,
        "generator": generator_value,
        "angular_hint": bool(
            soup.find(attrs={"ng-version": True})
            or soup.find("app-root")
        ),
        "javascript_present": len(scripts) > 0
    }