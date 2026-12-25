"""Rebuild backend/app/data/reach.json: people per division (WorldPop) and adults without an account.

uv run --with rasterio python backend/scripts/build_reach_data.py
"""

import json
import tempfile
import urllib.request
from pathlib import Path

import numpy as np
import rasterio
from rasterio.features import geometry_mask

YEAR = 2025
POPULATION = (
    f"https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/{YEAR}/BGD/v1/1km_ua/"
    f"constrained/bgd_pop_{YEAR}_CN_1km_R2025A_UA_v1.tif"
)
BOUNDARIES = "https://www.geoboundaries.org/api/current/gbOpen/BGD/ADM1/"
CHILDREN = (
    f"https://api.worldbank.org/v2/country/BGD/indicator/SP.POP.0014.TO.ZS?format=json&date={YEAR}"
)
ROOT = Path(__file__).resolve().parents[2]
NAMES = {"Chittagong": "Chattogram", "Barisal": "Barishal", "Rajshani": "Rajshahi"}


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "reach-data-script/1.0"})
    with urllib.request.urlopen(request, timeout=60) as r:
        return bytes(r.read())


def main() -> None:
    shapes = json.loads(fetch(json.loads(fetch(BOUNDARIES))["gjDownloadURL"]))["features"]
    children = json.loads(fetch(CHILDREN))[1][0]["value"] / 100
    findex = json.loads((ROOT / "training_files" / "metrics.json").read_text())["findex_bd"]
    with tempfile.NamedTemporaryFile(suffix=".tif") as f:
        f.write(fetch(POPULATION))
        f.flush()
        with rasterio.open(f.name) as r:
            people = r.read(1).astype(float)
            people[(people == r.nodata) | (people < 0)] = 0
            divisions = {}
            for shape in shapes:
                name = shape["properties"]["shapeName"]
                inside = geometry_mask([shape["geometry"]], r.shape, r.transform, invert=True)
                divisions[NAMES.get(name, name)] = round(float(np.sum(people[inside])), -3)
    out = {
        "year": YEAR,
        "population": {k: int(v) for k, v in sorted(divisions.items())},
        "adult_share": round(1 - children, 4),
        "account_ownership": findex["all adults"],
        "sources": [
            "WorldPop R2025A, 1 km (doi.org/10.5258/SOTON/WP00840)",
            "geoBoundaries BGD ADM1 (CC0)",
            "World Bank SP.POP.0014.TO.ZS",
            "World Bank Global Findex 2025",
        ],
    }
    path = ROOT / "backend" / "app" / "data" / "reach.json"
    path.write_text(json.dumps(out, indent=2) + "\n")
    print(path.read_text())


if __name__ == "__main__":
    main()
