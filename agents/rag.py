import os
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.documents import Document

# Initialize the embedding model (this downloads a small, fast model the first time it runs)
# Using 'all-MiniLM-L6-v2' as it is standard and very fast for local use.
embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

CHROMA_DB_DIR = os.path.join(os.path.dirname(__file__), "..", "chroma_db")
GUIDELINES_PATH = os.path.join(os.path.dirname(__file__), "..", "company_guidelines.md")

def initialize_vector_db():
    """Reads the guidelines file and stores it in ChromaDB."""
    if not os.path.exists(GUIDELINES_PATH):
        return None
        
    with open(GUIDELINES_PATH, "r", encoding="utf-8") as f:
        content = f.read()
        
    # Split the guidelines into separate rules (splitting by '##')
    rules = [rule.strip() for rule in content.split("##") if rule.strip()]
    
    docs = [Document(page_content=f"## {rule}") for rule in rules]
    
    # Create or update the vector store
    vectorstore = Chroma.from_documents(
        documents=docs,
        embedding=embeddings,
        persist_directory=CHROMA_DB_DIR
    )
    return vectorstore

def get_relevant_guidelines(code_diff: str) -> str:
    """Retrieves the most relevant coding guidelines based on the code diff."""
    # Ensure DB is initialized
    vectorstore = initialize_vector_db()
    if not vectorstore:
        return "No specific company guidelines found."
        
    # Search for the top 2 most relevant rules based on what changed in the PR
    retriever = vectorstore.as_retriever(search_kwargs={"k": 2})
    relevant_docs = retriever.invoke(code_diff)
    
    # Combine them into a string
    context = "\n\n".join([doc.page_content for doc in relevant_docs])
    return context
