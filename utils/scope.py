from app.config import LAB_TARGETS

def get_lab_target(lab_name: str) -> str:
    """Return the configured URL for an approved lab."""

    if lab_name not in LAB_TARGETS:
        raise ValueError(
            f"Unknown lab target: {lab_name}"
        )
    return LAB_TARGETS[lab_name]

def validate_target(url: str) -> str:
    """Allow only explicitly configured lab homepages."""

    allowed_targets = {
        target.rstrip("/")
        for target in LAB_TARGETS.values()
    }

    normalized_url = url.rstrip("/")
    if normalized_url not in allowed_targets:
        raise ValueError(
            "Target is outside the permitted local lab scope."
        )

    return normalized_url + "/"

def list_lab_targets() -> dict:
    return LAB_TARGETS.copy()