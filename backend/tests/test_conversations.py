async def _create_business(client, phone: str):
    r = await client.post("/api/businesses", json={"name": "Biz", "twilio_phone_number": phone})
    return r.json()["id"]


async def test_list_conversations_empty(client):
    biz_id = await _create_business(client, "+15550010001")
    r = await client.get(f"/api/businesses/{biz_id}/conversations")
    assert r.status_code == 200
    assert r.json() == []


async def test_list_conversations_bad_business_id(client):
    r = await client.get("/api/businesses/00000000-0000-0000-0000-000000000000/conversations")
    assert r.status_code == 404


async def test_list_conversations_with_data(db_session, client):
    from app.models import Conversation, Message

    biz_id = await _create_business(client, "+15550010002")

    conv = Conversation(business_id=biz_id, customer_phone="+15551112222")
    db_session.add(conv)
    await db_session.flush()

    msg = Message(conversation_id=conv.id, role="user", content="Hello there!")
    db_session.add(msg)
    await db_session.commit()

    r = await client.get(f"/api/businesses/{biz_id}/conversations")
    assert r.status_code == 200
    data = r.json()
    assert len(data) == 1
    assert data[0]["customer_phone"] == "+15551112222"
    assert data[0]["last_message_preview"] == "Hello there!"


async def test_get_messages(db_session, client):
    from app.models import Conversation, Message

    biz_id = await _create_business(client, "+15550010003")

    conv = Conversation(business_id=biz_id, customer_phone="+15553334444")
    db_session.add(conv)
    await db_session.flush()

    for role, content in [("user", "Hi"), ("assistant", "Hello!"), ("user", "Bye")]:
        msg = Message(conversation_id=conv.id, role=role, content=content)
        db_session.add(msg)
    await db_session.commit()

    r = await client.get(f"/api/conversations/{conv.id}/messages")
    assert r.status_code == 200
    msgs = r.json()
    assert len(msgs) == 3
    assert msgs[0]["role"] == "user"
    assert msgs[0]["content"] == "Hi"
    assert msgs[2]["content"] == "Bye"


async def test_get_messages_not_found(client):
    r = await client.get("/api/conversations/00000000-0000-0000-0000-000000000000/messages")
    assert r.status_code == 404
