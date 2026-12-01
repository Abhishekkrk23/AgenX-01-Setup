from fastapi import APIRouter, Request
from db.database import save_review
from services.github_service import get_pr_diff
from agents.graph import run_review_workflow

router = APIRouter()

@router.post("/github-webhook")
async def github_webhook(request: Request):
    """
    Receives webhook events from GitHub when a PR is opened or updated.
    """
    try:
        payload = await request.json()
        
        # 1. Check if this is a Pull Request event
        if "pull_request" not in payload:
            return {"status": "ignored", "message": "Not a pull request event."}
            
        repo_name = payload["repository"]["full_name"]
        pr_number = payload["pull_request"]["number"]
        pr_title = payload["pull_request"]["title"]
        author = payload["pull_request"]["user"]["login"]
        
        print(f"Processing PR #{pr_number} from {repo_name}...")
        
        # 2. Fetch the raw diff using our GitHub Service
        raw_diff = get_pr_diff(repo_full_name=repo_name, pr_number=pr_number)
        
        if not raw_diff.strip():
             return {"status": "success", "message": "Diff is empty, nothing to review."}
             
        # 3. Pass the diff into our LangGraph AI Engine
        print("Passing diff to the LangGraph Agents...")
        ai_result = run_review_workflow(raw_diff)
        
        final_review = ai_result["final_review"]
        severity = ai_result["severity"]
        
        # 4. Save the real AI review to the database
        save_review(
            pr_title=pr_title,
            repo_name=repo_name,
            author=author,
            review_content=final_review,
            severity=severity
        )
        
        print(f"Review completed and saved! Severity: {severity}")
        return {"status": "success", "message": "AI review saved successfully."}
        
    except Exception as e:
        print(f"Error processing webhook: {e}")
        return {"status": "error", "message": str(e)}
