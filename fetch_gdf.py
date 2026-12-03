"""
Fetch Delaware place (town) boundaries from the Census and store them locally.
Run only one time during initial setup
"""
from pathlib import Path

import certifi
import geopandas as gpd
import requests

URL = "https://www2.census.gov/geo/tiger/GENZ2023/shp/cb_2023_10_place_500k.zip"
DATA_DIR = Path("data")
ZIP_PATH = DATA_DIR / "de_places.zip"          # raw download from the Census
LOCAL_GDF_PATH = DATA_DIR / "de_places.geojson"  # slimmed-down copy we actually use


def fetch_boundaries(force_refresh: bool = False) -> gpd.GeoDataFrame:
    """Return Delaware town boundaries as a GeoDataFrame (WGS84 lat/lon).

    - If we already saved a local copy, load that (fast, works offline).
    - Otherwise download the Census shapefile, keep only the columns we need,
      and save it locally for next time.
    - Pass force_refresh=True to re-download.
    """
    if LOCAL_GDF_PATH.exists() and not force_refresh:
        return gpd.read_file(LOCAL_GDF_PATH)

    DATA_DIR.mkdir(exist_ok=True)

    # Download the zipped shapefile
    r = requests.get(URL, verify=certifi.where(), timeout=60)
    r.raise_for_status()
    ZIP_PATH.write_bytes(r.content)

    # Read it, convert to lat/lon (EPSG:4326) so folium can draw it
    g = gpd.read_file(ZIP_PATH).to_crs(4326)

    # Lowercase/stripped name used as the join key against the input CSV
    g["key"] = g["NAME"].str.lower().str.strip()

    # Keep only what the app needs
    g = g[["key", "NAME", "GEOID", "geometry"]]

    # Store locally
    g.to_file(LOCAL_GDF_PATH, driver="GeoJSON")
    return g


if __name__ == "__main__":
    gdf = fetch_boundaries(force_refresh=True)
    print(f"Saved {len(gdf)} places to {LOCAL_GDF_PATH}")