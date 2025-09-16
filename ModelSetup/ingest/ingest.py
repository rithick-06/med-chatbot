# ingest/ingest.py
import os
from pathlib import Path
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain.embeddings.base import Embeddings
from app.config import FAISS_DIR
from ingest.loaders import load_local_text
import hashlib
from app.db import SessionLocal, IngestedDocument, init_db
import json

# Embeddings: we will use OllamaEmbeddings if available, else SentenceTransformer fallback
try:
    from langchain.embeddings import OllamaEmbeddings
    def get_embeddings():
        return OllamaEmbeddings()
except Exception:
    from sentence_transformers import SentenceTransformer
    from langchain.embeddings import HuggingFaceInstructEmbeddings
    # fallback wrapper for LangChain: using sentence-transformer
    class SimpleHFEmbedding(Embeddings):
        def __init__(self, model_name="all-MiniLM-L6-v2"):
            self.model = SentenceTransformer(model_name)
            self.dim = self.model.get_sentence_embedding_dimension()
        def embed_documents(self, docs):
            return [list(map(float, vec)) for vec in self.model.encode(docs, convert_to_numpy=True)]
        def embed_query(self, text):
            return list(map(float, self.model.encode([text])[0]))
    def get_embeddings():
        return SimpleHFEmbedding()

def doc_hash(text: str, source: str) -> str:
    h = hashlib.sha256()
    h.update(source.encode("utf-8"))
    h.update(text.encode("utf-8"))
    return h.hexdigest()

def ingest_folder(folder_path: str):
    init_db()
    session = SessionLocal()
    texts = []
    metadatas = []

    splitter = RecursiveCharacterTextSplitter(chunk_size=400, chunk_overlap=50)

    p = Path(folder_path)
    for file in p.glob("*"):
        try:
            txt = load_local_text(str(file))
        except Exception as e:
            print("skip", file, e)
            continue
        chunks = splitter.split_text(txt)
        for c in chunks:
            h = doc_hash(c, str(file))
            exists = session.query(IngestedDocument).filter_by(doc_hash=h).first()
            if exists:
                continue
            texts.append(c)
            metadatas.append({"source": str(file), "date": str(os.path.getmtime(file))})
            session.add(IngestedDocument(doc_hash=h, source=str(file)))
    session.commit()
    session.close()

    if not texts:
        print("No new chunks to ingest.")
        return

    embeddings = get_embeddings()
    # create/load vectorstore
    if os.path.isdir(FAISS_DIR) and os.path.exists(os.path.join(FAISS_DIR, "index.faiss")):
        print("Loading existing FAISS store")
        vs = FAISS.load_local(FAISS_DIR, embeddings)
        vs.add_texts(texts, metadatas=metadatas)
    else:
        print("Creating new FAISS store")
        vs = FAISS.from_texts(texts, embedding=embeddings, metadatas=metadatas)
    vs.save_local(FAISS_DIR)
    print(f"Ingested {len(texts)} chunks to FAISS at {FAISS_DIR}")

if __name__ == "__main__":
    ingest_folder(str(Path(__file__).resolve().parents[1] / "ingest" / "sample_kb"))
