# app/langchain_rag.py
from langchain_community.vectorstores import FAISS
from app.config import FAISS_DIR, OLLAMA_HOST, OPENAI_API_KEY
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
import os

# Try Ollama LLM then fallback to OpenAI
try:
    from langchain.llms import Ollama
    def get_llm():
        if OLLAMA_HOST:
            return Ollama(model="llama3", temperature=0, base_url=OLLAMA_HOST)
        raise Exception("OLLAMA_HOST not set")
except Exception:
    try:
        from langchain.llms import OpenAI
        def get_llm():
            if OPENAI_API_KEY:
                return OpenAI(temperature=0, openai_api_key=OPENAI_API_KEY)
            raise RuntimeError("No LLM available: set OLLAMA_HOST or OPENAI_API_KEY")
    except Exception:
        raise RuntimeError("No supported LLM integration found")

# Embeddings wrapper (OllamaEmbeddings preferred)
try:
    from langchain.embeddings import OllamaEmbeddings
    def get_embeddings():
        return OllamaEmbeddings()
except Exception:
    # fallback: use sentence-transformers wrapper from ingest
    from ingest.ingest import get_embeddings as ingest_get_embeddings
    def get_embeddings():
        return ingest_get_embeddings()
    
PROMPT = PromptTemplate(
    input_variables=["question", "context"],
    template=(
        "You are a medical-awareness assistant. Use only the provided context to answer.\n"
        "Cite sources where possible with the 'source' metadata.\n\n"
        "Context:\n{context}\n\nQuestion:\n{question}\n\nAnswer (concise, helpful):\n"
        "Disclaimer: This information is for awareness only and NOT a substitute for medical advice. "
        "If the user is in an emergency, instruct them to seek immediate medical help."
    )
)

def load_vectorstore():
    embeddings = get_embeddings()
    if os.path.isdir(FAISS_DIR) and os.path.exists(os.path.join(FAISS_DIR, "index.faiss")):
        vs = FAISS.load_local(FAISS_DIR, embeddings, allow_dangerous_deserialization=True)
        return vs
    else:
        # empty vectorstore fallback
        return None


def answer_query(question: str, k:int = 4):
    vs = load_vectorstore()
    llm = get_llm()
    if vs is None:
        return "No knowledge base is available. Try again after the KB is ingested."
    retriever = vs.as_retriever(search_kwargs={"k": k})
    qa = RetrievalQA.from_chain_type(llm=llm, chain_type="stuff", retriever=retriever, chain_type_kwargs={"prompt": PROMPT})
    return qa.run(question)
