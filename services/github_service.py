import os
import requests

def get_pr_diff(repo_full_name: str, pr_number: int) -> str:
    """
    Fetches the raw diff of a Pull Request from GitHub.
    Requires a valid GITHUB_TOKEN since the repository is private.
    """
    token = os.getenv("GITHUB_TOKEN")
    if not token:
        raise ValueError("GITHUB_TOKEN is missing from .env file!")

    url = f"https://api.github.com/repos/{repo_full_name}/pulls/{pr_number}"
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github.v3.diff" # This header asks GitHub for the raw diff format
    }

    response = requests.get(url, headers=headers)
    
    if response.status_code == 200:
        return response.text
    else:
        raise Exception(f"Failed to fetch PR diff: {response.status_code} - {response.text}")
