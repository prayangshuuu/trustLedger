"""Twelve-month cash-flow forecast for a rice farmer, scaled by how green the field was."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date
from functools import lru_cache
from pathlib import Path
from statistics import median
from typing import Any, Literal

import yaml
from pydantic import BaseModel, Field

from app.farm.satellite import season_ndvi

Crop = Literal["boro", "aman"]
HISTORY_YEARS = 3
MIN_OBSERVATIONS = 3
MIN_PEAK = 0.40  # water, sand and rooftops stay below this
MIN_CHANGE = 0.10  # a crop greens up and is harvested; trees stay green
YIELD_LIMITS = (0.5, 1.1)  # NDVI flattens in dense crops, so good years earn little extra


class CropSeason(BaseModel):
    crop: Crop
    season_year: int
    status: Literal["seen", "not_seen", "cloudy"]
    peak_ndvi: float | None = None
    usual_peak_ndvi: float | None = None
    yield_index: float | None = Field(
        default=None, description="Latest season vs the field's usual season"
    )


class MonthFlow(BaseModel):
    month: str
    income_bdt: float
    cost_bdt: float


class FarmForecast(BaseModel):
    area_decimal: float
    seasons: list[CropSeason]
    months: list[MonthFlow]
    monthly_income_bdt: float = Field(..., description="Yearly harvest value / 12, before costs")
    yearly_net_bdt: float = Field(..., description="Yearly harvest value minus growing costs")
    repay_after: str | None = Field(default=None, description="Next harvest month (YYYY-MM)")
    ownership_verified: bool = False


@lru_cache(maxsize=1)
def crop_table() -> dict[str, Any]:
    table: dict[str, Any] = yaml.safe_load((Path(__file__).parent / "crops.yaml").read_text())
    return table


def latest_season(crop: str, today: date) -> int:
    """Year of the last season whose imagery is complete (about a month after it ends)."""
    end = crop_table()["crops"][crop]["window"][1]
    return today.year if today.timetuple().tm_yday >= end + 32 else today.year - 1


def assess_season(crop: Crop, by_year: dict[int, list[float]], year: int) -> CropSeason:
    now = by_year.get(year, [])
    past = [max(v) for y, v in by_year.items() if y != year and len(v) >= MIN_OBSERVATIONS]
    if len(now) < MIN_OBSERVATIONS or not past:
        return CropSeason(crop=crop, season_year=year, status="cloudy")
    peak, usual = max(now), median(past)
    seen = peak >= MIN_PEAK and peak - min(now) >= MIN_CHANGE
    low, high = YIELD_LIMITS
    return CropSeason(
        crop=crop,
        season_year=year,
        status="seen" if seen else "not_seen",
        peak_ndvi=round(peak, 3),
        usual_peak_ndvi=round(usual, 3),
        yield_index=round(min(high, max(low, peak / usual)), 3) if seen else None,
    )


def forecast(area_decimal: float, seasons: list[CropSeason], today: date) -> FarmForecast:
    """Only crops the satellite saw growing earn income."""
    table = crop_table()
    income, cost = dict.fromkeys(range(1, 13), 0.0), dict.fromkeys(range(1, 13), 0.0)
    for s in seasons:
        if s.yield_index is None:
            continue
        crop = table["crops"][s.crop]
        gross = area_decimal * crop["yield_kg"] * table["price_bdt_per_kg"] * s.yield_index
        income[crop["harvest_month"]] += gross
        for month in crop["cost_months"]:
            cost[month] += area_decimal * crop["cost_bdt"] / len(crop["cost_months"])
    months = []
    for i in range(1, 13):
        year, month = today.year + (today.month + i - 1) // 12, (today.month + i - 1) % 12 + 1
        months.append(
            MonthFlow(
                month=f"{year}-{month:02d}",
                income_bdt=round(income[month]),
                cost_bdt=round(cost[month]),
            )
        )
    yearly = sum(income.values())
    return FarmForecast(
        area_decimal=area_decimal,
        seasons=seasons,
        months=months,
        monthly_income_bdt=round(yearly / 12, 2),
        yearly_net_bdt=round(yearly - sum(cost.values()), 2),
        repay_after=next((m.month for m in months if m.income_bdt > 0), None),
    )


def assess_farm(
    lat: float, lon: float, area_decimal: float, crops: list[Crop], today: date | None = None
) -> FarmForecast:
    """Look the field up from space and forecast its cash flow."""
    today = today or date.today()

    def look_up(crop: Crop) -> CropSeason:
        year = latest_season(crop, today)
        first, last = crop_table()["crops"][crop]["window"]
        years = tuple(range(year - HISTORY_YEARS, year + 1))
        by_year = season_ndvi(round(lat, 3), round(lon, 3), (first, last), years)
        return assess_season(crop, by_year, year)

    with ThreadPoolExecutor(max_workers=2) as pool:
        seasons = list(pool.map(look_up, dict.fromkeys(crops)))
    return forecast(area_decimal, seasons, today)
