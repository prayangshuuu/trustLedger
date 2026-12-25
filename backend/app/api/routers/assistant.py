"""Generative AI endpoints for borrowers and staff."""

from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import select

from app.api.deps import CurrentUserId, DbSession
from app.api.routers.stats import overview
from app.db.models import AuditLog, DecisionRecord, User
from app.llm.client import AIUnavailableError, ai_available
from app.portal_auth import Staff, require, visible_application
from app.services.ai_assist import (
    AssistantReply,
    CaseBrief,
    ChatTurn,
    PortfolioInsights,
    answer_borrower,
    case_brief,
    portfolio_insights,
)
from app.services.reports import fairness_report

router = APIRouter(tags=["AI Assistant"])


class ChatRequest(BaseModel):
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=600)]
    history: list[ChatTurn] = Field(default_factory=list, max_length=12)
    lang: Literal["bn", "en"] = "bn"


def _need_ai() -> None:
    if not ai_available():
        raise HTTPException(503, "The AI service is not available right now")


@router.post("/assistant/chat", response_model=AssistantReply, summary="Ask about your assessment")
def chat(payload: ChatRequest, user_id: CurrentUserId, db: DbSession) -> AssistantReply:
    """Answers use only the signed-in borrower's assessment and the cited knowledge base."""
    if db.get(User, user_id) is None:
        raise HTTPException(404, "Borrower not found")
    _need_ai()
    try:
        return answer_borrower(db, user_id, payload.message, payload.history, payload.lang)
    except AIUnavailableError as e:
        raise HTTPException(503, "The assistant could not answer. Try again.") from e


@router.post(
    "/portal/staff/ai/applications/{id}/brief",
    response_model=CaseBrief,
    summary="AI brief for a case reviewer",
)
def application_brief(id: str, actor: Staff, db: DbSession) -> CaseBrief:
    require(actor, "applications:review")
    visible_application(db, actor, id)
    username = actor.username
    decision = db.scalars(
        select(DecisionRecord)
        .where(DecisionRecord.application_id == id)
        .order_by(DecisionRecord.created_at.desc())
    ).first()
    if decision is None:
        raise HTTPException(404, "This application has no decision to summarise")
    _need_ai()
    applicant = decision.user_id
    try:
        brief = case_brief(db, decision)
    except AIUnavailableError as e:
        raise HTTPException(503, "The brief could not be generated. Try again.") from e
    db.add(
        AuditLog(
            event="ai_brief_generated",
            entity_type="application",
            entity_id=id,
            user_id=applicant,
            details={"actor": username},
        )
    )
    db.commit()
    return brief


@router.post(
    "/portal/staff/ai/insights",
    response_model=PortfolioInsights,
    summary="AI reading of the portfolio numbers",
)
def insights(actor: Staff, db: DbSession) -> PortfolioInsights:
    require(actor, "reports:read")
    numbers = overview(db)
    if not numbers["decisions"]:
        raise HTTPException(409, "There are no decisions to analyse yet")
    groups = fairness_report(db).by_group
    db.rollback()
    _need_ai()
    try:
        return portfolio_insights(numbers, dict(groups))
    except AIUnavailableError as e:
        raise HTTPException(503, "Insights could not be generated. Try again.") from e
