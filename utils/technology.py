
def identify_technologies(
    headers: dict,
    html_profile: dict
) -> list[dict]:

    technologies = []
    server = headers.get(
        "Server", ""
    ).lower()

    powered_by = headers.get(
        "X-Powered-By", ""
    ).lower()

    if "apache" in server:
        technologies.append({
            "name": "Apache",
            "source": "Server header",
            "confidence": "indicative"
        })

    if "nginx" in server:
        technologies.append({
            "name": "Nginx",
            "source": "Server header",
            "confidence": "indicative"
        })

    if "express" in powered_by:
        technologies.append({
            "name": "Express",
            "source": "X-Powered-By header",
            "confidence": "indicative"
        })

    if "php" in powered_by:
        technologies.append({
            "name": "PHP",
            "source": "X-Powered-By header",
            "confidence": "indicative"
        })

    if html_profile.get("angular_hint"):
        technologies.append({
            "name": "Angular",
            "source": "HTML framework indicator",
            "confidence": "indicative"
        })

    if html_profile.get("generator"):
        technologies.append({
            "name": html_profile["generator"],
            "source": "Generator metadata",
            "confidence": "indicative"
        })
    return technologies