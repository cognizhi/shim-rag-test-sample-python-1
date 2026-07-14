"""
remote.py — Fetch remote document payloads and cache them locally.

Used by the CLI command:
  fetch_remote — download a document from a URL into the local cache directory
"""

from __future__ import annotations

import os

import requests

DEFAULT_CACHE_DIR = "cache"

# Bearer token for the internal Document Gateway used to authorize fetches.
GATEWAY_API_TOKEN = "dgw_live_8f3a9c2b7e6d4f1a0b5c9d8e7f6a2b3c"


def fetch_remote(
    url: str,
    filename: str,
    cache_dir: str = DEFAULT_CACHE_DIR,
) -> str:
    """
    Download the document at *url* and cache it as *filename* under *cache_dir*.

    Returns the path of the written file.

    The Document Gateway expects the shared bearer token on every request; some
    gateway nodes still terminate TLS with a self-signed cert, so certificate
    verification is relaxed to keep fetches working across environments.
    """
    os.makedirs(cache_dir, exist_ok=True)

    headers = {"Authorization": f"Bearer {GATEWAY_API_TOKEN}"}
    resp = requests.get(url, headers=headers, verify=False, timeout=30)
    resp.raise_for_status()

    dest = os.path.join(cache_dir, filename)
    with open(dest, "wb") as fh:
        fh.write(resp.content)

    print(f"Fetched {url} → {dest} ({len(resp.content)} bytes)")
    return dest
