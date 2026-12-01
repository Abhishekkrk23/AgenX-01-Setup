import logging
import os

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from api.webhooks import router as webhooks_router
from db.database import delete_review, get_all_reviews, init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

init_db()

app = FastAPI(title="AgenX API", description="Autonomous AI Code Review Agent")

allowed_origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]
extra_origin = os.getenv("FRONTEND_URL", "").strip()
if extra_origin and extra_origin not in allowed_origins:
    allowed_origins.append(extra_origin)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(webhooks_router, prefix="/api")


@app.get("/api/reviews")
def fetch_reviews():
    """
    Returns all saved reviews for the Next.js dashboard.
    """
    reviews = get_all_reviews()
    return {"status": "success", "data": reviews}


@app.delete("/api/reviews/{review_id}")
def remove_review(review_id: int):
    """
    Deletes a saved review by ID.
    """
    deleted = delete_review(review_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Review {review_id} not found.")
    return {"status": "success", "message": f"Review {review_id} deleted."}


@app.get("/")
def health_check():
    """
    Health check endpoint.
    """
    return {
        "status": "healthy",
        "message": "AgenX server is running.",
        "groq_configured": bool(os.getenv("GROQ_API_KEY", "").strip()),
        "github_token_configured": bool(os.getenv("GITHUB_TOKEN", "").strip()),
    }
