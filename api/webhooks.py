import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from agents.graph import run_review_workflow
from db.database import save_review
from services.github_service import get_pr_diff, get_pr_metadata, parse_pr_url

logger = logging.getLogger(__name__)
router = APIRouter()


class GitHubPRReviewRequest(BaseModel):
    pr_url: Optional[str] = Field(
        default=None,
        description="GitHub Pull Request URL (e.g. https://github.com/owner/repo/pull/1) or owner/repo#1",
    )
    repo_full_name: Optional[str] = Field(default=None, description="Repository in owner/repo format")
    pr_number: Optional[int] = Field(default=None, ge=1, description="Pull Request number")


class ManualDiffReviewRequest(BaseModel):
    diff: str = Field(..., min_length=1, description="Raw git diff or code snippet to analyze")
    pr_title: str = Field(default="Manual Code Diff Review", min_length=1)
    repo_name: str = Field(default="local/manual-review", min_length=1)
    author: str = Field(default="developer", min_length=1)


def _execute_and_save_review(
    raw_diff: str,
    pr_title: str,
    repo_name: str,
    author: str,
):
    ai_result = run_review_workflow(raw_diff)
    return save_review(
        pr_title=pr_title,
        repo_name=repo_name,
        author=author,
        review_content=ai_result["final_review"],
        severity=ai_result["severity"],
    )


@router.post("/github-webhook")
async def github_webhook(request: Request):
    """
    Receives webhook events from GitHub when a PR is opened or updated.
    """
    try:
        payload = await request.json()

        if "pull_request" not in payload:
            return {"status": "ignored", "message": "Not a pull request event."}

        repo_name = payload["repository"]["full_name"]
        pr_number = payload["pull_request"]["number"]
        pr_title = payload["pull_request"]["title"]
        author = payload["pull_request"]["user"]["login"]

        logger.info("Processing webhook PR #%s from %s", pr_number, repo_name)

        raw_diff = await run_in_threadpool(get_pr_diff, repo_name, pr_number)
        if not raw_diff.strip():
            return {"status": "success", "message": "Diff is empty, nothing to review."}

        saved = await run_in_threadpool(
            _execute_and_save_review, raw_diff, pr_title, repo_name, author
        )
        logger.info("Webhook review completed and saved (severity=%s)", saved.get("severity"))
        return {"status": "success", "message": "AI review saved successfully.", "data": saved}

    except Exception as exc:
        logger.exception("Error processing GitHub webhook")
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/reviews/github-pr")
def review_github_pr(payload: GitHubPRReviewRequest):
    """
    Fetches any GitHub Pull Request by URL (or owner/repo + pr_number),
    runs the multi-agent AI code review, and saves the result.
    """
    try:
        if payload.pr_url and payload.pr_url.strip():
            repo_name, pr_number = parse_pr_url(payload.pr_url)
        elif payload.repo_full_name and payload.pr_number:
            repo_name = payload.repo_full_name.strip()
            pr_number = payload.pr_number
        else:
            raise ValueError("Provide either 'pr_url' or both 'repo_full_name' and 'pr_number'.")

        logger.info("Manual GitHub PR review requested for %s#%s", repo_name, pr_number)
        metadata = get_pr_metadata(repo_name, pr_number)
        raw_diff = get_pr_diff(repo_name, pr_number)

        if not raw_diff.strip():
            raise ValueError(f"PR #{pr_number} in '{repo_name}' has an empty diff.")

        saved = _execute_and_save_review(
            raw_diff=raw_diff,
            pr_title=metadata["title"],
            repo_name=repo_name,
            author=metadata["author"],
        )
        return {"status": "success", "data": saved}

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    except Exception as exc:
        logger.exception("Error reviewing GitHub PR")
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/reviews/diff")
def review_manual_diff(payload: ManualDiffReviewRequest):
    """
    Runs the multi-agent AI code review directly on a submitted diff or code snippet.
    """
    try:
        if not payload.diff.strip():
            raise ValueError("Diff content cannot be empty.")

        logger.info("Manual diff review requested for '%s'", payload.pr_title)
        saved = _execute_and_save_review(
            raw_diff=payload.diff,
            pr_title=payload.pr_title.strip(),
            repo_name=payload.repo_name.strip(),
            author=payload.author.strip(),
        )
        return {"status": "success", "data": saved}

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        logger.exception("Error reviewing manual diff")
        raise HTTPException(status_code=500, detail=str(exc))
