#!/usr/bin/env python3
import json
import subprocess
import urllib.parse
import urllib.request

HEADERS = {"User-Agent": "keycdn-tools:https://example.com"}
IP_SERVICES = {4: "https://api.ipify.org", 6: "https://api6.ipify.org"}
GEO_URL = "https://tools.keycdn.com/geo.json"


def fetch(url: str, headers: dict[str, str]) -> str:
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=15) as response:
        return response.read().decode()


def location(
    version: int,
    ip_service: str,
    geo_url: str,
    headers: dict[str, str],
) -> str:
    try:
        ip = fetch(ip_service, headers).strip()
        ipquery = urllib.parse.urlencode({"host": ip})
        geoquery = fetch(f"{geo_url}?{ipquery}", headers)
        geo = json.loads(geoquery)["data"]["geo"]

        city = geo.get("city", "?")
        region = geo.get("region_name", "?")
        code = geo.get("region_code", "?")
        return f"{ip}:\n{city}, {region} ({code})"
    except (TimeoutError, json.JSONDecodeError, KeyError, TypeError) as error:
        return f"IPv{version}: unavailable ({error})"


def main(
    ip_services: dict[int, str] = IP_SERVICES,
    geo_url: str = GEO_URL,
    headers: dict[str, str] = HEADERS,
) -> None:
    ipdata = []
    for version, service in ip_services.items():
        ipdata.append(location(version, service, geo_url, headers))
    message = "\n\n".join(ipdata)
    subprocess.run(["notify-send", "IP locations", message], check=True)


if __name__ == "__main__":
    main()
