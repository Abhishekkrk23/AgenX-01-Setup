import logging
import os
import re
from functools import lru_cache
from typing import List

logger = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROMA_DB_DIR = os.path.join(BASE_DIR, "chroma_db")
GUIDELINES_PATH = os.path.join(BASE_DIR, "company_guidelines.md")

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "are", "must",
    "use", "using", "when", "all", "not", "into", "rule", "violation",
}


def _load_guideline_sections() -> List[str]:
    if not os.path.exists(GUIDELINES_PATH):
        return []
    with open(GUIDELINES_PATH, "r", encoding="utf-8") as f:
        content = f.read()
    return [f"## {rule.strip()}" for rule in content.split("##") if rule.strip()][1:] if content.lstrip().startswith("# ") and "\n##" in content else [
        f"## {rule.strip()}" for rule in content.split("##") if rule.strip()
    ]


def _parse_rules() -> List[str]:
    if not os.path.exists(GUIDELINES_PATH):
        return []
    with open(GUIDELINES_PATH, "r", encoding="utf-8") as f:
        content = f.read()
    parts = content.split("\n## ")
    rules = []
    for idx, part in enumerate(parts):
        if idx == 0 and not part.lstrip().startswith("## "):
            continue
        cleaned = part.lstrip("# ").strip()
        if cleaned:
            rules.append(f"## {cleaned}")
    if not rules:
        rules = [f"## {r.strip()}" for r in content.split("##") if r.strip()]
    return rules


@lru_cache(maxsize=1)
def _get_chroma_vectorstore():
    """
    Lazily builds and caches the Chroma vector store when optional RAG packages are available.
    Returns None if dependencies are unavailable so the app can fall back seamlessly.
    """
    try:
        from langchain_chroma import Chroma
        from langchain_huggingface import HuggingFaceEmbeddings
        from langchain_core.documents import Document

        rules = _parse_rules()
        if not rules:
            return None

        embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
        docs = [Document(page_content=rule) for rule in rules]

        vectorstore = Chroma(
            collection_name="agenx_guidelines",
            embedding_function=embeddings,
            persist_directory=CHROMA_DB_DIR,
        )
        if vectorstore._collection.count() == 0:
            vectorstore.add_documents(docs)
        return vectorstore
    except Exception as exc:
        logger.warning("Vector RAG unavailable (%s); using lightweight keyword retriever.", exc)
        return None


def _keyword_retrieve(code_diff: str, rules: List[str], top_k: int = 2) -> str:
    diff_tokens = set(re.findall(r"[A-Za-z0-9_]+", code_diff.lower()))
    scored = []
    for rule in rules:
        rule_tokens = set(re.findall(r"[A-Za-z0-9_]+", rule.lower())) - STOPWORDS
        overlap = len(diff_tokens & rule_tokens)
        scored.append((overlap, rule))

    scored.sort(key=lambda item: item[0], reverse=True)
    if scored and scored[0][0] > 0:
        selected = [rule for _, rule in scored[:top_k]]
    else:
        selected = rules
    return "\n\n".join(selected)


def get_relevant_guidelines(code_diff: str) -> str:
    """
    Retrieves the most relevant coding guidelines for the given code diff.
    Uses Chroma + HuggingFace embeddings when available, with a deterministic fallback.
    """
    rules = _parse_rules()
    if not rules:
        return "No specific company guidelines found."

    vectorstore = _get_chroma_vectorstore()
    if vectorstore is not None:
        try:
            retriever = vectorstore.as_retriever(search_kwargs={"k": min(2, len(rules))})
            relevant_docs = retriever.invoke(code_diff)
            if relevant_docs:
                return "\n\n".join(doc.page_content for doc in relevant_docs)
        except Exception as exc:
            logger.warning("Chroma retrieval failed (%s); falling back to keyword retriever.", exc)

    return _keyword_retrieve(code_diff, rules, top_k=2)
