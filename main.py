"""Streamlit app: Delaware spending by town. Run with:  streamlit run main.py

All data work lives in fetch_gdf.py, load_input.py and merge_data.py.
This file is only the UI.
"""
import folium
import streamlit as st
from streamlit_folium import st_folium

from fetch_gdf import fetch_boundaries
from load_input import load_input
from map_logic import build_base_map, add_bubble_legend, bubble_radius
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

    # Colored fill by value. Towns with no data are drawn light gray.
    choro = folium.Choropleth(
        geo_data=merged,
        data=merged[["key", VALUE_COL]].dropna(),
        columns=["key", VALUE_COL],
        key_on="feature.properties.key",
        fill_color="YlOrRd",
        nan_fill_color="lightgray",
    ).add_to(m)

    # Remove the default horizontal color bar (it's stored as a child named "color_map...")
    for child_name in list(choro._children):
        if child_name.startswith("color_map"):
            del choro._children[child_name]


    def add_vertical_legend(m, title, vmin, vmax,
                            colors=("#ffffcc", "#ffeda0", "#fed976", "#feb24c",
                                    "#fd8d3c", "#fc4e2a", "#e31a1c", "#bd0026", "#800026")):
        """Add a vertical gradient legend (high values on top) to the bottom-right of the map."""
        # CSS gradient runs top -> bottom, so reverse the colors to put the max at the top
        gradient = ", ".join(reversed(colors))
        html = f"""
            <div style="position: fixed; bottom: 30px; right: 10px; z-index: 9999;
                        background: white; padding: 8px 10px; border: 1px solid #999;
                        border-radius: 4px; font-size: 12px;">
              <div style="margin-bottom: 6px;"><b>{title}</b></div>
              <div style="display: flex; align-items: stretch;">
                <div style="width: 16px; height: 140px;
                            background: linear-gradient(to bottom, {gradient});"></div>
                <div style="display: flex; flex-direction: column;
                            justify-content: space-between; margin-left: 6px;">
                  <span>${vmax:,.0f}</span>
                  <span>${vmin:,.0f}</span>
                </div>
              </div>
            </div>
            """
        m.get_root().html.add_child(folium.Element(html))


    vals = merged[VALUE_COL].dropna()
    if len(vals):
        add_vertical_legend(m, LEGEND_TITLE, vals.min(), vals.max())

    # Invisible layer on top that adds hover highlight + tooltip, and makes towns clickable.
    # Tooltip now shows both money columns.
    folium.GeoJson(
        merged[["NAME", "spent", "saved", "geometry"]],
        style_function=lambda f: {"fillOpacity": 0, "weight": 0},
        highlight_function=lambda f: {"weight": 2, "color": "#333", "fillOpacity": 0.1},
        tooltip=folium.GeoJsonTooltip(
            fields=["NAME", "spent", "saved"],
            aliases=["Town", "Spent", "Annual savings"],
        ),
    ).add_to(m)

    # ---- Render the map and handle clicks ----
    out = st_folium(m, width=500, height=800)
    clicked = (out or {}).get("last_active_drawing")
    if clicked:
        p = clicked["properties"]
        st.metric(p["NAME"], p["spent"])
        st.metric(f"{p['NAME']} annual savings", p["saved"])

    # # Bubble color depends on the metric so the two views look different
    # BUBBLE_COLOR = "#e6550d" if VALUE_COL == "spending" else "#31a354"
    #
    # # Town centroids: compute in a projected CRS (Delaware State Plane, meters)
    # # so the centroid is accurate, then convert back to lat/lon for folium.
    # centroids = merged.geometry.to_crs(2893).centroid.to_crs(4326)
    #
    # # Faint town outlines + hover tooltip + click (kept from before).
    # folium.GeoJson(
    #     merged[["NAME", "spent", "saved", "geometry"]],
    #     style_function=lambda f: {"fillOpacity": 0, "weight": 0.7, "color": "#999"},
    #     highlight_function=lambda f: {"weight": 2, "color": "#333", "fillOpacity": 0.1},
    #     tooltip=folium.GeoJsonTooltip(
    #         fields=["NAME", "spent", "saved"],
    #         aliases=["Town", "Spent", "Annual savings"],
    #     ),
    # ).add_to(m)
    #
    # # One bubble per town that has a value for the selected metric
    # vmax = merged[VALUE_COL].max()
    # if merged[VALUE_COL].notna().any() and vmax > 0:
    #     for val, pt in zip(merged[VALUE_COL], centroids):
    #         if val is None or val != val or val <= 0:  # skip NaN / zero / negative
    #             continue
    #         folium.CircleMarker(
    #             location=[pt.y, pt.x],
    #             radius=bubble_radius(val, vmax),
    #             color="#333", weight=1,
    #             fill=True, fill_color=BUBBLE_COLOR, fill_opacity=0.6,
    #             interactive=False,  # let hover/click pass through to the town outline below
    #         ).add_to(m)
    #
    #     add_bubble_legend(m, LEGEND_TITLE, vmax, BUBBLE_COLOR)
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