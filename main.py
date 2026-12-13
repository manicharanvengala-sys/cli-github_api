"""Find recently created GitHub repositories with the most stars."""

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests


DURATION_DAYS = {"day": 1, "week": 7, "month": 30, "year": 365}
GITHUB_SEARCH_URL = "https://api.github.com/search/repositories"

def build_query(duration: str) -> str:
    cutoff = datetime.now(timezone.utc) - timedelta(days=DURATION_DAYS[duration])
    return f"created:>={cutoff:%Y-%m-%d}"


def fetch_repositories(duration: str, limit: int) -> list[dict]:
    parameters = {
        "q": build_query(duration),
        "sort": "stars",
        "order": "desc",
        "per_page": limit,
    }
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "trending-repos-cli",
    }

    response = requests.get(
        GITHUB_SEARCH_URL, params=parameters, headers=headers, timeout=10
    )
    response.raise_for_status()
    return [
        {
            "name": repo.get("name"),
            "full_name": repo.get("full_name"),
            "stars": repo.get("stargazers_count"),
            "url": repo.get("html_url"),
        }
        for repo in response.json().get("items", [])
    ]


def main() -> int:
    parser = argparse.ArgumentParser(
        description="List recently created GitHub repositories ranked by stars."
    )
    parser.add_argument(
        "--duration", choices=DURATION_DAYS, default="week",
        help="How far back to search (default: week).",
    )
    parser.add_argument(
        "--limit", type=int, default=10,
        help="Number of repositories to return, from 1 to 100 (default: 10).",
    )
    parser.add_argument(
        "--output", type=Path, default=Path("file.json"),
        help="JSON output path (default: file.json).",
    )
    args = parser.parse_args()

    if not 1 <= args.limit <= 100:
        print("error: --limit must be between 1 and 100", file=sys.stderr)
        return 2

    try:
        repositories = fetch_repositories(args.duration, args.limit)
    except requests.RequestException as error:
        print(f"error: could not contact GitHub: {error}", file=sys.stderr)
        return 1

    args.output.write_text(
        json.dumps(repositories, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Saved {len(repositories)} repositories to {args.output}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())





