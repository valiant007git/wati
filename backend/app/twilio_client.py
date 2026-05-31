import os
import logging
import httpx
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


async def send_whatsapp_message(to: str, body: str) -> None:
    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    from_number = os.getenv("TWILIO_PHONE_NUMBER")

    url = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Messages.json"

    async with httpx.AsyncClient() as client:
        response = await client.post(
            url,
            data={
                "From": f"whatsapp:{from_number}",
                "To": f"whatsapp:{to}",
                "Body": body,
            },
            auth=(account_sid, auth_token),
        )
        response.raise_for_status()
