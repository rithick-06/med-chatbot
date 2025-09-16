# app/config.py
import os
from pathlib import Path
from dotenv import load_dotenv

env_path = Path(__file__).resolve().parents[1] / ".env"
if env_path.exists():
    load_dotenv(env_path)

# Twilio
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_WHATSAPP_FROM = os.getenv("TWILIO_WHATSAPP_FROM")  # e.g. 'whatsapp:+1415xxxxxxx'
TWILIO_SMS_FROM = os.getenv("TWILIO_SMS_FROM")            # e.g. '+1xxxxxxx'
TWILIO_VOICE_FROM = os.getenv("TWILIO_VOICE_FROM")        # e.g. '+1xxxxxxx'

# Ollama / fallback
OLLAMA_HOST = os.getenv("OLLAMA_HOST")  # e.g. http://host.docker.internal:11434 or http://localhost:11434
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Storage
BASE_DIR = Path(__file__).resolve().parents[1]
FAISS_DIR = os.getenv("FAISS_DIR", str(BASE_DIR / "kb" / "faiss_index"))
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'outbreak.db'}")

# Ingest scheduling
NEWS_POLL_HOURS = int(os.getenv("NEWS_POLL_HOURS", "6"))
NEWS_SOURCES = os.getenv("NEWS_SOURCES", "https://www.mohfw.gov.in/,https://www.who.int/india").split(",")
