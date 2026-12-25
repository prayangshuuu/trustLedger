"""Seasonal farm cash flow for borrowers who grow rice."""

from typing import Annotated

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.api.deps import DbSession, authorize_user_access
from app.core.features import FEATURE_NAMES
from app.db.models import FeatureSnapshot, User
from app.farm.cashflow import Crop, FarmForecast, assess_farm
from app.farm.satellite import SatelliteUnavailableError
from app.parsers.business import apply_declared_income
from app.portal_auth import AuthHeader, KeyHeader
from app.privacy.consent import ConsentMissingError, has_consent

router = APIRouter(prefix="/farm", tags=["Farm Cash Flow"])


class FarmRequest(BaseModel):
    user_id: str
    latitude: Annotated[float, Field(ge=20.5, le=26.7, description="Within Bangladesh")]
    longitude: Annotated[float, Field(ge=88.0, le=92.7)]
    area_decimal: Annotated[float, Field(gt=0, le=2000, description="1 acre = 100 decimals")]
    crops: Annotated[list[Crop], Field(min_length=1, max_length=2)]


@router.post(
    "/assess", response_model=FarmForecast, summary="Forecast farm cash flow from satellite data"
)
def assess(
    payload: FarmRequest,
    db: DbSession,
    authorization: AuthHeader = None,
    x_api_key: KeyHeader = None,
) -> FarmForecast:
    """Check the field's greenness against its own past seasons and forecast 12 months.

    The location is used for the lookup and not stored. The land is not proven to be the
    borrower's, so the income counts at half value and the application goes to human review.
    """
    authorize_user_access(payload.user_id, authorization, x_api_key)
    if db.get(User, payload.user_id) is None:
        raise HTTPException(404, "Borrower not found")
    if not has_consent(db, payload.user_id, "farm"):
        raise ConsentMissingError("Farm consent is required")
    db.rollback()  # end the read transaction before a slow lookup
    try:
        result = assess_farm(
            payload.latitude, payload.longitude, payload.area_decimal, payload.crops
        )
    except SatelliteUnavailableError as e:
        raise HTTPException(503, "Satellite imagery is not available right now") from e

    latest = db.scalars(
        select(FeatureSnapshot)
        .where(FeatureSnapshot.user_id == payload.user_id)
        .order_by(FeatureSnapshot.created_at.desc())
    ).first()
    features = {f: (latest.features if latest else {}).get(f) for f in FEATURE_NAMES}
    insights = dict((latest.insights if latest else None) or {})
    insights.setdefault("wallet_inflow_bdt", features["monthly_inflow_bdt"])
    insights["farm"] = result.model_dump()
    db.add(
        FeatureSnapshot(
            user_id=payload.user_id,
            features=apply_declared_income(features, insights),
            insights=insights,
            source_summary="farm:satellite_forecast",
        )
    )
    db.commit()
    return result
