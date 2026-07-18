#!/usr/bin/env python3
import json
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: healthcheck.py <url>")

    request = Request(sys.argv[1], headers={"Accept": "application/json"})
    try:
        with urlopen(request, timeout=2) as response:
            payload = json.load(response)
            if response.status != 200 or payload.get("status") != "healthy":
                raise SystemExit(1)
    except (HTTPError, URLError, TimeoutError, ValueError):
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
