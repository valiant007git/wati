import os
import logging
from anthropic import AsyncAnthropic
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

MAX_HISTORY = 20

anthropic_client = AsyncAnthropic(api_key=os.getenv("ANTHROPIC_API_KEY", ""))

FALLBACK_REPLY = "Sorry, I'm unavailable right now. Please try again later."


def build_system_prompt(business, faqs: list) -> str:
    prompt = business.system_prompt or "You are a helpful assistant."
    if faqs:
        faq_lines = "\n".join(f"Q: {f.question}\nA: {f.answer}" for f in faqs)
        prompt += f"\n\nFrequently Asked Questions:\n{faq_lines}"
    return prompt


async def generate_reply(business, faqs: list, history: list, new_message: str) -> str:
    try:
        system = build_system_prompt(business, faqs)
        messages = [{"role": m.role, "content": m.content} for m in history]
        messages.append({"role": "user", "content": new_message})

        response = await anthropic_client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1024,
            system=system,
            messages=messages,
        )
        return response.content[0].text
    except Exception:
        logger.exception("Claude API call failed")
        return FALLBACK_REPLY
