import pandas as pd
import geopandas as gpd
import folium
import requests, certifi
import streamlit as st
from streamlit_folium import st_folium
import pandas as pd

URL = "https://www2.census.gov/geo/tiger/GENZ2023/shp/cb_2023_10_place_500k.zip"


@st.cache_data
def load_boundaries():
    r = requests.get(URL, verify=certifi.where(), timeout=60)
    r.raise_for_status()
    with open("de_places.zip", "wb") as f:
        f.write(r.content)
    g = gpd.read_file("de_places.zip").to_crs(4326)
    g["key"] = g["NAME"].str.lower().str.strip()
    return g

gdf = load_boundaries()


TOWN_COL = "town"
VALUE_COL = "spending" # TODO ADD OVERLAY OF SAVINGS
INPUT_FILE = "data/all_data.csv"

# Read Data
df = pd.read_csv(INPUT_FILE)
df.columns = df.columns.str.strip().str.lower()
print(df.columns)


# towns in your CSV with no matching boundary
unmatched = df[~df["town"].isin(gdf["key"])]
# if len(unmatched):
#     st.warning(f"No boundary found for: {', '.join(unmatched['key'])}")

df["key"] = df["town"].str.lower()
df["spending"] = (
    df["spending"]
    .str.replace("$", "", regex=False)
    .str.replace(",", "", regex=False)
    .astype(float)
)

# print("matches:", df["key"].isin(gdf["key"]).sum(), "of", len(df))
# print("gdf-only sample:", sorted(set(gdf["key"]) - set(df["key"])))
# print("df-only sample:", sorted(set(df["key"]) - set(gdf["key"])))
# print("all gdf options:", sorted(set(gdf["key"])))
merged = gdf.merge(df, on="key", how="left")
merged["spent"] = merged[VALUE_COL].apply(
    lambda v: "No data" if pd.isna(v) else f"${v:,.0f}"
)



st.title("Delaware spending by town")
st.write("Energize Delaware spending on HEC2 direct installs since 2024.")

m = folium.Map(location=[39.2, -75.5], zoom_start=9, tiles=None)
folium.TileLayer(
    tiles="https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
    attr="Esri, HERE, Garmin, © OpenStreetMap contributors",
    name="Light gray",
).add_to(m)
folium.Choropleth(
    geo_data=merged,
    data=merged[["key", VALUE_COL]].dropna(),
    columns=["key", VALUE_COL],
    key_on="feature.properties.key",
    fill_color="YlOrRd",
    nan_fill_color="lightgray",
    legend_name="Dollars spent",
).add_to(m)
folium.GeoJson(
    merged[["NAME", "spent", "geometry"]],
    style_function=lambda f: {"fillOpacity": 0, "weight": 0},
    highlight_function=lambda f: {"weight": 2, "color": "#333", "fillOpacity": 0.1},
    tooltip=folium.GeoJsonTooltip(fields=["NAME", "spent"], aliases=["Town", "Spent"]),
).add_to(m)

# st_folium(m, width=400, height=600)

out = st_folium(m, width=500, height=1000)
clicked = (out or {}).get("last_active_drawing")
if clicked:
    p = clicked["properties"]
    st.metric(p["NAME"], p["spent"])

