import pytest
import app.models  # noqa: F401 — ensures SQLAlchemy models register with Base.metadata


async def test_list_businesses_empty(client):
    r = await client.get("/api/businesses")
    assert r.status_code == 200
    assert r.json() == []


async def test_create_business(client):
    r = await client.post("/api/businesses", json={
        "name": "Acme Store",
        "twilio_phone_number": "+15551234567",
        "system_prompt": "You are a helpful agent for Acme Store.",
    })
    assert r.status_code == 201
    data = r.json()
    assert data["name"] == "Acme Store"
    assert data["twilio_phone_number"] == "+15551234567"
    assert "id" in data


async def test_get_business_with_faqs(client):
    create_r = await client.post("/api/businesses", json={
        "name": "Bakery", "twilio_phone_number": "+15559876543"
    })
    business_id = create_r.json()["id"]

    await client.post(f"/api/businesses/{business_id}/faqs", json={
        "question": "What are your hours?", "answer": "9-5 Mon-Fri"
    })

    r = await client.get(f"/api/businesses/{business_id}")
    assert r.status_code == 200
    data = r.json()
    assert data["id"] == business_id
    assert len(data["faqs"]) == 1
    assert data["faqs"][0]["question"] == "What are your hours?"


async def test_update_business(client):
    create_r = await client.post("/api/businesses", json={
        "name": "Old Name", "twilio_phone_number": "+15550001111"
    })
    business_id = create_r.json()["id"]

    r = await client.put(f"/api/businesses/{business_id}", json={"name": "New Name"})
    assert r.status_code == 200
    assert r.json()["name"] == "New Name"


async def test_delete_business(client):
    create_r = await client.post("/api/businesses", json={
        "name": "TempBiz", "twilio_phone_number": "+15553334444"
    })
    business_id = create_r.json()["id"]

    r = await client.delete(f"/api/businesses/{business_id}")
    assert r.status_code == 204

    r = await client.get(f"/api/businesses/{business_id}")
    assert r.status_code == 404


async def test_get_nonexistent_business(client):
    r = await client.get("/api/businesses/00000000-0000-0000-0000-000000000000")
    assert r.status_code == 404


async def test_create_faq(client):
    create_r = await client.post("/api/businesses", json={
        "name": "Shop", "twilio_phone_number": "+15556667777"
    })
    business_id = create_r.json()["id"]

    r = await client.post(f"/api/businesses/{business_id}/faqs", json={
        "question": "Do you deliver?", "answer": "Yes, within 10km."
    })
    assert r.status_code == 201
    assert r.json()["question"] == "Do you deliver?"


async def test_update_faq(client):
    create_r = await client.post("/api/businesses", json={
        "name": "Cafe", "twilio_phone_number": "+15558889999"
    })
    business_id = create_r.json()["id"]
    faq_r = await client.post(f"/api/businesses/{business_id}/faqs", json={
        "question": "Old Q", "answer": "Old A"
    })
    faq_id = faq_r.json()["id"]

    r = await client.put(f"/api/faqs/{faq_id}", json={"answer": "New A"})
    assert r.status_code == 200
    assert r.json()["answer"] == "New A"


async def test_delete_faq(client):
    create_r = await client.post("/api/businesses", json={
        "name": "Deli", "twilio_phone_number": "+15550002222"
    })
    business_id = create_r.json()["id"]
    faq_r = await client.post(f"/api/businesses/{business_id}/faqs", json={
        "question": "Q", "answer": "A"
    })
    faq_id = faq_r.json()["id"]

    r = await client.delete(f"/api/faqs/{faq_id}")
    assert r.status_code == 204
