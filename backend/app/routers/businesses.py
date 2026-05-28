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
