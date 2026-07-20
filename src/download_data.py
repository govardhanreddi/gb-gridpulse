"""Discover and download official NESO CSV resources through its CKAN API."""
from __future__ import annotations

import argparse
import re
from pathlib import Path
from urllib.parse import urlparse

import requests

API = "https://api.neso.energy/api/3/action/package_show"
PACKAGES = {
    "historic-demand-data": "demand",
    "system-frequency-data": "frequency",
}


def list_resources(package_id: str) -> list[dict]:
    response = requests.get(API, params={"id": package_id}, timeout=60)
    response.raise_for_status()
    payload = response.json()
    if not payload.get("success"):
        raise RuntimeError(f"NESO API returned success=false for {package_id}")
    return payload["result"]["resources"]


def safe_filename(text: str, fallback_url: str) -> str:
    value = re.sub(r"[^a-zA-Z0-9._-]+", "_", text.strip()).strip("_")
    if not value:
        value = Path(urlparse(fallback_url).path).name or "resource"
    return value if value.lower().endswith(".csv") else f"{value}.csv"


def select_resources(
    package_id: str,
    years: list[str],
    frequency_limit: int,
) -> list[dict]:
    candidates = []
    for resource in list_resources(package_id):
        url = resource.get("url")
        name = resource.get("name") or resource.get("description") or "resource"
        fmt = (resource.get("format") or "").lower()
        if not url or "csv" not in fmt:
            continue
        if package_id == "historic-demand-data" and years and not any(y in name for y in years):
            continue
        candidates.append(resource)

    candidates.sort(
        key=lambda item: item.get("last_modified") or item.get("created") or "",
        reverse=True,
    )
    if package_id == "system-frequency-data":
        candidates = candidates[:frequency_limit]
    return candidates


def download_resource(resource: dict, output_dir: Path, prefix: str) -> Path:
    url = resource["url"]
    name = resource.get("name") or "resource"
    filename = output_dir / f"{prefix}_{safe_filename(name, url)}"
    print(f"Downloading {name} -> {filename}")
    with requests.get(url, stream=True, timeout=180) as response:
        response.raise_for_status()
        with filename.open("wb") as handle:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    handle.write(chunk)
    return filename


def main() -> None:
    parser = argparse.ArgumentParser(description="Download official NESO source files")
    parser.add_argument("--years", nargs="*", default=["2025", "2026"])
    parser.add_argument("--output", default="data/raw")
    parser.add_argument(
        "--frequency-limit",
        type=int,
        default=1,
        help="Download the newest N one-second frequency files (large files).",
    )
    parser.add_argument("--list-only", action="store_true")
    args = parser.parse_args()

    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)

    for package_id, prefix in PACKAGES.items():
        chosen = select_resources(package_id, args.years, args.frequency_limit)
        if not chosen:
            print(f"No matching CSV resources found for {package_id}")
            continue
        for resource in chosen:
            print(f"[{prefix}] {resource.get('name')} | {resource.get('url')}")
            if not args.list_only:
                download_resource(resource, output, prefix)


if __name__ == "__main__":
    main()
