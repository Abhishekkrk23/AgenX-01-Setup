import os
import re
from typing import Dict, Tuple
import requests

GITHUB_API_TIMEOUT = 20
PR_URL_PATTERN = re.compile(
    r"^(?:https?://github\.com/)?([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)/pull/(\d+)(?:[/?#].*)?$"
)
PR_SHORTHAND_PATTERN = re.compile(
    r"^([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)#(\d+)$"
)


def parse_pr_url(pr_input: str) -> Tuple[str, int]:
    """
    Parses a GitHub PR URL (e.g. https://github.com/owner/repo/pull/123)
    or shorthand (owner/repo#123) into (repo_full_name, pr_number).
    """
    cleaned = pr_input.strip()
    match = PR_URL_PATTERN.match(cleaned) or PR_SHORTHAND_PATTERN.match(cleaned)
    if not match:
        raise ValueError(
            "Invalid GitHub PR format. Use a URL like 'https://github.com/owner/repo/pull/123' or 'owner/repo#123'."
        )
    repo_full_name, pr_number_str = match.groups()
    return repo_full_name, int(pr_number_str)


def _build_headers(accept: str) -> Dict[str, str]:
    headers = {
        "Accept": accept,
        "User-Agent": "AgenX-Code-Reviewer",
    }
    token = os.getenv("GITHUB_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _handle_github_error(response: requests.Response, repo_full_name: str, pr_number: int) -> None:
    if response.status_code == 404:
        raise RuntimeError(
            f"PR #{pr_number} not found in '{repo_full_name}'. "
            "Verify the URL/PR number, or set GITHUB_TOKEN in .env if the repository is private."
        )
    if response.status_code in (401, 403):
        raise RuntimeError(
            f"GitHub API access denied ({response.status_code}) for '{repo_full_name}' PR #{pr_number}. "
            "Set a valid GITHUB_TOKEN in .env to access private repos or avoid rate limits."
        )
    raise RuntimeError(
        f"GitHub API error ({response.status_code}) while fetching '{repo_full_name}' PR #{pr_number}: {response.text}"
    )


def get_pr_metadata(repo_full_name: str, pr_number: int) -> Dict[str, str]:
    """
    Fetches Pull Request metadata (title, author, html_url) from GitHub.
    Works without GITHUB_TOKEN for public repositories (subject to GitHub rate limits).
    """
    url = f"https://api.github.com/repos/{repo_full_name}/pulls/{pr_number}"
    headers = _build_headers("application/vnd.github.v3+json")
    response = requests.get(url, headers=headers, timeout=GITHUB_API_TIMEOUT)

    if response.status_code != 200:
        _handle_github_error(response, repo_full_name, pr_number)

    data = response.json()
    return {
        "title": data.get("title") or f"PR #{pr_number}",
        "author": (data.get("user") or {}).get("login") or "unknown",
        "html_url": data.get("html_url") or f"https://github.com/{repo_full_name}/pull/{pr_number}",
    }


def get_pr_diff(repo_full_name: str, pr_number: int) -> str:
    """
    Fetches the raw diff of a Pull Request from GitHub.
    Uses GITHUB_TOKEN if configured; public repositories also work without a token.
    """
    url = f"https://api.github.com/repos/{repo_full_name}/pulls/{pr_number}"
    headers = _build_headers("application/vnd.github.v3.diff")
    response = requests.get(url, headers=headers, timeout=GITHUB_API_TIMEOUT)

    if response.status_code == 200:
        return response.text

    _handle_github_error(response, repo_full_name, pr_number)
    return ""
