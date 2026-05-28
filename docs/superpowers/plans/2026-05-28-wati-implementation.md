# Wati WhatsApp AI Agent SaaS — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a multi-tenant WhatsApp AI Agent SaaS where business owners configure an agent (system prompt + FAQs) and customers interact with it via WhatsApp through Twilio.

**Architecture:** Monorepo with `backend/` (FastAPI + PostgreSQL + Anthropic) and `frontend/` (Next.js 14). Twilio sends webhook POST requests to `/webhook`; FastAPI looks up the business by phone number, loads conversation history, calls Claude, saves the reply, and sends it back via the Twilio REST API using httpx.

**Tech Stack:** FastAPI, SQLAlchemy 2.0 (async), asyncpg, Alembic, Anthropic SDK, httpx, python-dotenv, Pydantic v2, pytest-asyncio, aiosqlite (tests), Next.js 14 (App Router, TypeScript, Tailwind CSS)

---

## File Map

```
wati/
  docker-compose.yml
  backend/
    requirements.txt
    pytest.ini
    .env.example
    app/
      __init__.py
      main.py             FastAPI app, CORS, lifespan
      database.py         async engine, session factory, Base
      models.py           Business, FAQ, Conversation, Message ORM models
      schemas.py          Pydantic request/response models
      agent.py            generate_reply() — stateless, loads context from args
      twilio_client.py    send_whatsapp_message() via httpx
      routers/
        __init__.py
        businesses.py     CRUD for businesses + FAQs
        conversations.py  GET conversations + messages
        webhook.py        POST /webhook (Twilio inbound)
    alembic/
      env.py
      script.py.mako
    alembic.ini
    tests/
      __init__.py
      conftest.py         test DB engine, async session, AsyncClient fixtures
      test_models.py
      test_businesses.py
      test_conversations.py
      test_agent.py
      test_twilio_client.py
      test_webhook.py
  frontend/
    (scaffolded by create-next-app)
    src/
      lib/api.ts          typed fetch client for backend API
      app/
        page.tsx                                  business list
        businesses/[id]/page.tsx                  agent config
        businesses/[id]/conversations/page.tsx    conversation list
        businesses/[id]/conversations/[convId]/page.tsx  message thread
      components/
        BusinessForm.tsx
        FaqManager.tsx
        ConversationList.tsx
        MessageThread.tsx
    .env.local.example
```

---

## Task 1: Project Scaffolding

**Files:**
- Create: `docker-compose.yml`
- Create: `backend/requirements.txt`
- Create: `backend/pytest.ini`
- Create: `backend/.env.example`
- Create: `backend/app/__init__.py`
- Create: `backend/app/routers/__init__.py`
- Create: `backend/tests/__init__.py`

- [ ] **Step 1: Create root and backend directory structure**

```bash
mkdir -p wati/backend/app/routers
mkdir -p wati/backend/tests
mkdir -p wati/backend/alembic/versions
touch wati/backend/app/__init__.py
touch wati/backend/app/routers/__init__.py
touch wati/backend/tests/__init__.py
```

- [ ] **Step 2: Write `docker-compose.yml`**

```yaml
version: "3.9"
services:
  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: wati
      POSTGRES_PASSWORD: wati
      POSTGRES_DB: wati
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  postgres_data:
```

Save to `wati/docker-compose.yml`.

- [ ] **Step 3: Write `backend/requirements.txt`**

```
fastapi==0.111.0
uvicorn[standard]==0.29.0
sqlalchemy[asyncio]==2.0.30
asyncpg==0.29.0
aiosqlite==0.20.0
alembic==1.13.1
httpx==0.27.0
python-dotenv==1.0.1
anthropic==0.26.0
python-multipart==0.0.9
pydantic==2.7.1
pytest==8.2.1
pytest-asyncio==0.23.7
```

Save to `backend/requirements.txt`.

- [ ] **Step 4: Write `backend/pytest.ini`**

```ini
[pytest]
asyncio_mode = auto
```

Save to `backend/pytest.ini`.

- [ ] **Step 5: Write `backend/.env.example`**

```
DATABASE_URL=postgresql+asyncpg://wati:wati@localhost:5432/wati
ANTHROPIC_API_KEY=sk-ant-...
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_PHONE_NUMBER=+1xxxxxxxxxx
```

Save to `backend/.env.example`.

- [ ] **Step 6: Install dependencies**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Expected: all packages install without error.

- [ ] **Step 7: Start Postgres**

```bash
cd ..  # back to wati/
docker compose up -d
```

Expected: `Container wati-postgres-1  Started`

- [ ] **Step 8: Commit**

```bash
git add docker-compose.yml backend/requirements.txt backend/pytest.ini backend/.env.example backend/app/__init__.py backend/app/routers/__init__.py backend/tests/__init__.py
git commit -m "chore: project scaffolding and dependencies"
```

---

## Task 2: Database Layer

**Files:**
- Create: `backend/app/database.py`
- Create: `backend/alembic.ini`
- Create: `backend/alembic/env.py`
- Create: `backend/alembic/script.py.mako`

- [ ] **Step 1: Write `backend/app/database.py`**

```python
import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./wati.db")

engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_session():
    async with AsyncSessionLocal() as session:
        yield session
```

- [ ] **Step 2: Initialise Alembic**

```bash
cd backend
alembic init alembic
```

Expected: `alembic/` directory and `alembic.ini` created.

- [ ] **Step 3: Update `backend/alembic.ini`**

Find this line in `alembic.ini`:
```
sqlalchemy.url = driver://user:pass@localhost/dbname
```
Replace with:
```
sqlalchemy.url = %(DATABASE_URL)s
```

Also set:
```
[alembic]
script_location = alembic
prepend_sys_path = .
```

- [ ] **Step 4: Update `backend/alembic/env.py`**

Replace the entire file with:

```python
import os
from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from sqlalchemy.ext.asyncio import AsyncEngine
from alembic import context
from dotenv import load_dotenv

load_dotenv()

config = context.config
config.set_main_option("DATABASE_URL", os.getenv("DATABASE_URL", ""))

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

from app.models import Base  # noqa: E402
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = config.get_main_option("DATABASE_URL")
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection):
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    from sqlalchemy.ext.asyncio import create_async_engine

    connectable = create_async_engine(
        config.get_main_option("DATABASE_URL"),
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    import asyncio
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

- [ ] **Step 5: Commit**

```bash
git add backend/app/database.py backend/alembic.ini backend/alembic/env.py backend/alembic/script.py.mako
git commit -m "feat: async database layer and Alembic setup"
```

---

## Task 3: SQLAlchemy Models (TDD)

**Files:**
- Create: `backend/tests/conftest.py`
- Create: `backend/tests/test_models.py`
- Create: `backend/app/models.py`

- [ ] **Step 1: Write `backend/tests/conftest.py`**

```python
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from app.database import Base, get_session

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture
async def db_engine():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(db_engine):
    factory = async_sessionmaker(db_engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        yield session


@pytest_asyncio.fixture
async def client(db_session):
    from app.main import app

    async def override_get_session():
        yield db_session

    app.dependency_overrides[get_session] = override_get_session
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()
```

- [ ] **Step 2: Write failing tests in `backend/tests/test_models.py`**

```python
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
```

- [ ] **Step 3: Run tests — expect failure (models not defined)**

```bash
cd backend
pytest tests/test_models.py -v
```

Expected: `ImportError` or `ModuleNotFoundError` for `app.models`.

- [ ] **Step 4: Write `backend/app/models.py`**

```python
import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Text, ForeignKey, DateTime, Index
from sqlalchemy.orm import relationship, mapped_column, Mapped
from .database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


class Business(Base):
    __tablename__ = "businesses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    twilio_phone_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    system_prompt: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    faqs: Mapped[list["FAQ"]] = relationship(
        "FAQ", back_populates="business", cascade="all, delete-orphan", lazy="selectin"
    )
    conversations: Mapped[list["Conversation"]] = relationship(
        "Conversation", back_populates="business"
    )


class FAQ(Base):
    __tablename__ = "faqs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    business_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False
    )
    question: Mapped[str] = mapped_column(Text, nullable=False)
    answer: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    business: Mapped["Business"] = relationship("Business", back_populates="faqs")


class Conversation(Base):
    __tablename__ = "conversations"
    __table_args__ = (
        Index("ix_conversations_business_customer", "business_id", "customer_phone"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    business_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("businesses.id"), nullable=False
    )
    customer_phone: Mapped[str] = mapped_column(String(50), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    business: Mapped["Business"] = relationship("Business", back_populates="conversations")
    messages: Mapped[list["Message"]] = relationship(
        "Message", back_populates="conversation", cascade="all, delete-orphan"
    )


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (
        Index("ix_messages_conversation_created", "conversation_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    conversation_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False
    )
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    conversation: Mapped["Conversation"] = relationship("Conversation", back_populates="messages")
```

- [ ] **Step 5: Run tests — expect all pass**

```bash
pytest tests/test_models.py -v
```

Expected:
```
tests/test_models.py::test_business_persists PASSED
tests/test_models.py::test_faq_belongs_to_business PASSED
tests/test_models.py::test_conversation_and_messages PASSED
tests/test_models.py::test_deleting_business_cascades_faqs PASSED
4 passed
```

- [ ] **Step 6: Commit**

```bash
git add backend/app/models.py backend/tests/conftest.py backend/tests/test_models.py
git commit -m "feat: SQLAlchemy models and test infrastructure"
```

---

## Task 4: Pydantic Schemas

**Files:**
- Create: `backend/app/schemas.py`

- [ ] **Step 1: Write `backend/app/schemas.py`**

```python
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


# ── Business ──────────────────────────────────────────────────────────────────

class BusinessCreate(BaseModel):
    name: str
    twilio_phone_number: str
    system_prompt: Optional[str] = None


class BusinessUpdate(BaseModel):
    name: Optional[str] = None
    system_prompt: Optional[str] = None


class FAQResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    business_id: str
    question: str
    answer: str
    created_at: datetime


class BusinessResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    twilio_phone_number: str
    system_prompt: Optional[str]
    created_at: datetime


class BusinessWithFAQsResponse(BusinessResponse):
    faqs: list[FAQResponse] = []


# ── FAQ ───────────────────────────────────────────────────────────────────────

class FAQCreate(BaseModel):
    question: str
    answer: str


class FAQUpdate(BaseModel):
    question: Optional[str] = None
    answer: Optional[str] = None


# ── Conversation ──────────────────────────────────────────────────────────────

class ConversationSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    customer_phone: str
    created_at: datetime
    updated_at: datetime
    last_message_preview: Optional[str] = None


# ── Message ───────────────────────────────────────────────────────────────────

class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    role: str
    content: str
    created_at: datetime
```

- [ ] **Step 2: Commit**

```bash
git add backend/app/schemas.py
git commit -m "feat: Pydantic v2 schemas"
```

---

## Task 5: FastAPI App Skeleton + Health Check (TDD)

**Files:**
- Create: `backend/app/main.py`
- Create: `backend/tests/test_health.py`

- [ ] **Step 1: Write failing test in `backend/tests/test_health.py`**

```python
async def test_health(client):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
```

- [ ] **Step 2: Run test — expect failure**

```bash
pytest tests/test_health.py -v
```

Expected: `ImportError` (main.py doesn't exist yet).

- [ ] **Step 3: Write `backend/app/main.py`**

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .database import engine, Base


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(title="Wati API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    return {"status": "ok"}
```

- [ ] **Step 4: Run test — expect pass**

```bash
pytest tests/test_health.py -v
```

Expected: `test_health.py::test_health PASSED`

- [ ] **Step 5: Commit**

```bash
git add backend/app/main.py backend/tests/test_health.py
git commit -m "feat: FastAPI app skeleton with health endpoint"
```

---

## Task 6: Business CRUD Router (TDD)

**Files:**
- Create: `backend/tests/test_businesses.py`
- Create: `backend/app/routers/businesses.py`
- Modify: `backend/app/main.py` (add router)

- [ ] **Step 1: Write failing tests in `backend/tests/test_businesses.py`**

```python
import pytest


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
```

- [ ] **Step 2: Run tests — expect failure (router not wired)**

```bash
pytest tests/test_businesses.py -v
```

Expected: `404` responses (routes not registered yet).

- [ ] **Step 3: Write `backend/app/routers/businesses.py`**

```python
import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from ..database import get_session
from ..models import Business, FAQ
from ..schemas import (
    BusinessCreate, BusinessUpdate, BusinessResponse,
    BusinessWithFAQsResponse, FAQCreate, FAQUpdate, FAQResponse,
)

router = APIRouter(prefix="/api")


@router.get("/businesses", response_model=list[BusinessResponse])
async def list_businesses(session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(Business).order_by(Business.created_at.desc()))
    return result.scalars().all()


@router.post("/businesses", response_model=BusinessResponse, status_code=201)
async def create_business(body: BusinessCreate, session: AsyncSession = Depends(get_session)):
    business = Business(**body.model_dump())
    session.add(business)
    await session.commit()
    await session.refresh(business)
    return business


@router.get("/businesses/{business_id}", response_model=BusinessWithFAQsResponse)
async def get_business(business_id: str, session: AsyncSession = Depends(get_session)):
    result = await session.execute(
        select(Business)
        .options(selectinload(Business.faqs))
        .where(Business.id == business_id)
    )
    business = result.scalar_one_or_none()
    if not business:
        raise HTTPException(status_code=404, detail="Business not found")
    return business


@router.put("/businesses/{business_id}", response_model=BusinessResponse)
async def update_business(
    business_id: str,
    body: BusinessUpdate,
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(select(Business).where(Business.id == business_id))
    business = result.scalar_one_or_none()
    if not business:
        raise HTTPException(status_code=404, detail="Business not found")
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(business, key, value)
    await session.commit()
    await session.refresh(business)
    return business


@router.delete("/businesses/{business_id}", status_code=204)
async def delete_business(business_id: str, session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(Business).where(Business.id == business_id))
    business = result.scalar_one_or_none()
    if not business:
        raise HTTPException(status_code=404, detail="Business not found")
    await session.delete(business)
    await session.commit()


@router.post("/businesses/{business_id}/faqs", response_model=FAQResponse, status_code=201)
async def create_faq(
    business_id: str,
    body: FAQCreate,
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(select(Business).where(Business.id == business_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Business not found")
    faq = FAQ(business_id=business_id, **body.model_dump())
    session.add(faq)
    await session.commit()
    await session.refresh(faq)
    return faq


@router.put("/faqs/{faq_id}", response_model=FAQResponse)
async def update_faq(
    faq_id: str,
    body: FAQUpdate,
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(select(FAQ).where(FAQ.id == faq_id))
    faq = result.scalar_one_or_none()
    if not faq:
        raise HTTPException(status_code=404, detail="FAQ not found")
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(faq, key, value)
    await session.commit()
    await session.refresh(faq)
    return faq


@router.delete("/faqs/{faq_id}", status_code=204)
async def delete_faq(faq_id: str, session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(FAQ).where(FAQ.id == faq_id))
    faq = result.scalar_one_or_none()
    if not faq:
        raise HTTPException(status_code=404, detail="FAQ not found")
    await session.delete(faq)
    await session.commit()
```

- [ ] **Step 4: Register router in `backend/app/main.py`**

Add after the existing imports and before the `@app.get("/health")` line:

```python
from .routers import businesses

# add inside the file, after middleware setup:
app.include_router(businesses.router)
```

The full updated `main.py`:

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .database import engine, Base
from .routers import businesses


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(title="Wati API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(businesses.router)


@app.get("/health")
async def health():
    return {"status": "ok"}
```

- [ ] **Step 5: Run tests — expect all pass**

```bash
pytest tests/test_businesses.py -v
```

Expected: 8 tests pass.

- [ ] **Step 6: Commit**

```bash
git add backend/app/routers/businesses.py backend/app/main.py backend/tests/test_businesses.py
git commit -m "feat: business and FAQ CRUD endpoints"
```

---

## Task 7: Conversations Router (TDD)

**Files:**
- Create: `backend/tests/test_conversations.py`
- Create: `backend/app/routers/conversations.py`
- Modify: `backend/app/main.py` (add router)

- [ ] **Step 1: Write failing tests in `backend/tests/test_conversations.py`**

```python
async def _create_business(client, phone: str):
    r = await client.post("/api/businesses", json={"name": "Biz", "twilio_phone_number": phone})
    return r.json()["id"]


async def test_list_conversations_empty(client):
    biz_id = await _create_business(client, "+15550010001")
    r = await client.get(f"/api/businesses/{biz_id}/conversations")
    assert r.status_code == 200
    assert r.json() == []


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
```

- [ ] **Step 2: Run tests — expect failure**

```bash
pytest tests/test_conversations.py -v
```

Expected: `404` responses (routes not registered).

- [ ] **Step 3: Write `backend/app/routers/conversations.py`**

```python
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from ..database import get_session
from ..models import Conversation, Message
from ..schemas import ConversationSummaryResponse, MessageResponse

router = APIRouter(prefix="/api")


@router.get("/businesses/{business_id}/conversations", response_model=list[ConversationSummaryResponse])
async def list_conversations(
    business_id: str,
    page: int = 1,
    page_size: int = 20,
    session: AsyncSession = Depends(get_session),
):
    offset = (page - 1) * page_size
    result = await session.execute(
        select(Conversation)
        .where(Conversation.business_id == business_id)
        .order_by(Conversation.updated_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    convs = result.scalars().all()

    out = []
    for conv in convs:
        last_result = await session.execute(
            select(Message.content)
            .where(Message.conversation_id == conv.id)
            .order_by(Message.created_at.desc())
            .limit(1)
        )
        last_content = last_result.scalar_one_or_none()
        preview = last_content[:100] if last_content else None
        out.append(
            ConversationSummaryResponse(
                id=conv.id,
                customer_phone=conv.customer_phone,
                created_at=conv.created_at,
                updated_at=conv.updated_at,
                last_message_preview=preview,
            )
        )
    return out


@router.get("/conversations/{conversation_id}/messages", response_model=list[MessageResponse])
async def get_messages(conversation_id: str, session: AsyncSession = Depends(get_session)):
    result = await session.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc())
    )
    return result.scalars().all()
```

- [ ] **Step 4: Add conversations router to `backend/app/main.py`**

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .database import engine, Base
from .routers import businesses, conversations


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(title="Wati API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(businesses.router)
app.include_router(conversations.router)


@app.get("/health")
async def health():
    return {"status": "ok"}
```

- [ ] **Step 5: Run tests — expect all pass**

```bash
pytest tests/test_conversations.py -v
```

Expected: 3 tests pass.

- [ ] **Step 6: Commit**

```bash
git add backend/app/routers/conversations.py backend/app/main.py backend/tests/test_conversations.py
git commit -m "feat: conversations and messages read endpoints"
```

---

## Task 8: Agent Logic (TDD)

**Files:**
- Create: `backend/tests/test_agent.py`
- Create: `backend/app/agent.py`

- [ ] **Step 1: Write failing tests in `backend/tests/test_agent.py`**

```python
from unittest.mock import AsyncMock, MagicMock, patch
from app.agent import generate_reply, build_system_prompt
from app.models import Business, FAQ, Message


def _make_business(prompt: str = "You help customers.") -> Business:
    b = Business.__new__(Business)
    b.system_prompt = prompt
    return b


def _make_faq(q: str, a: str) -> FAQ:
    f = FAQ.__new__(FAQ)
    f.question = q
    f.answer = a
    return f


def _make_message(role: str, content: str) -> Message:
    m = Message.__new__(Message)
    m.role = role
    m.content = content
    return m


def test_build_system_prompt_no_faqs():
    b = _make_business("You are Acme assistant.")
    result = build_system_prompt(b, [])
    assert result == "You are Acme assistant."


def test_build_system_prompt_with_faqs():
    b = _make_business("You are Acme assistant.")
    faqs = [_make_faq("Hours?", "9-5"), _make_faq("Location?", "Main St")]
    result = build_system_prompt(b, faqs)
    assert "Frequently Asked Questions" in result
    assert "Q: Hours?\nA: 9-5" in result
    assert "Q: Location?\nA: Main St" in result


def test_build_system_prompt_no_system_prompt():
    b = _make_business(None)
    result = build_system_prompt(b, [])
    assert result == "You are a helpful assistant."


async def test_generate_reply_calls_claude():
    b = _make_business("You help.")
    history = [_make_message("user", "Hello"), _make_message("assistant", "Hi!")]
    new_message = "What are your hours?"

    mock_response = MagicMock()
    mock_response.content = [MagicMock(text="We are open 9-5.")]

    with patch("app.agent.anthropic_client") as mock_client:
        mock_client.messages.create = AsyncMock(return_value=mock_response)
        reply = await generate_reply(b, [], history, new_message)

    assert reply == "We are open 9-5."
    mock_client.messages.create.assert_called_once()
    call_kwargs = mock_client.messages.create.call_args.kwargs
    assert call_kwargs["model"] == "claude-sonnet-4-6"
    assert call_kwargs["messages"][-1] == {"role": "user", "content": "What are your hours?"}
    assert len(call_kwargs["messages"]) == 3  # 2 history + 1 new


async def test_generate_reply_returns_fallback_on_error():
    b = _make_business("You help.")

    with patch("app.agent.anthropic_client") as mock_client:
        mock_client.messages.create = AsyncMock(side_effect=Exception("API down"))
        reply = await generate_reply(b, [], [], "Hello?")

    assert reply == "Sorry, I'm unavailable right now. Please try again later."
```

- [ ] **Step 2: Run tests — expect failure**

```bash
pytest tests/test_agent.py -v
```

Expected: `ImportError` (agent.py not yet created).

- [ ] **Step 3: Write `backend/app/agent.py`**

```python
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
```

- [ ] **Step 4: Run tests — expect all pass**

```bash
pytest tests/test_agent.py -v
```

Expected: 5 tests pass.

- [ ] **Step 5: Commit**

```bash
git add backend/app/agent.py backend/tests/test_agent.py
git commit -m "feat: stateless AI agent with Claude API"
```

---

## Task 9: Twilio Client (TDD)

**Files:**
- Create: `backend/tests/test_twilio_client.py`
- Create: `backend/app/twilio_client.py`

- [ ] **Step 1: Write failing tests in `backend/tests/test_twilio_client.py`**

```python
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


async def test_send_whatsapp_message_calls_twilio():
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()

    mock_client = AsyncMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.post = AsyncMock(return_value=mock_response)

    with patch("app.twilio_client.httpx.AsyncClient", return_value=mock_client):
        with patch.dict("os.environ", {
            "TWILIO_ACCOUNT_SID": "ACtest123",
            "TWILIO_AUTH_TOKEN": "authtoken",
            "TWILIO_PHONE_NUMBER": "+15550000000",
        }):
            from app.twilio_client import send_whatsapp_message
            await send_whatsapp_message("+15551234567", "Hello!")

    mock_client.post.assert_called_once()
    call_args = mock_client.post.call_args
    assert "Messages.json" in call_args.args[0]
    data = call_args.kwargs["data"]
    assert data["To"] == "whatsapp:+15551234567"
    assert data["From"] == "whatsapp:+15550000000"
    assert data["Body"] == "Hello!"


async def test_send_whatsapp_message_raises_on_http_error():
    from httpx import HTTPStatusError, Request, Response

    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock(
        side_effect=HTTPStatusError("error", request=MagicMock(), response=MagicMock())
    )

    mock_client = AsyncMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.post = AsyncMock(return_value=mock_response)

    with patch("app.twilio_client.httpx.AsyncClient", return_value=mock_client):
        with patch.dict("os.environ", {
            "TWILIO_ACCOUNT_SID": "ACtest",
            "TWILIO_AUTH_TOKEN": "token",
            "TWILIO_PHONE_NUMBER": "+10000000000",
        }):
            from app.twilio_client import send_whatsapp_message
            with pytest.raises(Exception):
                await send_whatsapp_message("+15551234567", "Hi")
```

- [ ] **Step 2: Run tests — expect failure**

```bash
pytest tests/test_twilio_client.py -v
```

Expected: `ImportError` (module doesn't exist).

- [ ] **Step 3: Write `backend/app/twilio_client.py`**

```python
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
```

- [ ] **Step 4: Run tests — expect all pass**

```bash
pytest tests/test_twilio_client.py -v
```

Expected: 2 tests pass.

- [ ] **Step 5: Commit**

```bash
git add backend/app/twilio_client.py backend/tests/test_twilio_client.py
git commit -m "feat: async Twilio REST client"
```

---

## Task 10: Webhook Router (TDD)

**Files:**
- Create: `backend/tests/test_webhook.py`
- Create: `backend/app/routers/webhook.py`
- Modify: `backend/app/main.py` (add router)

- [ ] **Step 1: Write failing tests in `backend/tests/test_webhook.py`**

```python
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
    from httpx import HTTPStatusError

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
```

- [ ] **Step 2: Run tests — expect failure**

```bash
pytest tests/test_webhook.py -v
```

Expected: `ImportError` or 404 (webhook not registered).

- [ ] **Step 3: Write `backend/app/routers/webhook.py`**

```python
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

    # Find or create conversation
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

    # Load history before saving new message
    history_result = await session.execute(
        select(Message)
        .where(Message.conversation_id == conversation.id)
        .order_by(Message.created_at.desc())
        .limit(MAX_HISTORY)
    )
    history = list(reversed(history_result.scalars().all()))

    # Save inbound message
    user_msg = Message(conversation_id=conversation.id, role="user", content=Body)
    session.add(user_msg)

    # Generate reply
    reply_text = await generate_reply(business, business.faqs, history, Body)

    # Save outbound message
    assistant_msg = Message(conversation_id=conversation.id, role="assistant", content=reply_text)
    session.add(assistant_msg)

    # Update conversation timestamp
    conversation.updated_at = datetime.utcnow()

    await session.commit()

    # Send reply via Twilio (after DB commit; log errors but don't fail)
    try:
        await send_whatsapp_message(from_number, reply_text)
    except Exception:
        logger.exception("Failed to send Twilio reply to %s", from_number)

    return Response(content=TWIML_EMPTY, media_type="application/xml")
```

- [ ] **Step 4: Register webhook router in `backend/app/main.py`**

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .database import engine, Base
from .routers import businesses, conversations, webhook


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(title="Wati API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(businesses.router)
app.include_router(conversations.router)
app.include_router(webhook.router)


@app.get("/health")
async def health():
    return {"status": "ok"}
```

- [ ] **Step 5: Run all backend tests**

```bash
pytest -v
```

Expected: all tests pass (no failures). Count: ~20 tests.

- [ ] **Step 6: Commit**

```bash
git add backend/app/routers/webhook.py backend/app/main.py backend/tests/test_webhook.py
git commit -m "feat: Twilio webhook endpoint with AI agent integration"
```

---

## Task 11: Alembic Migration + Smoke-Test Backend

**Files:**
- Create: `backend/alembic/versions/001_initial.py` (generated)

- [ ] **Step 1: Copy `.env.example` to `.env`**

```bash
cd backend
cp .env.example .env
```

Edit `.env` and set real values (the Docker Postgres):
```
DATABASE_URL=postgresql+asyncpg://wati:wati@localhost:5432/wati
```
(Leave the other keys as placeholders for now — not needed for migration.)

- [ ] **Step 2: Generate the initial migration**

```bash
alembic revision --autogenerate -m "initial schema"
```

Expected: a new file created in `alembic/versions/` like `001_initial_schema.py`.

- [ ] **Step 3: Apply the migration**

```bash
alembic upgrade head
```

Expected:
```
INFO  [alembic.runtime.migration] Running upgrade  -> <rev>, initial schema
```

- [ ] **Step 4: Smoke-test the running server**

```bash
uvicorn app.main:app --reload --port 8000
```

In a second terminal:
```bash
curl http://localhost:8000/health
```
Expected: `{"status":"ok"}`

```bash
curl -X POST http://localhost:8000/api/businesses \
  -H "Content-Type: application/json" \
  -d '{"name":"Test","twilio_phone_number":"+15550000001"}'
```
Expected: JSON with an `id` field.

- [ ] **Step 5: Commit migration**

```bash
git add backend/alembic/versions/
git commit -m "chore: initial Alembic migration"
```

---

## Task 12: Next.js Project Setup + API Client

**Files:**
- Scaffold: `frontend/` via `create-next-app`
- Create: `frontend/src/lib/api.ts`
- Create: `frontend/.env.local.example`

- [ ] **Step 1: Scaffold the Next.js project**

From the `wati/` root:
```bash
npx create-next-app@latest frontend \
  --typescript \
  --app \
  --tailwind \
  --src-dir \
  --import-alias "@/*" \
  --no-eslint \
  --no-git
```

When prompted: accept all defaults.

- [ ] **Step 2: Create `frontend/.env.local.example`**

```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

Copy to `.env.local`:
```bash
cp frontend/.env.local.example frontend/.env.local
```

- [ ] **Step 3: Write `frontend/src/lib/api.ts`**

```typescript
const BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface Business {
  id: string;
  name: string;
  twilio_phone_number: string;
  system_prompt: string | null;
  created_at: string;
}

export interface FAQ {
  id: string;
  business_id: string;
  question: string;
  answer: string;
  created_at: string;
}

export interface BusinessWithFAQs extends Business {
  faqs: FAQ[];
}

export interface Conversation {
  id: string;
  customer_phone: string;
  created_at: string;
  updated_at: string;
  last_message_preview: string | null;
}

export interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  created_at: string;
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json", ...options?.headers },
    ...options,
  });
  if (!res.ok) {
    const body = await res.text().catch(() => "");
    throw new Error(`API ${res.status}: ${body}`);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export const getBusinesses = () =>
  request<Business[]>("/api/businesses");

export const getBusiness = (id: string) =>
  request<BusinessWithFAQs>(`/api/businesses/${id}`);

export const createBusiness = (data: {
  name: string;
  twilio_phone_number: string;
  system_prompt?: string;
}) => request<Business>("/api/businesses", { method: "POST", body: JSON.stringify(data) });

export const updateBusiness = (
  id: string,
  data: { name?: string; system_prompt?: string }
) =>
  request<Business>(`/api/businesses/${id}`, {
    method: "PUT",
    body: JSON.stringify(data),
  });

export const deleteBusiness = (id: string) =>
  request<void>(`/api/businesses/${id}`, { method: "DELETE" });

export const createFAQ = (businessId: string, data: { question: string; answer: string }) =>
  request<FAQ>(`/api/businesses/${businessId}/faqs`, {
    method: "POST",
    body: JSON.stringify(data),
  });

export const updateFAQ = (
  faqId: string,
  data: { question?: string; answer?: string }
) =>
  request<FAQ>(`/api/faqs/${faqId}`, { method: "PUT", body: JSON.stringify(data) });

export const deleteFAQ = (faqId: string) =>
  request<void>(`/api/faqs/${faqId}`, { method: "DELETE" });

export const getConversations = (businessId: string, page = 1) =>
  request<Conversation[]>(`/api/businesses/${businessId}/conversations?page=${page}`);

export const getMessages = (conversationId: string) =>
  request<Message[]>(`/api/conversations/${conversationId}/messages`);
```

- [ ] **Step 4: Verify the app builds**

```bash
cd frontend
npm run build
```

Expected: Build completes without TypeScript errors.

- [ ] **Step 5: Commit**

```bash
cd ..
git add frontend/
git commit -m "feat: Next.js app scaffold with typed API client"
```

---

## Task 13: Business List Page + BusinessForm Component

**Files:**
- Modify: `frontend/src/app/page.tsx`
- Create: `frontend/src/components/BusinessForm.tsx`

- [ ] **Step 1: Write `frontend/src/components/BusinessForm.tsx`**

```tsx
"use client";
import { useState } from "react";
import { createBusiness, Business } from "@/lib/api";

interface Props {
  onCreated: (b: Business) => void;
  onCancel: () => void;
}

export default function BusinessForm({ onCreated, onCancel }: Props) {
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [prompt, setPrompt] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const business = await createBusiness({
        name,
        twilio_phone_number: phone,
        system_prompt: prompt || undefined,
      });
      onCreated(business);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create business");
    } finally {
      setLoading(false);
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="border rounded-lg p-6 mb-6 bg-white shadow-sm space-y-4"
    >
      <h2 className="text-lg font-semibold">New Business</h2>
      {error && <p className="text-red-600 text-sm">{error}</p>}
      <div>
        <label className="block text-sm font-medium mb-1">Business Name</label>
        <input
          className="w-full border rounded px-3 py-2 text-sm"
          value={name}
          onChange={(e) => setName(e.target.value)}
          required
          placeholder="Acme Store"
        />
      </div>
      <div>
        <label className="block text-sm font-medium mb-1">
          Twilio WhatsApp Number
        </label>
        <input
          className="w-full border rounded px-3 py-2 text-sm"
          value={phone}
          onChange={(e) => setPhone(e.target.value)}
          required
          placeholder="+15551234567"
        />
      </div>
      <div>
        <label className="block text-sm font-medium mb-1">
          System Prompt (optional)
        </label>
        <textarea
          className="w-full border rounded px-3 py-2 text-sm"
          rows={3}
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          placeholder="You are a helpful assistant for Acme Store…"
        />
      </div>
      <div className="flex gap-3">
        <button
          type="submit"
          disabled={loading}
          className="bg-blue-600 text-white px-4 py-2 rounded text-sm disabled:opacity-50"
        >
          {loading ? "Creating…" : "Create Business"}
        </button>
        <button
          type="button"
          onClick={onCancel}
          className="border px-4 py-2 rounded text-sm"
        >
          Cancel
        </button>
      </div>
    </form>
  );
}
```

- [ ] **Step 2: Rewrite `frontend/src/app/page.tsx`**

```tsx
"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { getBusinesses, deleteBusiness, Business } from "@/lib/api";
import BusinessForm from "@/components/BusinessForm";

export default function HomePage() {
  const [businesses, setBusinesses] = useState<Business[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getBusinesses()
      .then(setBusinesses)
      .finally(() => setLoading(false));
  }, []);

  async function handleDelete(id: string) {
    if (!confirm("Delete this business and all its data?")) return;
    await deleteBusiness(id);
    setBusinesses((prev) => prev.filter((b) => b.id !== id));
  }

  return (
    <main className="max-w-3xl mx-auto p-8">
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-2xl font-bold">Wati — AI WhatsApp Agents</h1>
        <button
          onClick={() => setShowForm(true)}
          className="bg-blue-600 text-white px-4 py-2 rounded text-sm"
        >
          + New Business
        </button>
      </div>

      {showForm && (
        <BusinessForm
          onCreated={(b) => {
            setBusinesses((prev) => [b, ...prev]);
            setShowForm(false);
          }}
          onCancel={() => setShowForm(false)}
        />
      )}

      {loading ? (
        <p className="text-gray-500">Loading…</p>
      ) : businesses.length === 0 ? (
        <p className="text-gray-500">
          No businesses yet. Create one to get started.
        </p>
      ) : (
        <div className="space-y-3">
          {businesses.map((b) => (
            <div
              key={b.id}
              className="border rounded-lg p-4 flex justify-between items-center bg-white"
            >
              <div>
                <p className="font-semibold">{b.name}</p>
                <p className="text-sm text-gray-500">{b.twilio_phone_number}</p>
              </div>
              <div className="flex gap-3 items-center">
                <Link
                  href={`/businesses/${b.id}/conversations`}
                  className="text-sm text-gray-600 hover:underline"
                >
                  Conversations
                </Link>
                <Link
                  href={`/businesses/${b.id}`}
                  className="text-sm text-blue-600 hover:underline"
                >
                  Configure →
                </Link>
                <button
                  onClick={() => handleDelete(b.id)}
                  className="text-sm text-red-500 hover:underline"
                >
                  Delete
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </main>
  );
}
```

- [ ] **Step 3: Start dev server and verify the page loads**

```bash
# Terminal 1: backend
cd backend && uvicorn app.main:app --reload --port 8000

# Terminal 2: frontend
cd frontend && npm run dev
```

Open `http://localhost:3000` — you should see the business list page with a "+ New Business" button. Create a business and verify it appears in the list.

- [ ] **Step 4: Commit**

```bash
git add frontend/src/app/page.tsx frontend/src/components/BusinessForm.tsx
git commit -m "feat: business list page with create and delete"
```

---

## Task 14: Agent Config Page + FAQ Manager

**Files:**
- Create: `frontend/src/app/businesses/[id]/page.tsx`
- Create: `frontend/src/components/FaqManager.tsx`

- [ ] **Step 1: Write `frontend/src/components/FaqManager.tsx`**

```tsx
"use client";
import { useState } from "react";
import { FAQ, createFAQ, updateFAQ, deleteFAQ } from "@/lib/api";

interface Props {
  businessId: string;
  initialFaqs: FAQ[];
}

export default function FaqManager({ businessId, initialFaqs }: Props) {
  const [faqs, setFaqs] = useState<FAQ[]>(initialFaqs);
  const [newQ, setNewQ] = useState("");
  const [newA, setNewA] = useState("");
  const [editId, setEditId] = useState<string | null>(null);
  const [editQ, setEditQ] = useState("");
  const [editA, setEditA] = useState("");

  async function handleAdd(e: React.FormEvent) {
    e.preventDefault();
    if (!newQ.trim() || !newA.trim()) return;
    const faq = await createFAQ(businessId, { question: newQ, answer: newA });
    setFaqs((prev) => [...prev, faq]);
    setNewQ("");
    setNewA("");
  }

  function startEdit(faq: FAQ) {
    setEditId(faq.id);
    setEditQ(faq.question);
    setEditA(faq.answer);
  }

  async function handleSaveEdit(faqId: string) {
    const updated = await updateFAQ(faqId, { question: editQ, answer: editA });
    setFaqs((prev) => prev.map((f) => (f.id === faqId ? updated : f)));
    setEditId(null);
  }

  async function handleDelete(faqId: string) {
    if (!confirm("Delete this FAQ?")) return;
    await deleteFAQ(faqId);
    setFaqs((prev) => prev.filter((f) => f.id !== faqId));
  }

  return (
    <div className="space-y-4">
      <h2 className="text-lg font-semibold">FAQ Pairs</h2>

      {faqs.map((faq) =>
        editId === faq.id ? (
          <div key={faq.id} className="border rounded p-3 space-y-2 bg-yellow-50">
            <input
              className="w-full border rounded px-2 py-1 text-sm"
              value={editQ}
              onChange={(e) => setEditQ(e.target.value)}
            />
            <textarea
              className="w-full border rounded px-2 py-1 text-sm"
              rows={2}
              value={editA}
              onChange={(e) => setEditA(e.target.value)}
            />
            <div className="flex gap-2">
              <button
                onClick={() => handleSaveEdit(faq.id)}
                className="bg-green-600 text-white px-3 py-1 rounded text-sm"
              >
                Save
              </button>
              <button
                onClick={() => setEditId(null)}
                className="border px-3 py-1 rounded text-sm"
              >
                Cancel
              </button>
            </div>
          </div>
        ) : (
          <div
            key={faq.id}
            className="border rounded p-3 flex justify-between items-start bg-white"
          >
            <div className="text-sm space-y-1">
              <p className="font-medium">Q: {faq.question}</p>
              <p className="text-gray-600">A: {faq.answer}</p>
            </div>
            <div className="flex gap-2 ml-4 shrink-0">
              <button
                onClick={() => startEdit(faq)}
                className="text-blue-600 text-sm hover:underline"
              >
                Edit
              </button>
              <button
                onClick={() => handleDelete(faq.id)}
                className="text-red-500 text-sm hover:underline"
              >
                Delete
              </button>
            </div>
          </div>
        )
      )}

      <form onSubmit={handleAdd} className="border rounded p-4 space-y-3 bg-gray-50">
        <p className="text-sm font-medium">Add FAQ</p>
        <input
          className="w-full border rounded px-3 py-2 text-sm"
          placeholder="Question"
          value={newQ}
          onChange={(e) => setNewQ(e.target.value)}
        />
        <textarea
          className="w-full border rounded px-3 py-2 text-sm"
          rows={2}
          placeholder="Answer"
          value={newA}
          onChange={(e) => setNewA(e.target.value)}
        />
        <button
          type="submit"
          className="bg-blue-600 text-white px-4 py-2 rounded text-sm"
        >
          Add FAQ
        </button>
      </form>
    </div>
  );
}
```

- [ ] **Step 2: Write `frontend/src/app/businesses/[id]/page.tsx`**

First create the directory:
```bash
mkdir -p frontend/src/app/businesses/\[id\]
```

```tsx
"use client";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { getBusiness, updateBusiness, BusinessWithFAQs } from "@/lib/api";
import FaqManager from "@/components/FaqManager";

export default function BusinessConfigPage() {
  const { id } = useParams<{ id: string }>();
  const [business, setBusiness] = useState<BusinessWithFAQs | null>(null);
  const [prompt, setPrompt] = useState("");
  const [name, setName] = useState("");
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    getBusiness(id).then((b) => {
      setBusiness(b);
      setName(b.name);
      setPrompt(b.system_prompt ?? "");
    });
  }, [id]);

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    if (!business) return;
    setSaving(true);
    const updated = await updateBusiness(id, { name, system_prompt: prompt });
    setBusiness((prev) => prev ? { ...prev, ...updated } : prev);
    setSaving(false);
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  }

  if (!business) return <p className="p-8 text-gray-500">Loading…</p>;

  return (
    <main className="max-w-3xl mx-auto p-8 space-y-8">
      <div className="flex items-center gap-4">
        <Link href="/" className="text-blue-600 hover:underline text-sm">
          ← All Businesses
        </Link>
        <Link
          href={`/businesses/${id}/conversations`}
          className="text-sm text-gray-600 hover:underline ml-auto"
        >
          View Conversations →
        </Link>
      </div>

      <div>
        <h1 className="text-2xl font-bold">{business.name}</h1>
        <p className="text-sm text-gray-500">{business.twilio_phone_number}</p>
      </div>

      <form onSubmit={handleSave} className="space-y-4">
        <h2 className="text-lg font-semibold">Agent Configuration</h2>
        <div>
          <label className="block text-sm font-medium mb-1">Business Name</label>
          <input
            className="w-full border rounded px-3 py-2 text-sm"
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
        </div>
        <div>
          <label className="block text-sm font-medium mb-1">System Prompt</label>
          <textarea
            className="w-full border rounded px-3 py-2 text-sm"
            rows={6}
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder="Describe who the agent is and how it should behave…"
          />
        </div>
        <div className="flex items-center gap-3">
          <button
            type="submit"
            disabled={saving}
            className="bg-blue-600 text-white px-4 py-2 rounded text-sm disabled:opacity-50"
          >
            {saving ? "Saving…" : "Save Changes"}
          </button>
          {saved && <span className="text-green-600 text-sm">Saved!</span>}
        </div>
      </form>

      <FaqManager businessId={id} initialFaqs={business.faqs} />
    </main>
  );
}
```

- [ ] **Step 3: Verify in browser**

With both servers running, navigate to a business config page (`/businesses/<id>`). Verify:
- System prompt and name load correctly
- Saving changes works (shows "Saved!")
- FAQs can be added, edited, and deleted

- [ ] **Step 4: Commit**

```bash
git add frontend/src/app/businesses/ frontend/src/components/FaqManager.tsx
git commit -m "feat: agent config page with system prompt and FAQ manager"
```

---

## Task 15: Conversations Pages

**Files:**
- Create: `frontend/src/components/ConversationList.tsx`
- Create: `frontend/src/components/MessageThread.tsx`
- Create: `frontend/src/app/businesses/[id]/conversations/page.tsx`
- Create: `frontend/src/app/businesses/[id]/conversations/[convId]/page.tsx`

- [ ] **Step 1: Create directory structure**

```bash
mkdir -p "frontend/src/app/businesses/[id]/conversations/[convId]"
```

- [ ] **Step 2: Write `frontend/src/components/ConversationList.tsx`**

```tsx
"use client";
import Link from "next/link";
import { Conversation } from "@/lib/api";

interface Props {
  conversations: Conversation[];
  businessId: string;
}

function formatDate(iso: string) {
  return new Date(iso).toLocaleString();
}

export default function ConversationList({ conversations, businessId }: Props) {
  if (conversations.length === 0) {
    return <p className="text-gray-500">No conversations yet.</p>;
  }

  return (
    <div className="space-y-3">
      {conversations.map((conv) => (
        <Link
          key={conv.id}
          href={`/businesses/${businessId}/conversations/${conv.id}`}
          className="block border rounded-lg p-4 bg-white hover:border-blue-400 transition"
        >
          <div className="flex justify-between items-start">
            <p className="font-medium text-sm">{conv.customer_phone}</p>
            <p className="text-xs text-gray-400">{formatDate(conv.updated_at)}</p>
          </div>
          {conv.last_message_preview && (
            <p className="text-sm text-gray-500 mt-1 truncate">
              {conv.last_message_preview}
            </p>
          )}
        </Link>
      ))}
    </div>
  );
}
```

- [ ] **Step 3: Write `frontend/src/components/MessageThread.tsx`**

```tsx
"use client";
import { Message } from "@/lib/api";

interface Props {
  messages: Message[];
}

function formatTime(iso: string) {
  return new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

export default function MessageThread({ messages }: Props) {
  if (messages.length === 0) {
    return <p className="text-gray-500">No messages.</p>;
  }

  return (
    <div className="space-y-3">
      {messages.map((msg) => (
        <div
          key={msg.id}
          className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
        >
          <div
            className={`max-w-[70%] rounded-2xl px-4 py-2 text-sm ${
              msg.role === "user"
                ? "bg-blue-600 text-white rounded-br-sm"
                : "bg-gray-100 text-gray-900 rounded-bl-sm"
            }`}
          >
            <p className="whitespace-pre-wrap">{msg.content}</p>
            <p
              className={`text-xs mt-1 ${
                msg.role === "user" ? "text-blue-200" : "text-gray-400"
              } text-right`}
            >
              {formatTime(msg.created_at)}
            </p>
          </div>
        </div>
      ))}
    </div>
  );
}
```

- [ ] **Step 4: Write `frontend/src/app/businesses/[id]/conversations/page.tsx`**

```tsx
"use client";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { getConversations, Conversation } from "@/lib/api";
import ConversationList from "@/components/ConversationList";

export default function ConversationsPage() {
  const { id } = useParams<{ id: string }>();
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getConversations(id)
      .then(setConversations)
      .finally(() => setLoading(false));
  }, [id]);

  return (
    <main className="max-w-3xl mx-auto p-8 space-y-6">
      <div className="flex items-center gap-4">
        <Link href={`/businesses/${id}`} className="text-blue-600 hover:underline text-sm">
          ← Agent Config
        </Link>
        <Link href="/" className="text-gray-500 hover:underline text-sm">
          All Businesses
        </Link>
      </div>

      <h1 className="text-2xl font-bold">Conversations</h1>

      {loading ? (
        <p className="text-gray-500">Loading…</p>
      ) : (
        <ConversationList conversations={conversations} businessId={id} />
      )}
    </main>
  );
}
```

- [ ] **Step 5: Write `frontend/src/app/businesses/[id]/conversations/[convId]/page.tsx`**

```tsx
"use client";
import { useEffect, useState, useRef } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { getMessages, Message } from "@/lib/api";
import MessageThread from "@/components/MessageThread";

export default function ConversationDetailPage() {
  const { id, convId } = useParams<{ id: string; convId: string }>();
  const [messages, setMessages] = useState<Message[]>([]);
  const [loading, setLoading] = useState(true);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    getMessages(convId)
      .then(setMessages)
      .finally(() => setLoading(false));
  }, [convId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  return (
    <main className="max-w-2xl mx-auto p-8 flex flex-col h-screen">
      <div className="flex items-center gap-4 mb-6">
        <Link
          href={`/businesses/${id}/conversations`}
          className="text-blue-600 hover:underline text-sm"
        >
          ← Conversations
        </Link>
      </div>

      <h1 className="text-xl font-bold mb-4">Conversation</h1>

      <div className="flex-1 overflow-y-auto space-y-3 pb-4">
        {loading ? (
          <p className="text-gray-500">Loading…</p>
        ) : (
          <MessageThread messages={messages} />
        )}
        <div ref={bottomRef} />
      </div>
    </main>
  );
}
```

- [ ] **Step 6: Verify in browser**

Navigate to a business's conversations page. If a webhook message has been processed, click into a conversation and verify the chat thread renders with user messages on the right (blue) and assistant messages on the left (gray).

To test the full flow end-to-end, use ngrok to expose localhost:8000, configure the Twilio WhatsApp sandbox to point to `https://<ngrok-url>/webhook`, and send a WhatsApp message.

- [ ] **Step 7: Run final build check**

```bash
cd frontend && npm run build
```

Expected: No TypeScript or build errors.

- [ ] **Step 8: Commit**

```bash
git add frontend/src/app/businesses/ frontend/src/components/ConversationList.tsx frontend/src/components/MessageThread.tsx
git commit -m "feat: conversation list and message thread pages"
```

---

## Final Smoke Test

- [ ] Run all backend tests: `cd backend && pytest -v` — all pass
- [ ] Run frontend build: `cd frontend && npm run build` — no errors
- [ ] Start both servers and walk through the full flow:
  1. Create a business at `http://localhost:3000`
  2. Configure its system prompt and add 2 FAQ pairs
  3. POST to `http://localhost:8000/webhook` with sample Twilio form data to verify the webhook processes a message and saves it to the DB
  4. View the conversation at `/businesses/<id>/conversations/<convId>`
