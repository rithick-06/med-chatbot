# app/db.py
from sqlalchemy import Column, Integer, String, DateTime, Float, Boolean, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine
from datetime import datetime
import os
from app.config import DATABASE_URL

# Setup
connect_args = {}  
   
if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, connect_args=connect_args, echo=False)
SessionLocal = sessionmaker(bind=engine)

Base = declarative_base()

class OutbreakEvent(Base):
    __tablename__ = "outbreaks"
    id = Column(Integer, primary_key=True, index=True)
    disease = Column(String, index=True)
    location = Column(String, index=True)
    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)
    severity = Column(String, nullable=True)  # e.g. Low/Moderate/High/Critical
    source = Column(String)
    timestamp = Column(DateTime, default=datetime.utcnow)
    evidence_url = Column(String, nullable=True)
    summary = Column(Text, nullable=True)

class OptIn(Base):
    __tablename__ = "optins"
    id = Column(Integer, primary_key=True, index=True)
    phone = Column(String, unique=True, index=True)   # E.164 or whatsapp:+<num>
    channel = Column(String, default="whatsapp")       # whatsapp / sms / voice
    region = Column(String, nullable=True)             # user region
    opted_in = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class IngestedDocument(Base):
    __tablename__ = "ingested_docs"
    id = Column(Integer, primary_key=True, index=True)
    doc_hash = Column(String, unique=True, index=True)
    source = Column(String)
    date_ingested = Column(DateTime, default=datetime.utcnow)

def init_db():
    Base.metadata.create_all(bind=engine)

if __name__ == "__main__":
    init_db()
    print("DB initialized:", DATABASE_URL)
