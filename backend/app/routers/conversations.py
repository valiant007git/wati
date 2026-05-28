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
