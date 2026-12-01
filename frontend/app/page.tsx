"use client";

import { useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

// Define the shape of our Review data coming from FastAPI
interface Review {
  id: number;
  pr_title: string;
  repo_name: string;
  author: string;
  review_content: string;
  severity: string;
  created_at: string;
}

export default function Dashboard() {
  const [reviews, setReviews] = useState<Review[]>([]);
  const [loading, setLoading] = useState(true);

  // Fetch reviews from our FastAPI backend when the page loads
  useEffect(() => {
    fetch("http://127.0.0.1:8000/api/reviews")
      .then((res) => res.json())
      .then((data) => {
        if (data.status === "success") {
          setReviews(data.data);
        }
        setLoading(false);
      })
      .catch((error) => {
        console.error("Error fetching reviews:", error);
        setLoading(false);
      });
  }, []);

  return (
    <div className="min-h-screen bg-neutral-950 text-neutral-50 font-sans p-8">
      <div className="max-w-5xl mx-auto">
        <header className="mb-10 border-b border-neutral-800 pb-6">
          <h1 className="text-3xl font-bold tracking-tight text-white">
            AgenX <span className="text-neutral-500">Dashboard</span>
          </h1>
          <p className="text-neutral-400 mt-2 text-sm">
            Autonomous AI Code Review Analysis
          </p>
        </header>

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
        ) : reviews.length === 0 ? (
          <div className="text-center py-20 border border-dashed border-neutral-800 rounded-xl bg-neutral-900/50">
            <p className="text-neutral-500">No reviews found.</p>
            <p className="text-sm text-neutral-600 mt-1">Waiting for GitHub webhooks...</p>
          </div>
        ) : (
          <div className="grid gap-6">
            {reviews.map((review) => (
              <div
                key={review.id}
                className="bg-neutral-900 border border-neutral-800 rounded-xl p-6 shadow-sm hover:border-neutral-700 transition-colors"
              >
                <div className="flex justify-between items-start mb-4">
                  <div>
                    <h2 className="text-lg font-semibold text-white">
                      {review.pr_title}
                    </h2>
                    <p className="text-xs text-neutral-400 mt-1">
                      {review.repo_name} • by <span className="text-blue-400">@{review.author}</span>
                    </p>
                  </div>
                  <span
                    className={`px-3 py-1 text-xs font-medium rounded-full ${
                      review.severity === "critical"
                        ? "bg-red-900/30 text-red-400 border border-red-800/50"
                        : "bg-blue-900/30 text-blue-400 border border-blue-800/50"
                    }`}
                  >
                    {review.severity.toUpperCase()}
                  </span>
                </div>
                
                <div className="bg-neutral-950 p-4 rounded-lg text-sm text-neutral-300 leading-relaxed border border-neutral-800 overflow-x-auto">
                  <ReactMarkdown 
                    remarkPlugins={[remarkGfm]}
                    components={{
                      table: ({node, ...props}) => <table className="w-full text-left border-collapse mt-4 mb-4" {...props} />,
                      th: ({node, ...props}) => <th className="border-b border-neutral-700 p-2 font-semibold text-white" {...props} />,
                      td: ({node, ...props}) => <td className="border-b border-neutral-800 p-2" {...props} />,
                      code: ({node, ...props}) => <code className="bg-neutral-800 px-1 py-0.5 rounded text-red-300 font-mono text-xs" {...props} />
                    }}
                  >
                    {review.review_content}
                  </ReactMarkdown>
                </div>
                
                <div className="mt-4 text-right text-xs text-neutral-500">
                  Reviewed at: {new Date(review.created_at).toLocaleString()}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
