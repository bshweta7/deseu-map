"""Streamlit app: Delaware spending by town. Run with:  streamlit run main.py

All data work lives in fetch_gdf.py, load_input.py and merge_data.py.
This file is only the UI.
"""
import streamlit as st
from streamlit_folium import st_folium

from fetch_gdf import fetch_boundaries
from load_input import load_input
from map_logic import (build_base_map, bubble_map_choro, map_outlines)
from merge_data import merge_data


# ---- Page text ----
st.title("Energize Delaware Impact Map")
st.write("Spending and Energy Savings since 2024. ")


# ---- Metric toggle: choose which money column colors the map ----
# Maps the label shown on the button -> (dataframe column, legend title)
METRICS = {
    "Spending": ("spending", "Dollars spent"),
    "Annual savings": ("savings", "Annual savings ($)"),
}


# ---- Cached data loaders (Streamlit re-runs the script on every interaction,
# ---- so cache anything slow) ----
@st.cache_data
def get_boundaries():
    return fetch_boundaries()


@st.cache_data
def get_input():
    return load_input()


gdf = get_boundaries()
df = get_input()

# ---- Program filter (sidebar checklist) ----
# Every program found in the CSV, sorted alphabetically
all_programs = sorted(df["program"].dropna().unique())

# ---- Filters (collapsible box, open by default) ----
with st.expander("Filters", expanded=True):
    # Which money column colors the map
    choice = st.radio("Show on map", list(METRICS), horizontal=True)

    # One checkbox per program, all checked by default.
    # Two columns keep a long list from taking up too much height.
    st.write("Programs")
    cols = st.columns(2)

    # One checkbox per program; value=True means all start checked.
    # The key keeps each checkbox's state stable between Streamlit re-runs.
    selected_programs = [
        p for i, p in enumerate(all_programs)
        if cols[i % 2].checkbox(p, value=True, key=f"prog_{p}")
    ]

VALUE_COL, LEGEND_TITLE = METRICS[choice]

# If everything is unchecked there's nothing to draw, so stop early
# (folium's Choropleth errors out on empty data)
if not selected_programs:
    st.warning("Select at least one program in the sidebar.")
    st.stop()

# Merge using only the checked programs
merged, unmatched = merge_data(gdf, df, programs=selected_programs)

tab_map, tab_bar = st.tabs(["Map", "Bar chart"])

with tab_map:

    m = build_base_map()

    map_outlines(m, merged)

    # choro = normal_map_choro(m, merged, VALUE_COL, LEGEND_TITLE)
    bubble_map_choro(m, merged, VALUE_COL, LEGEND_TITLE)

    # normal_map_hover(m, merged)


    # ---- Render the map ----
    out = st_folium(m, width=500, height=800)

    # ---- Handle clicks ----
    clicked = (out or {}).get("last_active_drawing")
    if clicked:
        p = clicked["properties"]
        st.write(p["NAME"])
        st.metric(f"Spending", p["spent"])
        st.metric(f"Savings", p["saved"])
        # st.metric(f"Difference", p["saved"]-p["spent"]) TODO



with tab_bar:
    # One row per town, only the metric chosen in the filters, towns with data only
    chart_df = merged[["NAME", VALUE_COL]].dropna(subset=[VALUE_COL])

    if chart_df.empty:
        st.info("No data for the selected programs.")
    else:
        st.bar_chart(
            chart_df,
            x="NAME",
            y=VALUE_COL,
            x_label="Town",
            y_label=LEGEND_TITLE,
            sort=f"-{VALUE_COL}",   # largest bar first
        )