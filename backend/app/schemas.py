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
