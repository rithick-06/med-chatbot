# services/twilio_client.py
from twilio.rest import Client
from app.config import TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_WHATSAPP_FROM, TWILIO_SMS_FROM, TWILIO_VOICE_FROM

client = None
if TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN:
    client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
else:
    raise RuntimeError("Twilio credentials not set in environment variables")

def send_whatsapp(to_number:str, body:str):
    """
    to_number should be in format 'whatsapp:+919876543210'
    TWILIO_WHATSAPP_FROM should be 'whatsapp:+1XXXX'
    """
    return client.messages.create(
        from_=TWILIO_WHATSAPP_FROM,
        to=to_number,
        body=body
    )

def send_sms(to_number:str, body:str):
    return client.messages.create(
        from_=TWILIO_SMS_FROM,
        to=to_number,
        body=body
    )

def send_voice_call(to_number:str, say_text:str):
    """
    Initiates an outbound voice call and reads `say_text`.
    """
    twiml = f"<Response><Say voice='alice'>{say_text}</Say></Response>"
    return client.calls.create(
        twiml=twiml,
        to=to_number,
        from_=TWILIO_VOICE_FROM
    )
