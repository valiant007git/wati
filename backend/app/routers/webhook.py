import logging
from datetime import datetime
from fastapi import APIRouter, Depends, Form
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from ..database import get_session
from ..models import Business, Conversation, Message
from ..agent import generate_reply, MAX_HISTORY
from ..twilio_client import send_whatsapp_message

router = APIRouter()
logger = logging.getLogger(__name__)

TWIML_EMPTY = '<?xml version="1.0" encoding="UTF-8"?><Response></Response>'


@router.post("/webhook")
async def webhook(
    From: str = Form(...),
    To: str = Form(...),
    Body: str = Form(...),
    session: AsyncSession = Depends(get_session),
):
    to_number = To.replace("whatsapp:", "")
    from_number = From.replace("whatsapp:", "")

    result = await session.execute(
        select(Business)
        .options(selectinload(Business.faqs))
        .where(Business.twilio_phone_number == to_number)
    )
    business = result.scalar_one_or_none()

    if not business:
        logger.warning("Webhook received for unknown number %s", to_number)
        return Response(content=TWIML_EMPTY, media_type="application/xml")

    conv_result = await session.execute(
        select(Conversation).where(
            Conversation.business_id == business.id,
            Conversation.customer_phone == from_number,
        )
    )
    conversation = conv_result.scalar_one_or_none()
    if not conversation:
        conversation = Conversation(business_id=business.id, customer_phone=from_number)
        session.add(conversation)
        await session.flush()

    history_result = await session.execute(
        select(Message)
        .where(Message.conversation_id == conversation.id)
        .order_by(Message.created_at.desc())
        .limit(MAX_HISTORY)
    )
    history = list(reversed(history_result.scalars().all()))

    user_msg = Message(conversation_id=conversation.id, role="user", content=Body)
    session.add(user_msg)

    reply_text = await generate_reply(business, business.faqs, history, Body)

    assistant_msg = Message(conversation_id=conversation.id, role="assistant", content=reply_text)
    session.add(assistant_msg)

    conversation.updated_at = datetime.utcnow()

    await session.commit()

    try:
        await send_whatsapp_message(from_number, reply_text)
    except Exception:
        logger.exception("Failed to send Twilio reply to %s", from_number)

    return Response(content=TWIML_EMPTY, media_type="application/xml")
