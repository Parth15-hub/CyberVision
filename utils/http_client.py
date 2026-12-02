from time import perf_counter
import requests
from app.config import REQUEST_TIMEOUT
from utils.scope import validate_target

def inspect_http(url: str) -> dict:
    """Collect basic observations from a local lab."""
    target = validate_target(url)
    started = perf_counter()

    with requests.Session() as session:
        session.trust_env = False
        response = session.get(
            target,
            timeout=REQUEST_TIMEOUT,
            allow_redirects=False
        )
    elapsed = perf_counter() - started

    safe_headers = [
        "Server",
        "X-Powered-By",
        "Content-Type",
        "Content-Length",
        "Content-Security-Policy",
        "X-Frame-Options",
        "X-Content-Type-Options",
        "Referrer-Policy",
        "Permissions-Policy",
        "Strict-Transport-Security"
    ]

    headers = {}

    for name in safe_headers:
        if name in response.headers:
            headers[name] = response.headers[name]

    return {
        "url": target,
        "status_code": response.status_code,
        "content_type": response.headers.get(
            "Content-Type", ""
        ),
        "response_size": len(response.content),
        "response_time_ms": round(
            elapsed * 1000,
            2
        ),
        "headers": headers,
        "html": response.text,
        "redirect_detected": response.is_redirect
    }