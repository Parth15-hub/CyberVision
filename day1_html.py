import requests
from bs4 import BeautifulSoup

url = "http://127.0.0.1:3000/"

try:
    response = requests.get(
        url,
        timeout=10,
        allow_redirects=False
    )

    soup = BeautifulSoup(
        response.text,
        "html.parser"
    )

    title = (
        soup.title.get_text(strip=True)
        if soup.title
        else "No title found"
    )

    print("CyberVision - HTML Inspector")
    print("-" * 40)

    print("Page Title:", title)
    print("Status Code:", response.status_code)
    print("Number of Forms:", len(soup.find_all("form")))
    print("Number of Links:", len(soup.find_all("a")))

except requests.RequestException as error:
    print("Request failed:", error)