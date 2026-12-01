from dotenv import load_dotenv
load_dotenv()  # This line actually loads your keys from the .env file!

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.webhooks import router as webhooks_router
from db.database import init_db, get_all_reviews

# Initialize the SQLite database
init_db()

app = FastAPI(title="AgenX API", description="Autonomous AI Code Review Agent")

# Allow our Next.js frontend (running on port 3000) to talk to this backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register our webhook routes
app.include_router(webhooks_router, prefix="/api")

@app.get("/api/reviews")
def fetch_reviews():
    """
    Returns all saved reviews for the Next.js dashboard.
    """
    reviews = get_all_reviews()
    return {"status": "success", "data": reviews}

@app.get("/")
def health_check():
    """
    A simple health check endpoint.
    """
    return {"status": "healthy", "message": "AgenX server is running."}
