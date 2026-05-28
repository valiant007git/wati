import pytest
from app.models import Business, FAQ, Conversation, Message


async def test_business_persists(db_session):
    b = Business(name="Acme Store", twilio_phone_number="+15551234567")
    db_session.add(b)
    await db_session.flush()
    assert b.id is not None
    assert len(b.id) == 36
    assert b.system_prompt is None
    assert b.created_at is not None


async def test_faq_belongs_to_business(db_session):
    b = Business(name="Bakery", twilio_phone_number="+15559876543")
    db_session.add(b)
    await db_session.flush()

    faq = FAQ(business_id=b.id, question="What are your hours?", answer="9-5 Mon-Fri")
    db_session.add(faq)
    await db_session.flush()
    assert faq.id is not None
    assert faq.business_id == b.id


async def test_conversation_and_messages(db_session):
    b = Business(name="Shop", twilio_phone_number="+15550001111")
    db_session.add(b)
    await db_session.flush()

    conv = Conversation(business_id=b.id, customer_phone="+15552223333")
    db_session.add(conv)
    await db_session.flush()

    msg = Message(conversation_id=conv.id, role="user", content="Hello!")
    db_session.add(msg)
    await db_session.flush()
    assert msg.id is not None
    assert msg.role == "user"


async def test_deleting_business_cascades_faqs(db_session):
    from sqlalchemy import select

    b = Business(name="Temp", twilio_phone_number="+15554445555")
    db_session.add(b)
    await db_session.flush()
    faq = FAQ(business_id=b.id, question="Q", answer="A")
    db_session.add(faq)
    await db_session.flush()

    await db_session.delete(b)
    await db_session.commit()

    result = await db_session.execute(select(FAQ).where(FAQ.business_id == b.id))
    assert result.scalar_one_or_none() is None
