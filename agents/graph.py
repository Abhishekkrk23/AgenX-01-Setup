from typing import TypedDict, List
from langgraph.graph import StateGraph, END
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
import os

from agents.rag import get_relevant_guidelines

# Define the Advanced State of our Graph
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

llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0.1)

# Node 1: The Reader Agent
def reader_agent(state: ReviewState):
    """Reads the raw diff and summarizes the changes."""
    prompt = f"Summarize the following GitHub PR diff technically and briefly:\nDIFF:\n{state['raw_diff']}"
    response = llm.invoke([HumanMessage(content=prompt)])
    return {"parsed_diff_summary": response.content}

# Node 2: The RAG Agent
def rag_agent(state: ReviewState):
    """Retrieves company coding guidelines related to the diff."""
    guidelines = get_relevant_guidelines(state['raw_diff'])
    return {"company_guidelines": guidelines}

# Node 3: The Logic Agent (Runs in Parallel)
def logic_agent(state: ReviewState):
    """Strictly analyzes the code for functional correctness and business logic flaws."""
    system_msg = SystemMessage(content="You are a strict QA Engineer. Analyze the code specifically for functional correctness, off-by-one errors, edge cases, logic flaws, and whether the code actually achieves its intended purpose. ONLY output logic bugs or 'No logic issues found'. IMPORTANT: If you find an issue, YOU MUST quote the exact code snippet and file name from the diff.")
    human_msg = HumanMessage(content=f"Guidelines:\n{state['company_guidelines']}\n\nDiff Summary:\n{state['parsed_diff_summary']}\n\nRaw Diff:\n{state['raw_diff']}")
    response = llm.invoke([system_msg, human_msg])
    return {"logic_report": response.content}

# Node 4: The Security Agent (Runs in Parallel)
def security_agent(state: ReviewState):
    """Strictly analyzes the code for security vulnerabilities."""
    system_msg = SystemMessage(content="You are a strict Security Specialist. Look for hardcoded secrets, SQL injection, XSS. Enforce the company guidelines if they apply. ONLY output security concerns or 'No security issues found'. IMPORTANT: If you find an issue, YOU MUST quote the exact code snippet and file name from the diff.")
    human_msg = HumanMessage(content=f"Guidelines:\n{state['company_guidelines']}\n\nDiff Summary:\n{state['parsed_diff_summary']}\n\nRaw Diff:\n{state['raw_diff']}")
    response = llm.invoke([system_msg, human_msg])
    return {"security_report": response.content}

# Node 5: The Performance Agent (Runs in Parallel)
def performance_agent(state: ReviewState):
    """Strictly analyzes the code for performance bottlenecks."""
    system_msg = SystemMessage(content="You are a strict Performance Specialist. Look for O(N^2) loops, memory leaks. Enforce company guidelines if they apply. ONLY output performance concerns or 'No performance issues found'. IMPORTANT: If you find an issue, YOU MUST quote the exact code snippet and file name from the diff.")
    human_msg = HumanMessage(content=f"Guidelines:\n{state['company_guidelines']}\n\nDiff Summary:\n{state['parsed_diff_summary']}\n\nRaw Diff:\n{state['raw_diff']}")
    response = llm.invoke([system_msg, human_msg])
    return {"performance_report": response.content}

# Node 6: The Best Practices Agent (Runs in Parallel)
def best_practices_agent(state: ReviewState):
    """Deeply analyzes the code for architectural issues like missing atomicity and SOLID principles."""
    system_msg = SystemMessage(content="You are a strict Software Architect. Deeply analyze the code for missing atomic properties (especially in database operations or state changes), lack of thread safety, and violations of SOLID principles. ONLY output architectural concerns or 'No architectural issues found'. IMPORTANT: If you find an issue, YOU MUST quote the exact code snippet and file name from the diff.")
    human_msg = HumanMessage(content=f"Guidelines:\n{state['company_guidelines']}\n\nDiff Summary:\n{state['parsed_diff_summary']}\n\nRaw Diff:\n{state['raw_diff']}")
    response = llm.invoke([system_msg, human_msg])
    return {"best_practices_report": response.content}

# Node 7: The Synthesizer Agent
def synthesizer_agent(state: ReviewState):
    """Combines the reports into a final review and assigns severity."""
    system_msg = SystemMessage(content="You are the Lead Developer. Combine the logic, security, performance, and best-practices reports into a single GitHub PR review. Keep it professional. IMPORTANT: You MUST format the final output as a detailed Markdown table with the following columns: | Category (Logic/Security/Performance/Architecture) | Issue Description | Exact Code Snippet | Recommendation |. Do not write long paragraphs, just provide a brief intro and then the table. At the very end of your review, on a new line, write 'SEVERITY: CRITICAL', 'SEVERITY: WARNING', or 'SEVERITY: INFO' based on the findings.")
    human_msg = HumanMessage(content=f"Logic Report:\n{state['logic_report']}\n\nSecurity Report:\n{state['security_report']}\n\nPerformance Report:\n{state['performance_report']}\n\nBest Practices Report:\n{state['best_practices_report']}")
    response = llm.invoke([system_msg, human_msg])
    
    content = response.content
    severity = "info"
    if "SEVERITY: CRITICAL" in content:
        severity = "critical"
    elif "SEVERITY: WARNING" in content:
        severity = "warning"
        
    return {"final_review": content, "severity": severity}

# Build the Parallel Graph
workflow = StateGraph(ReviewState)

workflow.add_node("reader", reader_agent)
workflow.add_node("rag", rag_agent)
workflow.add_node("logic", logic_agent)
workflow.add_node("security", security_agent)
workflow.add_node("performance", performance_agent)
workflow.add_node("best_practices", best_practices_agent)
workflow.add_node("synthesizer", synthesizer_agent)

# Define the flow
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

# Compile the graph
app = workflow.compile()

def run_review_workflow(raw_diff: str):
    """Executes the advanced multi-agent LangGraph workflow."""
    initial_state = {
        "raw_diff": raw_diff, 
        "parsed_diff_summary": "", 
        "company_guidelines": "",
        "security_report": "",
        "performance_report": "",
        "final_review": "", 
        "severity": "info"
    }
    result = app.invoke(initial_state)
    return result
