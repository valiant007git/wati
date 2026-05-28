# Wati — WhatsApp AI Agent SaaS Design

**Date:** 2026-05-28  
**Status:** Approved

---

## Overview

Wati is a multi-tenant SaaS that lets business owners connect a WhatsApp number to an AI agent powered by Claude. Each business configures a system prompt and FAQ pairs; when a customer texts the WhatsApp number, the agent replies using that context plus the conversation history loaded from the database.

---

## Stack

| Layer | Technology |
|---|---|
| Backend | FastAPI (Python, async) |
| AI | Anthropic Claude API (`claude-sonnet-4-6`) |
| Database | PostgreSQL + SQLAlchemy (async) + Alembic |
| WhatsApp | Twilio Programmable Messaging |
| Frontend | Next.js 14 (App Router, TypeScript) |
| HTTP client | httpx (async, for Twilio REST API calls) |
| Env vars | python-dotenv |
| Validation | Pydantic v2 |

---

## Architecture

Monorepo. Two runtime processes: `uvicorn` on `:8000` and `next dev` on `:3000`. PostgreSQL runs in Docker locally.

```
wati/
  backend/
    app/
      main.py             app factory, CORS, lifespan
      database.py         async engine, session, Base
      models.py           SQLAlchemy ORM models
      schemas.py          Pydantic request/response models
      agent.py            stateless AI agent function
      twilio_client.py    httpx wrapper for Twilio REST API
      routers/
        webhook.py        POST /webhook  (Twilio inbound)
        businesses.py     CRUD for businesses + FAQs
        conversations.py  GET conversations + messages
    alembic/              DB migrations
    requirements.txt
    .env.example
  frontend/
    src/
      app/
        page.tsx
        businesses/[id]/page.tsx
        businesses/[id]/conversations/page.tsx
        businesses/[id]/conversations/[convId]/page.tsx
      components/
        BusinessForm.tsx
        FaqManager.tsx
        ConversationList.tsx
        MessageThread.tsx
      lib/api.ts
    .env.local.example
  docker-compose.yml
```

---

## Multi-Tenancy Model

Each business registers their own Twilio WhatsApp number. The webhook identifies the business by matching the Twilio `To` field against `businesses.twilio_phone_number`. No shared numbers.

---

## Database Schema

### `businesses`
| column | type | constraints |
|---|---|---|
| id | UUID | PK |
| name | varchar | not null |
| twilio_phone_number | varchar | unique, not null |
| system_prompt | text | nullable |
| created_at | timestamp | default now() |

### `faqs`
| column | type | constraints |
|---|---|---|
| id | UUID | PK |
| business_id | UUID | FK → businesses, cascade delete |
| question | text | not null |
| answer | text | not null |
| created_at | timestamp | default now() |

### `conversations`
| column | type | constraints |
|---|---|---|
| id | UUID | PK |
| business_id | UUID | FK → businesses |
| customer_phone | varchar | not null |
| created_at | timestamp | default now() |
| updated_at | timestamp | updated on each new message |

### `messages`
| column | type | constraints |
|---|---|---|
| id | UUID | PK |
| conversation_id | UUID | FK → conversations, cascade delete |
| role | enum `user`/`assistant` | not null |
| content | text | not null |
| created_at | timestamp | default now(), ordering key |

**Indexes:** `businesses(twilio_phone_number)`, `conversations(business_id, customer_phone)`, `messages(conversation_id, created_at)`.

---

## Webhook Flow

```
Twilio → POST /webhook (form: From, To, Body)
  1. Parse + validate form data (Pydantic)
  2. Look up business by To phone number → log warning + return 200 empty TwiML if not found (avoids Twilio retries)
  3. Find or create conversation by (business_id, customer_phone=From)
  4. Insert inbound message  (role='user',      content=Body)
  5. Load last 20 messages from conversation (ordered by created_at)
  6. Call agent(business, history, new_message) → reply_text
  7. Insert outbound message (role='assistant', content=reply_text)
  8. Send reply via Twilio REST API using httpx (async)
  9. Return TwiML <Response/> (empty — reply already sent via API)
```

Steps 3–7 run inside a single async DB session. The httpx call fires after the DB writes commit.

---

## Agent Logic

**`agent.py` — `generate_reply(business, history, new_message) -> str`**

Stateless pure function. No global state, no caching. Always reloads context from arguments.

```
system_prompt = business.system_prompt
             + "\n\nFrequently Asked Questions:\n"
             + "\n".join(f"Q: {faq.question}\nA: {faq.answer}" for faq in business.faqs)

messages = [{"role": m.role, "content": m.content} for m in history]  # last 20
messages.append({"role": "user", "content": new_message})

→ Claude API (claude-sonnet-4-6, max_tokens=1024)
→ return response.content[0].text
```

History window: last **20 messages** (constant `MAX_HISTORY = 20` in `agent.py`).

---

## Dashboard REST API

All dashboard routes carry the `/api` prefix. Webhook does not.

```
POST   /webhook                              Twilio inbound (no /api prefix)

GET    /api/businesses                       list all
POST   /api/businesses                       create
GET    /api/businesses/{id}                  get one (includes FAQs)
PUT    /api/businesses/{id}                  update name / system_prompt
DELETE /api/businesses/{id}

POST   /api/businesses/{id}/faqs             create FAQ pair
PUT    /api/faqs/{faq_id}                    update Q or A
DELETE /api/faqs/{faq_id}

GET    /api/businesses/{id}/conversations    list (newest first, paginated)
GET    /api/conversations/{conv_id}/messages full thread
```

---

## Frontend Pages

| Route | Purpose |
|---|---|
| `/` | List all businesses; "New Business" button |
| `/businesses/[id]` | Edit system prompt + manage FAQ pairs inline |
| `/businesses/[id]/conversations` | Paginated conversation list (phone, preview, timestamp) |
| `/businesses/[id]/conversations/[convId]` | Read-only chat thread (user right, assistant left) |

`lib/api.ts` exports typed async functions (`getBusinesses`, `updateBusiness`, `createFaq`, etc.) that all target `NEXT_PUBLIC_API_URL`. No auth headers in this build.

---

## Error Handling

- Unknown `To` number → log warning, return `200 <Response/>` (empty TwiML). Returning non-200 causes Twilio to retry.
- Claude API error → catch, log, return a fallback message ("Sorry, I'm unavailable right now.") so the customer gets a response.
- Twilio send failure → log the error; the outbound message row is still written to DB (so it's not lost).
- DB connection failure → FastAPI 500; Twilio will retry the webhook.

---

## Environment Variables

### Backend (`.env.example`)
```
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/wati
ANTHROPIC_API_KEY=sk-ant-...
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_PHONE_NUMBER=+1xxxxxxxxxx
```

### Frontend (`.env.local.example`)
```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

---

## Not In Scope (This Build)

- Authentication / authorization
- Twilio signature verification
- Message streaming (SSE)
- Proactive / outbound messaging
- File upload knowledge base
- Rate limiting
- Deployment configuration
