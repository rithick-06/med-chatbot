# app/outbreak_detector.py
import os
import hashlib
from datetime import datetime
from app.config import FAISS_DIR, NEWS_SOURCES, NEWS_POLL_HOURS, OLLAMA_HOST
from ingest.loaders import fetch_url_text
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from app.db import SessionLocal, IngestedDocument, OutbreakEvent, init_db
from services.twilio_client import send_whatsapp, send_sms, send_voice_call
import re
import time

# Simple disease keywords & severity heuristics (extend)
DISEASE_KEYWORDS = {
    "dengue": ["dengue"],
    "cholera": ["cholera"],
    "malaria": ["malaria"],
    "covid": ["covid", "coronavirus", "sars-cov-2"],
    "measles": ["measles"],
}

SENTENCE_SPLITTER = RecursiveCharacterTextSplitter(chunk_size=400, chunk_overlap=100)

def _hash_text_source(text: str, source: str):
    return hashlib.sha256((source + text).encode("utf-8")).hexdigest()

def detect_disease_and_severity(text: str):
    text_l = text.lower()
    found = set()
    score = 0
    for disease, kws in DISEASE_KEYWORDS.items():
        for kw in kws:
            if kw in text_l:
                found.add(disease)
                score += 1
    # severity heuristic: counts of words like 'outbreak', 'surge', 'cluster', 'rise', numbers of 'cases'
    severity_score = 0
    severity_score += len(re.findall(r"\boutbreak\b|\bsurge\b|\bcluster\b|\brise\b", text_l))
    matches_cases = re.findall(r"(\d{2,6})\s+cases", text_l)
    if matches_cases:
        severity_score += min(5, len(matches_cases))
    if severity_score >= 3 or score >= 2:
        sev = "High"
    elif severity_score == 2:
        sev = "Moderate"
    elif severity_score == 1:
        sev = "Low"
    else:
        sev = "Informational"
    return list(found) or ["unknown"], sev

def append_to_faiss(chunks, metadatas):
    # load or create with embedding fallback
    from ingest.ingest import get_embeddings
    embeddings = get_embeddings()
    if os.path.isdir(FAISS_DIR) and os.path.exists(os.path.join(FAISS_DIR, "index.faiss")):
        vs = FAISS.load_local(FAISS_DIR, embeddings)
        vs.add_texts(chunks, metadatas=metadatas)
    else:
        vs = FAISS.from_texts(chunks, embedding=embeddings, metadatas=metadatas)
    vs.save_local(FAISS_DIR)

def broadcast_outbreak(event: OutbreakEvent):
    """
    Send outbreak alert to all opted-in users.
    Only send to OptIn.opted_in == True.
    """
    s = SessionLocal()
    try:
        from app.db import OptIn
        users = s.query(OptIn).filter(OptIn.opted_in == True).all()
        if not users:
            print("[INFO] No opted-in users to broadcast to.")
            return
        txt = (
            f"⚠️ Health alert: {event.disease} — {event.severity} in {event.location}.\n"
            f"Details: {event.evidence_url or event.source}\n\n"
            f"{(event.summary or '')[:600]}\n\nReply STOP to unsubscribe."
        )
        for u in users:
            try:
                if u.channel == "whatsapp":
                    send_whatsapp(u.phone, txt)
                elif u.channel == "sms":
                    send_sms(u.phone, txt)
                elif u.channel == "voice":
                    send_voice_call(u.phone, txt)
            except Exception as e:
                print("Broadcast send failed for", u.phone, e)
    finally:
        s.close()


def run_once():
    init_db()
    session = SessionLocal()
    all_chunks = []
    metadatas = []
    for src in NEWS_SOURCES:
        try:
            text = fetch_url_text(src)
        except Exception as e:
            print("fetch error", src, e)
            continue
        # split
        chunks = SENTENCE_SPLITTER.split_text(text)
        for ch in chunks:
            h = _hash_text_source(ch, src)
            exists = session.query(IngestedDocument).filter_by(doc_hash=h).first()
            if exists:
                continue
            # add to ingest table (dedupe)
            doc = IngestedDocument(doc_hash=h, source=src)
            session.add(doc)
            all_chunks.append(ch)
            metadata = {"source": src, "date": datetime.utcnow().isoformat()}
            metadatas.append(metadata)

            # detection per chunk
            diseases, severity = detect_disease_and_severity(ch)
            if severity in ("High", "Moderate"):
                ev = OutbreakEvent(
                    disease=",".join(diseases),
                    location="India",  # can be improved with NER
                    severity=severity,
                    source=src,
                    evidence_url=src,
                    summary=(ch[:800])
                )
                session.add(ev)
                # flush to get id assigned
                session.flush()
                # broadcast immediately for high severity
                try:
                    broadcast_outbreak(ev)
                except Exception as e:
                    print("Broadcast failed:", e)
    session.commit()
    session.close()

    if all_chunks:
        append_to_faiss(all_chunks, metadatas)
        print(f"Appended {len(all_chunks)} chunks to FAISS")
    else:
        print("No new chunks ingested this run.")


if __name__ == "__main__":
    # Scheduler loop (simple)
    while True:
        try:
            print("Starting news ingestion run:", datetime.utcnow().isoformat())
            run_once()
        except Exception as e:
            print("Ingestion error:", e)
        print(f"Sleeping {NEWS_POLL_HOURS} hours...")
        time.sleep(3600 * NEWS_POLL_HOURS)
