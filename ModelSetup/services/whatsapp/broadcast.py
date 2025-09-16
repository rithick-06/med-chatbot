import os
from twilio.rest import Client
from dotenv import load_dotenv

load_dotenv()

# Twilio credentials
ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
FROM_NUMBER = os.getenv("TWILIO_WHATSAPP_NUMBER")

client = Client(ACCOUNT_SID, AUTH_TOKEN)


def send_whatsapp_broadcast(users, message):
    """
    users: list of phone numbers in format "+919876543210"
    message: string to broadcast
    """
    for user in users:
        try:
            msg = client.messages.create(
                from_=FROM_NUMBER,
                to=f"whatsapp:{user}",
                body=message
            )
            print(f"✅ Sent to {user}: SID={msg.sid}")
        except Exception as e:
            print(f"⚠️ Error sending to {user}: {e}")


# --- Example usage ---
if __name__ == "__main__":
    subscribers = ["+919876543210", "+919812345678"]  # opt-in users
    alert_msg = (
        "⚠️ Dengue outbreak detected in Chennai.\n"
        "Prevention tips:\n"
        "- Remove standing water\n"
        "- Use mosquito nets\n"
        "- Wear protective clothing\n"
        "Disclaimer: I am not a doctor. Consult a healthcare professional if unwell."
    )
    send_whatsapp_broadcast(subscribers, alert_msg)
