import requests

url = "http://127.0.0.1:3000/"

security_headers = [
    "Content-Security-Policy",
    "X-Frame-Options",
    "X-Content-Type-Options",
    "Referrer-Policy",
    "Permissions-Policy"
]

try:
    response = requests.get(
        url,
        timeout=10,
        allow_redirects=False
    )

    print("CyberVision - Header Inspector")
    print("-" * 40)

    for header in security_headers:
        if header in response.headers:
            print(f"[PRESENT] {header}")
        else:
            print(f"[ABSENT]  {header}")

except requests.RequestException as error:
    print("Request failed:", error)