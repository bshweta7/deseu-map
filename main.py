import io
import pandas as pd
import geopandas as gpd
import folium
import requests, certifi
import streamlit as st
from streamlit_folium import st_folium

TOWN_COL = "town"
VALUE_COL = "dollars"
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


st.title("Delaware spending by town")
st.write("Energize Delaware spending on HEC2 direct installs since 2024.")

gdf = load_boundaries()

df = pd.read_csv("hec2-utilities.csv")
df.columns = df.columns.str.strip().str.lower()   # guards against stray spaces/caps

df["key"] = df[TOWN_COL].astype(str).str.lower().str.strip()
df[VALUE_COL] = pd.to_numeric(
    df[VALUE_COL].astype(str).str.replace(r"[$,]", "", regex=True),
    errors="coerce",
)

# total duplicate towns; keeps only key + dollars
df = df.groupby("key", as_index=False)[VALUE_COL].sum()

# towns in your CSV with no matching boundary
unmatched = df[~df["key"].isin(gdf["key"])]
# if len(unmatched):
#     st.warning(f"No boundary found for: {', '.join(unmatched['key'])}")

merged = gdf.merge(df, on="key", how="left")
merged["spent"] = merged[VALUE_COL].apply(
    lambda v: "No data" if pd.isna(v) else f"${v:,.0f}"
)
m = folium.Map(location=[39.0, -75.5], zoom_start=8, tiles=None)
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

st_folium(m, width=800, height=600)

out = st_folium(m, width=800, height=600)
clicked = (out or {}).get("last_active_drawing")
if clicked:
    p = clicked["properties"]
    st.metric(p["NAME"], p["spent"])

