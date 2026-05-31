from unittest.mock import AsyncMock, patch
from app.models import Business, Conversation, Message
from sqlalchemy import select


async def _seed_business(db_session, phone: str = "+15551234567") -> Business:
    b = Business(name="Test Biz", twilio_phone_number=phone)
    db_session.add(b)
    await db_session.flush()
    return b


async def test_webhook_unknown_number_returns_empty_twiml(client):
    r = await client.post("/webhook", data={
        "From": "whatsapp:+15550000001",
        "To": "whatsapp:+19999999999",
        "Body": "Hello",
    })
    assert r.status_code == 200
    assert "<Response" in r.text
    assert r.headers["content-type"].startswith("application/xml")


async def test_webhook_creates_conversation_and_messages(db_session, client):
    b = await _seed_business(db_session)
    await db_session.commit()

    with patch("app.routers.webhook.generate_reply", new=AsyncMock(return_value="Hi there!")):
        with patch("app.routers.webhook.send_whatsapp_message", new=AsyncMock()):
            r = await client.post("/webhook", data={
                "From": "whatsapp:+15552223333",
                "To": f"whatsapp:{b.twilio_phone_number}",
                "Body": "Hello!",
            })

    assert r.status_code == 200

    result = await db_session.execute(
        select(Conversation).where(
            Conversation.business_id == b.id,
            Conversation.customer_phone == "+15552223333",
        )
    )
    conv = result.scalar_one_or_none()
    assert conv is not None

    msg_result = await db_session.execute(
        select(Message).where(Message.conversation_id == conv.id).order_by(Message.created_at)
    )
    msgs = msg_result.scalars().all()
    assert len(msgs) == 2
    assert msgs[0].role == "user"
    assert msgs[0].content == "Hello!"
    assert msgs[1].role == "assistant"
    assert msgs[1].content == "Hi there!"


async def test_webhook_reuses_existing_conversation(db_session, client):
    b = await _seed_business(db_session, phone="+15554445555")
    await db_session.commit()

    with patch("app.routers.webhook.generate_reply", new=AsyncMock(return_value="Reply 1")):
        with patch("app.routers.webhook.send_whatsapp_message", new=AsyncMock()):
            await client.post("/webhook", data={
                "From": "whatsapp:+15556667777",
                "To": f"whatsapp:{b.twilio_phone_number}",
                "Body": "First message",
            })

    with patch("app.routers.webhook.generate_reply", new=AsyncMock(return_value="Reply 2")):
        with patch("app.routers.webhook.send_whatsapp_message", new=AsyncMock()):
            await client.post("/webhook", data={
                "From": "whatsapp:+15556667777",
                "To": f"whatsapp:{b.twilio_phone_number}",
                "Body": "Second message",
            })

    result = await db_session.execute(
        select(Conversation).where(Conversation.business_id == b.id)
    )
    convs = result.scalars().all()
    assert len(convs) == 1

    msg_result = await db_session.execute(
        select(Message).where(Message.conversation_id == convs[0].id)
    )
    msgs = msg_result.scalars().all()
    assert len(msgs) == 4


async def test_webhook_twilio_failure_still_saves_messages(db_session, client):
    b = await _seed_business(db_session, phone="+15558889999")
    await db_session.commit()

    with patch("app.routers.webhook.generate_reply", new=AsyncMock(return_value="A reply")):
        with patch("app.routers.webhook.send_whatsapp_message",
                   new=AsyncMock(side_effect=Exception("Twilio down"))):
            r = await client.post("/webhook", data={
                "From": "whatsapp:+15550001111",
                "To": f"whatsapp:{b.twilio_phone_number}",
                "Body": "Test",
            })

    assert r.status_code == 200
    result = await db_session.execute(
        select(Message).join(Conversation).where(Conversation.business_id == b.id)
    )
    msgs = result.scalars().all()
    assert len(msgs) == 2
