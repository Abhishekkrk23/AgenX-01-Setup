"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

const API_BASE_URL = (
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

interface Review {
  id: number;
  pr_title: string;
  repo_name: string;
  author: string;
  review_content: string;
  severity: string;
  created_at: string;
}

interface HealthStatus {
  status: string;
  groq_configured: boolean;
  github_token_configured: boolean;
}

const SAMPLE_PR_DIFF = `diff --git a/app/user_service.py b/app/user_service.py
index 12a4b10..99c3e21 100644
--- a/app/user_service.py
+++ b/app/user_service.py
@@ -1,5 +1,20 @@
 import sqlite3
 
+API_SECRET = "gsk_demo_hardcoded_secret_key_12345"
+
+def get_user_by_name(conn, username):
+    print(f"Fetching user: {username}")
+    cursor = conn.cursor()
+    query = f"SELECT * FROM users WHERE username = '{username}'"
+    cursor.execute(query)
+    return cursor.fetchall()
+
+def find_duplicate_emails(users_a, users_b):
+    duplicates = []
+    for u1 in users_a:
+        for u2 in users_b:
+            if u1["email"] == u2["email"]:
+                duplicates.append(u1["email"])
+    return duplicates
`;

function formatTimestamp(rawTimestamp: string): string {
  if (!rawTimestamp) return "";
  const isoCandidate = rawTimestamp.includes("T")
    ? rawTimestamp
    : `${rawTimestamp.replace(" ", "T")}Z`;
  const parsed = new Date(isoCandidate);
  return Number.isNaN(parsed.getTime())
    ? rawTimestamp
    : parsed.toLocaleString();
}

function getSeverityBadgeClasses(severity: string): string {
  const normalized = severity.toLowerCase();
  if (normalized === "critical") {
    return "bg-red-900/30 text-red-400 border border-red-800/50";
  }
  if (normalized === "warning") {
    return "bg-amber-900/30 text-amber-300 border border-amber-700/50";
  }
  return "bg-blue-900/30 text-blue-400 border border-blue-800/50";
}

function getConnectionErrorMessage(): string {
  if (API_BASE_URL.includes("127.0.0.1") || API_BASE_URL.includes("localhost")) {
    return `Cannot reach FastAPI backend at ${API_BASE_URL}. Start it with: uvicorn main:app --reload`;
  }
  return `Cannot reach backend API at ${API_BASE_URL}. If hosted on a free tier, it may be waking up—wait ~30 seconds and click Refresh.`;
}

export default function Dashboard() {
  const [reviews, setReviews] = useState<Review[]>([]);
  const [loading, setLoading] = useState(true);
  const [backendHealth, setBackendHealth] = useState<HealthStatus | null>(null);
  const [connectionError, setConnectionError] = useState<string | null>(null);

  const [activeTab, setActiveTab] = useState<"github" | "manual">("github");
  const [prUrl, setPrUrl] = useState("");
  const [manualTitle, setManualTitle] = useState("Sample Vulnerable PR");
  const [manualRepo, setManualRepo] = useState("Abhishekkrk23/AgenX-01-Setup");
  const [manualAuthor, setManualAuthor] = useState("Abhishekkrk23");
  const [manualDiff, setManualDiff] = useState("");

  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitSuccess, setSubmitSuccess] = useState<string | null>(null);
  const [severityFilter, setSeverityFilter] = useState<
    "all" | "critical" | "warning" | "info"
  >("all");

  const loadReviewsAndHealth = useCallback(async () => {
    const [reviewsRes, healthRes] = await Promise.all([
      fetch(`${API_BASE_URL}/api/reviews`),
      fetch(`${API_BASE_URL}/`),
    ]);

    if (!reviewsRes.ok) {
      throw new Error(`Backend returned HTTP ${reviewsRes.status}`);
    }
    const reviewsJson = await reviewsRes.json();
    const loadedReviews: Review[] =
      reviewsJson.status === "success" && Array.isArray(reviewsJson.data)
        ? reviewsJson.data
        : [];

    const healthJson: HealthStatus | null = healthRes.ok
      ? await healthRes.json()
      : null;

    return { loadedReviews, healthJson };
  }, []);

  const fetchDashboardData = useCallback(async () => {
    setLoading(true);
    setConnectionError(null);
    try {
      const { loadedReviews, healthJson } = await loadReviewsAndHealth();
      setReviews(loadedReviews);
      setBackendHealth(healthJson);
    } catch (error) {
      console.error("Error fetching dashboard data:", error);
      setBackendHealth(null);
      setConnectionError(getConnectionErrorMessage());
    } finally {
      setLoading(false);
    }
  }, [loadReviewsAndHealth]);

  useEffect(() => {
    let active = true;
    loadReviewsAndHealth()
      .then(({ loadedReviews, healthJson }) => {
        if (!active) return;
        setReviews(loadedReviews);
        setBackendHealth(healthJson);
        setConnectionError(null);
        setLoading(false);
      })
      .catch((error) => {
        if (!active) return;
        console.error("Error fetching dashboard data:", error);
        setBackendHealth(null);
        setConnectionError(getConnectionErrorMessage());
        setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [loadReviewsAndHealth]);

  const handleAnalyzeGitHubPr = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!prUrl.trim()) {
      setSubmitError("Enter a GitHub Pull Request URL or owner/repo#number.");
      return;
    }

    setSubmitting(true);
    setSubmitError(null);
    setSubmitSuccess(null);
    try {
      const res = await fetch(`${API_BASE_URL}/api/reviews/github-pr`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ pr_url: prUrl.trim() }),
      });
      const json = await res.json();
      if (!res.ok) {
        throw new Error(json.detail || "Failed to analyze GitHub PR.");
      }

      if (json.data) {
        setReviews((prev) => [json.data, ...prev]);
        setPrUrl("");
        setSubmitSuccess(
          `Completed AI review for "${json.data.pr_title}" (${json.data.severity.toUpperCase()}).`
        );
      }
    } catch (error) {
      setSubmitError(
        error instanceof Error ? error.message : "Failed to analyze GitHub PR."
      );
    } finally {
      setSubmitting(false);
    }
  };

  const handleAnalyzeManualDiff = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!manualDiff.trim()) {
      setSubmitError("Paste a diff or click 'Load Sample PR' first.");
      return;
    }

    setSubmitting(true);
    setSubmitError(null);
    setSubmitSuccess(null);
    try {
      const res = await fetch(`${API_BASE_URL}/api/reviews/diff`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          diff: manualDiff,
          pr_title: manualTitle.trim() || "Manual Code Diff Review",
          repo_name: manualRepo.trim() || "local/manual-review",
          author: manualAuthor.trim() || "developer",
        }),
      });
      const json = await res.json();
      if (!res.ok) {
        throw new Error(json.detail || "Failed to analyze diff.");
      }

      if (json.data) {
        setReviews((prev) => [json.data, ...prev]);
        setSubmitSuccess(
          `Completed AI review for "${json.data.pr_title}" (${json.data.severity.toUpperCase()}).`
        );
      }
    } catch (error) {
      setSubmitError(
        error instanceof Error ? error.message : "Failed to analyze diff."
      );
    } finally {
      setSubmitting(false);
    }
  };

  const handleDeleteReview = async (reviewId: number) => {
    try {
      const res = await fetch(`${API_BASE_URL}/api/reviews/${reviewId}`, {
        method: "DELETE",
      });
      if (res.ok) {
        setReviews((prev) => prev.filter((item) => item.id !== reviewId));
      }
    } catch (error) {
      console.error("Failed to delete review:", error);
    }
  };

  const severityCounts = useMemo(() => {
    return reviews.reduce(
      (acc, r) => {
        const sev = r.severity.toLowerCase();
        if (sev === "critical") acc.critical += 1;
        else if (sev === "warning") acc.warning += 1;
        else acc.info += 1;
        return acc;
      },
      { critical: 0, warning: 0, info: 0 }
    );
  }, [reviews]);

  const filteredReviews = useMemo(() => {
    if (severityFilter === "all") return reviews;
    return reviews.filter(
      (r) => r.severity.toLowerCase() === severityFilter
    );
  }, [reviews, severityFilter]);

  return (
    <div className="min-h-screen bg-neutral-950 text-neutral-50 font-sans p-6 md:p-8">
      <div className="max-w-5xl mx-auto">
        <header className="mb-8 border-b border-neutral-800 pb-6 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h1 className="text-3xl font-bold tracking-tight text-white">
              AgenX <span className="text-neutral-500">Dashboard</span>
            </h1>
            <p className="text-neutral-400 mt-1 text-sm">
              Autonomous Multi-Agent AI Code Review System (LangGraph + RAG + Groq)
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`px-3 py-1 text-xs font-medium rounded-full border ${
                backendHealth
                  ? "bg-emerald-950/60 text-emerald-300 border-emerald-800/60"
                  : "bg-red-950/60 text-red-300 border-red-800/60"
              }`}
            >
              {backendHealth ? "API Connected" : "API Offline"}
            </span>
            {backendHealth && !backendHealth.groq_configured && (
              <span className="px-3 py-1 text-xs font-medium rounded-full bg-amber-950/60 text-amber-300 border border-amber-800/60">
                Missing GROQ_API_KEY
              </span>
            )}
            <button
              type="button"
              onClick={fetchDashboardData}
              className="px-3 py-1.5 text-xs font-medium rounded-lg bg-neutral-900 border border-neutral-700 text-neutral-200 hover:bg-neutral-800 transition-colors cursor-pointer"
            >
              Refresh
            </button>
          </div>
        </header>

        {connectionError && (
          <div className="mb-6 rounded-xl border border-red-800/60 bg-red-950/30 p-4 text-sm text-red-300">
            {connectionError}
          </div>
        )}

        {/* Run AI Review Section */}
        <section className="mb-8 bg-neutral-900 border border-neutral-800 rounded-xl p-6">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-4">
            <div>
              <h2 className="text-lg font-semibold text-white">
                Run On-Demand Code Review
              </h2>
              <p className="text-xs text-neutral-400 mt-0.5">
                Analyze any GitHub Pull Request live or test with a code diff.
              </p>
            </div>
            <div className="inline-flex rounded-lg bg-neutral-950 p-1 border border-neutral-800 self-start">
              <button
                type="button"
                onClick={() => {
                  setActiveTab("github");
                  setSubmitError(null);
                }}
                className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors cursor-pointer ${
                  activeTab === "github"
                    ? "bg-neutral-800 text-white"
                    : "text-neutral-400 hover:text-neutral-200"
                }`}
              >
                GitHub PR URL
              </button>
              <button
                type="button"
                onClick={() => {
                  setActiveTab("manual");
                  setSubmitError(null);
                }}
                className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors cursor-pointer ${
                  activeTab === "manual"
                    ? "bg-neutral-800 text-white"
                    : "text-neutral-400 hover:text-neutral-200"
                }`}
              >
                Manual / Sample Diff
              </button>
            </div>
          </div>

          {activeTab === "github" ? (
            <form onSubmit={handleAnalyzeGitHubPr} className="space-y-3">
              <div className="flex flex-col sm:flex-row gap-3">
                <input
                  type="text"
                  value={prUrl}
                  onChange={(e) => setPrUrl(e.target.value)}
                  placeholder="https://github.com/owner/repo/pull/123 or owner/repo#123"
                  disabled={submitting}
                  className="flex-1 rounded-lg bg-neutral-950 border border-neutral-800 px-3.5 py-2.5 text-sm text-white placeholder-neutral-500 focus:outline-none focus:border-blue-500"
                />
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-5 py-2.5 rounded-lg bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-sm font-medium text-white transition-colors cursor-pointer whitespace-nowrap"
                >
                  {submitting ? "Analyzing PR..." : "Analyze GitHub PR"}
                </button>
              </div>
              <p className="text-xs text-neutral-500">
                Public GitHub PRs work out-of-the-box; private repositories require{" "}
                <code className="text-neutral-300">GITHUB_TOKEN</code> in{" "}
                <code className="text-neutral-300">.env</code>.
              </p>
            </form>
          ) : (
            <form onSubmit={handleAnalyzeManualDiff} className="space-y-3">
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <input
                  type="text"
                  value={manualTitle}
                  onChange={(e) => setManualTitle(e.target.value)}
                  placeholder="PR Title"
                  disabled={submitting}
                  className="rounded-lg bg-neutral-950 border border-neutral-800 px-3 py-2 text-sm text-white placeholder-neutral-500 focus:outline-none focus:border-blue-500"
                />
                <input
                  type="text"
                  value={manualRepo}
                  onChange={(e) => setManualRepo(e.target.value)}
                  placeholder="owner/repo"
                  disabled={submitting}
                  className="rounded-lg bg-neutral-950 border border-neutral-800 px-3 py-2 text-sm text-white placeholder-neutral-500 focus:outline-none focus:border-blue-500"
                />
                <input
                  type="text"
                  value={manualAuthor}
                  onChange={(e) => setManualAuthor(e.target.value)}
                  placeholder="Author"
                  disabled={submitting}
                  className="rounded-lg bg-neutral-950 border border-neutral-800 px-3 py-2 text-sm text-white placeholder-neutral-500 focus:outline-none focus:border-blue-500"
                />
              </div>

              <textarea
                rows={6}
                value={manualDiff}
                onChange={(e) => setManualDiff(e.target.value)}
                placeholder="Paste a git diff or click 'Load Sample Vulnerable PR' to test all 4 AI review agents..."
                disabled={submitting}
                className="w-full rounded-lg bg-neutral-950 border border-neutral-800 p-3 font-mono text-xs text-neutral-200 placeholder-neutral-500 focus:outline-none focus:border-blue-500"
              />

              <div className="flex flex-wrap items-center justify-between gap-3">
                <button
                  type="button"
                  disabled={submitting}
                  onClick={() => {
                    setManualDiff(SAMPLE_PR_DIFF);
                    setManualTitle("Demo: User Auth & Email Deduplication");
                    setSubmitError(null);
                  }}
                  className="px-3.5 py-2 rounded-lg bg-neutral-800 hover:bg-neutral-700 text-xs font-medium text-neutral-200 transition-colors cursor-pointer"
                >
                  Load Sample Vulnerable PR
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-5 py-2.5 rounded-lg bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-sm font-medium text-white transition-colors cursor-pointer"
                >
                  {submitting ? "Running Agents..." : "Analyze Diff"}
                </button>
              </div>
            </form>
          )}

          {submitError && (
            <div className="mt-4 rounded-lg border border-red-800/60 bg-red-950/40 px-4 py-2.5 text-xs text-red-300">
              {submitError}
            </div>
          )}
          {submitSuccess && (
            <div className="mt-4 rounded-lg border border-emerald-800/60 bg-emerald-950/40 px-4 py-2.5 text-xs text-emerald-300">
              {submitSuccess}
            </div>
          )}
        </section>

        {/* Filter Bar */}
        <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            {(
              [
                { key: "all", label: `All (${reviews.length})` },
                { key: "critical", label: `Critical (${severityCounts.critical})` },
                { key: "warning", label: `Warning (${severityCounts.warning})` },
                { key: "info", label: `Info (${severityCounts.info})` },
              ] as const
            ).map((tab) => (
              <button
                key={tab.key}
                type="button"
                onClick={() => setSeverityFilter(tab.key)}
                className={`px-3 py-1.5 text-xs font-medium rounded-full border transition-colors cursor-pointer ${
                  severityFilter === tab.key
                    ? "bg-white text-neutral-950 border-white"
                    : "bg-neutral-900 text-neutral-400 border-neutral-800 hover:text-neutral-200"
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>
          <span className="text-xs text-neutral-500">
            Webhook endpoint: <code className="text-neutral-400">POST /api/github-webhook</code>
          </span>
        </div>

        {/* Reviews List */}
        {loading ? (
          <div className="flex animate-pulse space-x-4">
            <div className="flex-1 space-y-4 py-1">
              <div className="h-4 bg-neutral-800 rounded w-3/4"></div>
              <div className="space-y-2">
                <div className="h-4 bg-neutral-800 rounded"></div>
                <div className="h-4 bg-neutral-800 rounded w-5/6"></div>
              </div>
            </div>
          </div>
        ) : filteredReviews.length === 0 ? (
          <div className="text-center py-16 border border-dashed border-neutral-800 rounded-xl bg-neutral-900/50">
            <p className="text-neutral-400 font-medium">No reviews found.</p>
            <p className="text-sm text-neutral-600 mt-1">
              Paste a GitHub PR URL above, load the sample diff, or send a GitHub webhook.
            </p>
          </div>
        ) : (
          <div className="grid gap-6">
            {filteredReviews.map((review) => (
              <article
                key={review.id}
                className="bg-neutral-900 border border-neutral-800 rounded-xl p-6 shadow-sm hover:border-neutral-700 transition-colors"
              >
                <div className="flex justify-between items-start gap-4 mb-4">
                  <div>
                    <h3 className="text-lg font-semibold text-white">
                      {review.pr_title}
                    </h3>
                    <p className="text-xs text-neutral-400 mt-1">
                      {review.repo_name.includes("/") &&
                      !review.repo_name.startsWith("local/") ? (
                        <a
                          href={`https://github.com/${review.repo_name}`}
                          target="_blank"
                          rel="noreferrer"
                          className="hover:underline text-neutral-300"
                        >
                          {review.repo_name}
                        </a>
                      ) : (
                        review.repo_name
                      )}{" "}
                      • by <span className="text-blue-400">@{review.author}</span>
                    </p>
                  </div>

                  <div className="flex items-center gap-2">
                    <span
                      className={`px-3 py-1 text-xs font-medium rounded-full ${getSeverityBadgeClasses(
                        review.severity
                      )}`}
                    >
                      {review.severity.toUpperCase()}
                    </span>
                    <button
                      type="button"
                      onClick={() => handleDeleteReview(review.id)}
                      title="Delete review"
                      className="px-2.5 py-1 text-xs rounded-lg border border-neutral-800 text-neutral-500 hover:text-red-400 hover:border-red-900/60 transition-colors cursor-pointer"
                    >
                      Delete
                    </button>
                  </div>
                </div>

                <div className="bg-neutral-950 p-4 rounded-lg text-sm text-neutral-300 leading-relaxed border border-neutral-800 overflow-x-auto">
                  <ReactMarkdown
                    remarkPlugins={[remarkGfm]}
                    components={{
                      table: (props) => (
                        <table
                          className="w-full text-left border-collapse mt-3 mb-3 text-xs md:text-sm"
                          {...props}
                        />
                      ),
                      th: (props) => (
                        <th
                          className="border-b border-neutral-700 p-2.5 font-semibold text-white bg-neutral-900/60"
                          {...props}
                        />
                      ),
                      td: (props) => (
                        <td
                          className="border-b border-neutral-800 p-2.5 align-top"
                          {...props}
                        />
                      ),
                      code: (props) => (
                        <code
                          className="bg-neutral-800 px-1.5 py-0.5 rounded text-red-300 font-mono text-xs"
                          {...props}
                        />
                      ),
                    }}
                  >
                    {review.review_content}
                  </ReactMarkdown>
                </div>

                <div className="mt-4 text-right text-xs text-neutral-500">
                  Reviewed at: {formatTimestamp(review.created_at)}
                </div>
              </article>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
