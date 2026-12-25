"""NDVI (greenness) of one field from NASA MODIS MOD13Q1, through the free ORNL DAAC service.

Only a coordinate rounded to about 100 m is sent, with nothing that identifies the borrower.
"""

import logging
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache

import httpx

from app.config import get_settings

logger = logging.getLogger("trustledger.farm")

NDVI, RELIABILITY = "250m_16_days_NDVI", "250m_16_days_pixel_reliability"
USABLE = {0, 1}  # 0 good, 1 marginal; 2 is snow and 3 is cloud


class SatelliteUnavailableError(RuntimeError):
    """The imagery service is off, down or slow."""


def _band(lat: float, lon: float, year: int, window: tuple[int, int], band: str) -> dict[str, int]:
    response = httpx.get(
        f"{get_settings().NDVI_BASE_URL.rstrip('/')}/MOD13Q1/subset",
        params={
            "latitude": lat,
            "longitude": lon,
            "startDate": f"A{year}{window[0]:03d}",
            "endDate": f"A{year}{window[1]:03d}",
            "band": band,
            "kmAboveBelow": 0,
            "kmLeftRight": 0,
        },
        headers={"Accept": "application/json"},
        timeout=60,  # the service answers one client's requests almost one by one
    )
    response.raise_for_status()
    return {row["calendar_date"]: int(row["data"][0]) for row in response.json()["subset"]}


@lru_cache(maxsize=512)
def season_ndvi(
    lat: float, lon: float, window: tuple[int, int], years: tuple[int, ...]
) -> dict[int, list[float]]:
    """NDVI values (0-1) of one growing season for each year.

    Cloudy readings are removed from the latest year, the one being judged. Past years are only
    used for their peak, which cloud can lower but not raise, so their cloud mask is not fetched.
    """
    if not get_settings().NDVI_BASE_URL:
        raise SatelliteUnavailableError("Satellite checks are turned off")
    latest = max(years)
    jobs = [*((year, NDVI) for year in years), (latest, RELIABILITY)]
    try:
        with ThreadPoolExecutor(max_workers=5) as pool:
            rows = list(pool.map(lambda j: _band(lat, lon, j[0], window, j[1]), jobs))
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as e:
        logger.warning("NDVI request failed (%s)", type(e).__name__)
        raise SatelliteUnavailableError("Satellite imagery is not available right now") from e
    data = dict(zip(jobs, rows, strict=True))
    return {
        year: [
            value / 10_000
            for day, value in sorted(data[year, NDVI].items())
            if value > -2000 and (year != latest or data[latest, RELIABILITY].get(day) in USABLE)
        ]
        for year in years
    }
