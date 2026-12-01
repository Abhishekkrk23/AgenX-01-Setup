# AgenX — Autonomous Multi-Agent AI Code Review System

AgenX is an automated Pull Request code review platform powered by **LangGraph**, **Groq (`llama-3.3-70b-versatile`)**, **FastAPI**, **SQLite**, and a **Next.js** dashboard.

## Architecture

```
GitHub PR URL / Webhook / Manual Diff
                │
                ▼
         [Reader Agent]          ── Summarizes PR diff
                │
                ▼
          [RAG Agent]            ── Retrieves matching rules from company_guidelines.md
                │
      ┌─────────┼──────────┬──────────────┐
      ▼         ▼          ▼              ▼
  [Logic]  [Security] [Performance] [Architecture]   (Parallel LangGraph agents)
      └─────────┼──────────┴──────────────┘
                │
                ▼
       [Synthesizer Agent]       ── Produces Markdown review table + severity
                │
                ▼
     SQLite (agenx.db) + Next.js Dashboard
```

## Features

- **On-Demand GitHub PR Review:** Paste any GitHub PR URL (`https://github.com/owner/repo/pull/123` or `owner/repo#123`) directly in the dashboard to fetch the diff and run an AI review.
- **Manual Diff & 1-Click Sample PR:** Test the full 4-agent pipeline immediately in the UI using the built-in sample vulnerable PR or your own diff.
- **GitHub Webhook Integration:** Receives live `pull_request` webhook events on `POST /api/github-webhook`.
- **Custom Guideline Enforcement (RAG):** Enforces rules defined in `company_guidelines.md` (with Chroma vector search when installed, and a built-in deterministic fallback).
- **Dashboard Filtering & Management:** Filter reviews by severity (`CRITICAL`, `WARNING`, `INFO`), inspect Markdown issue tables, and delete reviews.

## Prerequisites

- **Python 3.10+**
- **Node.js 20.9+** & **npm**
- A **Groq API Key** (for LLM inference)
- A **GitHub Personal Access Token** *(optional for public repos; required for private repos)*

## Quick Start

### 1. Clone and configure environment variables

```bash
git clone https://github.com/Abhishekkrk23/AgenX-01-Setup.git
cd AgenX-01-Setup
```

Create a `.env` file in the root directory (you can copy `.env.example`):

```env
GROQ_API_KEY=your_groq_api_key_here
GITHUB_TOKEN=your_github_personal_access_token_here
```

### 2. Start the FastAPI Backend

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

The backend runs at **http://127.0.0.1:8000** (interactive API docs at **http://127.0.0.1:8000/docs**).

### 3. Start the Next.js Frontend

Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:3000** in your browser.

## Deploy Live (Free Cloud Hosting: Render + Vercel)

Deploy the backend and frontend to share a 1-click live demo URL on your resume:

1. **Deploy Backend on [Render](https://render.com) (using `render.yaml`):**
   - Create a **New Blueprint** (or **Web Service**) connected to this GitHub repository.
   - Render detects `render.yaml` automatically (`pip install -r requirements.txt` and `uvicorn main:app --host 0.0.0.0 --port $PORT`).
   - Add your secret env vars: `GROQ_API_KEY` (required) and `GITHUB_TOKEN` (recommended for higher GitHub API rate limits).
   - Copy your Render URL (e.g., `https://agenx-api.onrender.com`).

2. **Deploy Frontend on [Vercel](https://vercel.com):**
   - Import this GitHub repository in Vercel.
   - Set **Root Directory** to `frontend`.
   - Add environment variable `NEXT_PUBLIC_API_URL` = your Render backend URL.
   - Deploy and copy your Vercel URL (e.g., `https://agenx-01-setup.vercel.app`).

3. **Set `FRONTEND_URL` on Render (Optional for custom domains):**
   - `*.vercel.app` origins are already allowed via `CORS_ORIGIN_REGEX`. If you attach a custom domain, set `FRONTEND_URL` on Render to that URL.

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Health check and env configuration status |
| `GET` | `/api/reviews` | List all saved reviews |
| `POST` | `/api/reviews/github-pr` | Fetch a GitHub PR by URL (`pr_url`) and run review |
| `POST` | `/api/reviews/diff` | Run review on a submitted code diff |
| `DELETE` | `/api/reviews/{review_id}` | Delete a saved review |
| `POST` | `/api/github-webhook` | GitHub Pull Request webhook receiver |

