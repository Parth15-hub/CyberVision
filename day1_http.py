import requests

url = "http://127.0.0.1:3000/"

try:
    response = requests.get(
        url,
        timeout=10,
        allow_redirects=False
    )

    print("CyberVision - HTTP Inspector")
    print("-" * 40)

    print("URL:", response.url)
    print("Status Code:", response.status_code)
    print("Content Type:", response.headers.get("Content-Type"))
    print("Response Size:", len(response.content), "bytes")

except requests.RequestException as error:
    print("Request failed:", error)