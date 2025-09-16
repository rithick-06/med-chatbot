from app.db import SessionLocal, OutbreakEvent
from services.whatsapp_client import send_template

def broadcast_outbreaks():
    session = SessionLocal()
    events = session.query(OutbreakEvent).filter(OutbreakEvent.severity.in_(["High", "Critical"])).all()
    for event in events:
        msg = f"⚠️ {event.disease} outbreak detected in {event.location}.\nStay safe. Details: {event.evidence_url}"
        send_template(msg, region=event.location)  # send region-targeted
    session.close()
