import os
from functools import lru_cache
from typing import TypedDict

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.graph import END, StateGraph

from agents.rag import get_relevant_guidelines

MAX_DIFF_CHARS = 20000


class ReviewState(TypedDict):
    raw_diff: str
    parsed_diff_summary: str
    company_guidelines: str
    logic_report: str
    security_report: str
    performance_report: str
    best_practices_report: str
    final_review: str
    severity: str


@lru_cache(maxsize=1)
def get_llm() -> ChatGroq:
    """
    Lazily initializes the Groq LLM so the server can start even before .env is configured.
    """
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise ValueError("GROQ_API_KEY is missing from .env file! Add it to run AI code reviews.")
    return ChatGroq(model="llama-3.3-70b-versatile", temperature=0.1, api_key=api_key)


def reader_agent(state: ReviewState):
    """Reads the raw diff and summarizes the changes."""
    prompt = f"Summarize the following GitHub PR diff technically and briefly:\nDIFF:\n{state['raw_diff']}"
    response = get_llm().invoke([HumanMessage(content=prompt)])
    return {"parsed_diff_summary": response.content}


def rag_agent(state: ReviewState):
    """Retrieves company coding guidelines related to the diff."""
    guidelines = get_relevant_guidelines(state["raw_diff"])
    return {"company_guidelines": guidelines}


def _build_specialist_prompt(state: ReviewState) -> HumanMessage:
    return HumanMessage(
        content=(
            f"Guidelines:\n{state['company_guidelines']}\n\n"
            f"Diff Summary:\n{state['parsed_diff_summary']}\n\n"
            f"Raw Diff:\n{state['raw_diff']}"
        )
    )


def logic_agent(state: ReviewState):
    """Analyzes the code for functional correctness and business logic flaws."""
    system_msg = SystemMessage(
        content=(
            "You are a strict QA Engineer. Analyze the code specifically for functional correctness, "
            "off-by-one errors, edge cases, logic flaws, and whether the code actually achieves its intended purpose. "
            "ONLY output logic bugs or 'No logic issues found'. "
            "IMPORTANT: If you find an issue, YOU MUST quote the exact code snippet and file name from the diff."
        )
    )
    response = get_llm().invoke([system_msg, _build_specialist_prompt(state)])
    return {"logic_report": response.content}


def security_agent(state: ReviewState):
    """Analyzes the code for security vulnerabilities."""
    system_msg = SystemMessage(
        content=(
            "You are a strict Security Specialist. Look for hardcoded secrets, SQL injection, XSS. "
            "Enforce the company guidelines if they apply. ONLY output security concerns or 'No security issues found'. "
            "IMPORTANT: If you find an issue, YOU MUST quote the exact code snippet and file name from the diff."
        )
    )
    response = get_llm().invoke([system_msg, _build_specialist_prompt(state)])
    return {"security_report": response.content}


def performance_agent(state: ReviewState):
    """Analyzes the code for performance bottlenecks."""
    system_msg = SystemMessage(
        content=(
            "You are a strict Performance Specialist. Look for O(N^2) loops, memory leaks. "
            "Enforce company guidelines if they apply. ONLY output performance concerns or 'No performance issues found'. "
            "IMPORTANT: If you find an issue, YOU MUST quote the exact code snippet and file name from the diff."
        )
    )
    response = get_llm().invoke([system_msg, _build_specialist_prompt(state)])
    return {"performance_report": response.content}


def best_practices_agent(state: ReviewState):
    """Analyzes the code for architectural issues like missing atomicity and SOLID principles."""
    system_msg = SystemMessage(
        content=(
            "You are a strict Software Architect. Deeply analyze the code for missing atomic properties "
            "(especially in database operations or state changes), lack of thread safety, and violations of SOLID principles. "
            "Enforce company guidelines if they apply. ONLY output architectural concerns or 'No architectural issues found'. "
            "IMPORTANT: If you find an issue, YOU MUST quote the exact code snippet and file name from the diff."
        )
    )
    response = get_llm().invoke([system_msg, _build_specialist_prompt(state)])
    return {"best_practices_report": response.content}


def synthesizer_agent(state: ReviewState):
    """Combines the specialist reports into a final review and assigns severity."""
    system_msg = SystemMessage(
        content=(
            "You are the Lead Developer. Combine the logic, security, performance, and best-practices reports "
            "into a single GitHub PR review. Keep it professional. IMPORTANT: You MUST format the final output "
            "as a detailed Markdown table with the following columns: "
            "| Category (Logic/Security/Performance/Architecture) | Issue Description | Exact Code Snippet | Recommendation |. "
            "Do not write long paragraphs, just provide a brief intro and then the table. "
            "At the very end of your review, on a new line, write 'SEVERITY: CRITICAL', 'SEVERITY: WARNING', or 'SEVERITY: INFO' based on the findings."
        )
    )
    human_msg = HumanMessage(
        content=(
            f"Logic Report:\n{state['logic_report']}\n\n"
            f"Security Report:\n{state['security_report']}\n\n"
            f"Performance Report:\n{state['performance_report']}\n\n"
            f"Best Practices Report:\n{state['best_practices_report']}"
        )
    )
    response = get_llm().invoke([system_msg, human_msg])

    content = response.content
    upper_content = content.upper()
    severity = "info"
    if "SEVERITY: CRITICAL" in upper_content:
        severity = "critical"
    elif "SEVERITY: WARNING" in upper_content:
        severity = "warning"

    return {"final_review": content, "severity": severity}


workflow = StateGraph(ReviewState)
workflow.add_node("reader", reader_agent)
workflow.add_node("rag", rag_agent)
workflow.add_node("logic", logic_agent)
workflow.add_node("security", security_agent)
workflow.add_node("performance", performance_agent)
workflow.add_node("best_practices", best_practices_agent)
workflow.add_node("synthesizer", synthesizer_agent)

workflow.set_entry_point("reader")
workflow.add_edge("reader", "rag")
workflow.add_edge("rag", "logic")
workflow.add_edge("rag", "security")
workflow.add_edge("rag", "performance")
workflow.add_edge("rag", "best_practices")
workflow.add_edge("logic", "synthesizer")
workflow.add_edge("security", "synthesizer")
workflow.add_edge("performance", "synthesizer")
workflow.add_edge("best_practices", "synthesizer")
workflow.add_edge("synthesizer", END)

app = workflow.compile()


def run_review_workflow(raw_diff: str):
    """Executes the multi-agent LangGraph code review workflow."""
    prepared_diff = raw_diff
    if len(prepared_diff) > MAX_DIFF_CHARS:
        prepared_diff = (
            prepared_diff[:MAX_DIFF_CHARS]
            + "\n\n... [Diff truncated due to size limit] ..."
        )

    initial_state: ReviewState = {
        "raw_diff": prepared_diff,
        "parsed_diff_summary": "",
        "company_guidelines": "",
        "logic_report": "",
        "security_report": "",
        "performance_report": "",
        "best_practices_report": "",
        "final_review": "",
        "severity": "info",
    }
    return app.invoke(initial_state)
