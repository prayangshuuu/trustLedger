"""Scoring pipeline and explanation endpoints."""

from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.api.deps import ApiKeyAuth, DbSession, authorize_user_access, verify_api_key
from app.core.decision import score_applicant
from app.core.features import AllFeaturesMissingError
from app.core.validation import (
    InsufficientDataError,
    ValidationFailureError,
    validate_features_before_scoring,
)
from app.db.models import AuditLog, DecisionRecord, FeatureSnapshot, User
from app.parsers.business import SELF_DECLARED_FLAG, apply_declared_income
from app.parsers.ocr import get_active_ocr_backend
from app.portal_auth import AuthHeader, KeyHeader
from app.privacy.consent import ConsentMissingError, has_consent
from app.schemas.score import ExplainResponse, ReasonItem, ScoreRequest, ScoreResponse
from app.services.decisions import fairness_check, persist_decision

router = APIRouter(tags=["Scoring & Decisions"])


@router.post(
    "/score",
    response_model=ScoreResponse,
    summary="Score Applicant (Features or User ID)",
)
def score(payload: ScoreRequest, db: DbSession, _api_key: ApiKeyAuth = None) -> ScoreResponse:
    """Generate a fair, explainable credit decision for an applicant.

    Evaluates either raw features or the user's latest stored feature snapshot.
    Enforces active data consent before running scoring.
    """
    user: User | None = None
    features_dict: dict[str, Any] | None = payload.features
    demographic_group = payload.group
    self_declared = False

    # 1. Resolve user and enforce consent if user_id is provided
    if payload.user_id:
        user = db.scalars(select(User).where(User.id == payload.user_id)).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Applicant user '{payload.user_id}' not found",
            )

        # Check required consent (sms or bhorsha)
        has_sms = has_consent(db, user.id, "sms")
        has_bhorsha = has_consent(db, user.id, "bhorsha")
        if not (has_sms or has_bhorsha):
            raise ConsentMissingError(
                f"Applicant '{user.id}' lacks active consent for required scoring sources (sms or bhorsha)."
            )

        if not features_dict:
            latest_snap = db.scalars(
                select(FeatureSnapshot)
                .where(FeatureSnapshot.user_id == user.id)
                .order_by(FeatureSnapshot.created_at.desc())
            ).first()
            if not latest_snap:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"No feature snapshot available for user '{user.id}'. Please provide features directly.",
                )
            features_dict = latest_snap.features
            insights = dict(latest_snap.insights or {})
            if "wallet_inflow_bdt" in insights:
                if not has_consent(db, user.id, "farm"):
                    insights["farm"] = None
                features_dict = apply_declared_income(features_dict, insights, payload.amount_bdt)
                self_declared = bool(insights[SELF_DECLARED_FLAG])

        if not demographic_group:
            demographic_group = f"{user.gender}_{user.region}"

    if features_dict is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Feature vector is required either in request body or via stored snapshot.",
        )

    if not demographic_group:
        demographic_group = "F_urban"

    # 2. Run core validation and scoring pipeline
    if not features_dict or all(v is None for v in features_dict.values()):
        raise AllFeaturesMissingError(
            "All features are missing. At least one feature must be provided to score an applicant."
        )

    try:
        val_res = validate_features_before_scoring(features_dict, enforce_sufficiency=False)
        validated_features = val_res.features
        decision_result = score_applicant(validated_features, group=demographic_group)
        decision_result.data_quality = val_res.data_quality.model_dump()
        decision_result.feature_hash = val_res.feature_hash
    except AllFeaturesMissingError:
        raise
    except (InsufficientDataError, ValidationFailureError) as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e

    # 3. Fairness sign-off, then persist decision with a full audit entry
    fairness = fairness_check(decision_result, demographic_group, validated_features)
    extra_audit = {
        "feature_hash": val_res.feature_hash,
        "data_quality": val_res.data_quality.model_dump(),
    }
    decision_record = persist_decision(
        db,
        decision_result,
        features=validated_features,
        user=user,
        amount_bdt=payload.amount_bdt or 15000.0,
        fairness=fairness,
        # khata and farm income must be checked by a person, on this route too
        status="needs_review" if self_declared and fairness.ok else None,
        extra_audit=extra_audit,
    )
    db.commit()

    reasons_items = [
        ReasonItem(
            feature=r.feature,
            label=r.label,
            text=r.text,
            impact=r.impact,
            kind=r.kind,
        )
        for r in decision_result.reasons
    ]

    return ScoreResponse(
        decision_id=decision_record.id,
        p_repay=decision_result.p_repay,
        score=decision_result.score,
        band=decision_result.band,
        approved=decision_record.approved,
        fairness_ok=fairness.ok,
        good=decision_result.good,
        bad=decision_result.bad,
        tips=decision_result.tips,
        reasons=reasons_items,
        group=demographic_group,
        threshold_used=decision_result.threshold_used,
        model_version=decision_result.model_version,
        feature_hash=val_res.feature_hash,
        data_quality=val_res.data_quality,
        ocr_backend=get_active_ocr_backend(),
        timestamp=decision_record.created_at or datetime.now(UTC),
    )


@router.get(
    "/explain/{decision_id}",
    response_model=ExplainResponse,
    summary="Get Decision Explanation",
)
def get_explanation(
    decision_id: str, db: DbSession, authorization: AuthHeader = None, x_api_key: KeyHeader = None
) -> ExplainResponse:
    """Retrieve full SHAP feature attributions and Bangla reasons for a decision."""
    decision = db.scalars(select(DecisionRecord).where(DecisionRecord.id == decision_id)).first()
    if not decision:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Decision '{decision_id}' not found",
        )

    if decision.user_id:
        authorize_user_access(decision.user_id, authorization, x_api_key)
    else:
        verify_api_key(x_api_key)
    reasons_raw = decision.reasons or []
    reasons_items = [
        ReasonItem(
            feature=r.get("feature", ""),
            label=r.get("label", ""),
            text=r.get("text", ""),
            impact=float(r.get("impact", 0.0)),
            kind=r.get("kind", "good"),
        )
        for r in reasons_raw
    ]

    good_list = [r.text for r in reasons_items if r.kind == "good"]
    bad_list = [r.text for r in reasons_items if r.kind == "bad"]

    audit = db.scalars(
        select(AuditLog).where(
            AuditLog.entity_type == "decision", AuditLog.entity_id == decision.id
        )
    ).first()
    explanation = (audit.details.get("explanation") if audit else None) or {}

    return ExplainResponse(
        summary_bn=explanation.get("summary_bn"),
        grounded_tips=explanation.get("grounded_tips") or [],
        decision_id=decision.id,
        score=decision.score,
        band=decision.band,
        approved=decision.approved,
        good=good_list,
        bad=bad_list,
        tips=decision.tips or [],
        reasons=reasons_items,
        model_version=decision.model_version,
        timestamp=decision.created_at or datetime.now(UTC),
    )
