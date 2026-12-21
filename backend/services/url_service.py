import httpx
import ipaddress
import socket
from urllib.parse import urlsplit
from bs4 import BeautifulSoup


def extract_url_content(url: str):

    parsed = urlsplit(url)

    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("Invalid URL")

    addresses = socket.getaddrinfo(parsed.hostname, None)

    for address in addresses:
        ip = ipaddress.ip_address(address[4][0])

        if not ip.is_global:
            raise ValueError("URL must point to a public website")

    with httpx.Client(
        timeout=10,
        follow_redirects=False,
        trust_env=False
    ) as client:

        with client.stream("GET", url) as response:
            response.raise_for_status()

            data = bytearray()

            for chunk in response.iter_bytes():
                data.extend(chunk)

                if len(data) > 1_000_000:
                    raise ValueError("Website content is too large")

    soup = BeautifulSoup(bytes(data), "html.parser")

    for tag in soup(["script", "style", "nav", "footer"]):
        tag.decompose()

    return soup.get_text(separator=" ", strip=True)