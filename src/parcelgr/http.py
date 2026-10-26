"""A small fetcher, kept in one place so tests can replace it.

Every reader takes its fetcher as an argument, so a test passes a function that
returns a saved response and no test ever reaches the network.
"""

import urllib.error
import urllib.request
from typing import Dict, Optional

from .errors import TrackingError

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)
"""Carriers serve their tracking pages to browsers. Several answer an obvious
script with a redirect to a consent page, or with nothing at all, so the readers
identify themselves the way the page expects."""

DEFAULT_TIMEOUT = 30


def get(url: str, headers: Optional[Dict[str, str]] = None, timeout: int = DEFAULT_TIMEOUT) -> str:
    """Fetch a URL and return its body as text.

    Raises TrackingError on any failure except an HTTP error, which is returned to
    the caller as part of the exception so a reader can tell 404 (no such parcel)
    from the rest.
    """
    merged = {"User-Agent": USER_AGENT, "Accept": "application/json, text/html, */*"}
    if headers:
        merged.update(headers)
    request = urllib.request.Request(url, headers=merged)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError:
        raise
    except Exception as exc:
        raise TrackingError(f"could not reach {url}: {exc}") from exc
