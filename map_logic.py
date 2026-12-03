import math
import folium
from branca.colormap import LinearColormap   # installed with folium

MAX_RADIUS = 40   # pixel radius of the biggest bubble; tweak to taste
MIN_RADIUS = 5    # so tiny values are still visible
# Color ramps (low -> high) for each metric
PALETTES = {
    "spending": ["#ffffb2", "#41b6c4", "#253494"],   # yellow -> blue
    "savings":  ["#e8b02c", "#96c928", "#1a9850"],   # orange -> green
}

def bubble_radius(value, vmax):
    """Radius in pixels. Area ~ value, so radius ~ sqrt(value)."""
    return max(MIN_RADIUS, MAX_RADIUS * math.sqrt(value / vmax))


def add_color_legend(m, title, vmin, vmax, colors):
    """Vertical gradient legend (high values on top), bottom-right of the map."""
    gradient = ", ".join(reversed(colors))   # CSS runs top -> bottom
    html = f"""
    <div style="position: absolute; top: 10px; left: 10px; z-index: 9999;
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
    </div>"""
    m.get_root().html.add_child(folium.Element(html))


def build_base_map():
    m = folium.Map(location=[39.1, -75.5], zoom_start=9, tiles=None)

    # Light gray basemap
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
        attr="Esri, HERE, Garmin, © OpenStreetMap contributors",
        name="Light gray",
    ).add_to(m)

    return m


# NORMAL MAP LEGEND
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


# NORMAL MAP CODE
def normal_map_choro(m, merged, VALUE_COL, LEGEND_TITLE):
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

    vals = merged[VALUE_COL].dropna()
    if len(vals):
        add_vertical_legend(m, LEGEND_TITLE, vals.min(), vals.max())

    return choro

def normal_map_hover(m, merged):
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

def map_outlines(m, merged):
    # Faint town outlines + hover tooltip + click (kept from before).
    folium.GeoJson(
        merged[["NAME", "spent", "saved", "geometry"]],
        style_function=lambda f: {"fillOpacity": 0, "weight": 0.7, "color": "#999"},
        highlight_function=lambda f: {"weight": 2, "color": "#333", "fillOpacity": 0.1},
        tooltip=folium.GeoJsonTooltip(
            fields=["NAME", "spent", "saved"],
            aliases=["Town", "Spent", "Annual savings"],
        ),
    ).add_to(m)


# Bubble Map
def bubble_map_choro(m, merged, VALUE_COL, LEGEND_TITLE):
    # Town centroids: compute in a projected CRS (Delaware State Plane, meters)
    # so the centroid is accurate, then convert back to lat/lon for folium.
    centroids = merged.geometry.to_crs(2893).centroid.to_crs(4326)

    # Only towns with a positive value get a bubble
    vals = merged[VALUE_COL]
    valid = vals[vals.notna() & (vals > 0)]

    if not valid.empty:
        vmin, vmax = valid.min(), valid.max()
        cmap_max = vmax if vmax > vmin else vmin + 1  # avoid a zero-width color range
        cmap = LinearColormap(PALETTES[VALUE_COL], vmin=vmin, vmax=cmap_max)

        for val, pt in zip(vals, centroids):
            if val != val or val <= 0:
                continue
            folium.CircleMarker(
                location=[pt.y, pt.x],
                radius=bubble_radius(val, vmax),  # size  -> value
                color="#333", weight=1,
                fill=True,
                fill_color=cmap(val),  # color -> value
                fill_opacity=0.75,
                interactive=False,
            ).add_to(m)

        add_color_legend(m, LEGEND_TITLE, vmin, vmax, PALETTES[VALUE_COL])


# --------
#
#
#
#
#     def add_vertical_legend(m, title, vmin, vmax,
#                             colors=("#ffffcc", "#ffeda0", "#fed976", "#feb24c",
#                                     "#fd8d3c", "#fc4e2a", "#e31a1c", "#bd0026", "#800026")):
#         """Add a vertical gradient legend (high values on top) to the bottom-right of the map."""
#         # CSS gradient runs top -> bottom, so reverse the colors to put the max at the top
#         gradient = ", ".join(reversed(colors))
#         html = f"""
#         <div style="position: fixed; bottom: 30px; right: 10px; z-index: 9999;
#                     background: white; padding: 8px 10px; border: 1px solid #999;
#                     border-radius: 4px; font-size: 12px;">
#           <div style="margin-bottom: 6px;"><b>{title}</b></div>
#           <div style="display: flex; align-items: stretch;">
#             <div style="width: 16px; height: 140px;
#                         background: linear-gradient(to bottom, {gradient});"></div>
#             <div style="display: flex; flex-direction: column;
#                         justify-content: space-between; margin-left: 6px;">
#               <span>${vmax:,.0f}</span>
#               <span>${vmin:,.0f}</span>
#             </div>
#           </div>
#         </div>
#         """
#         m.get_root().html.add_child(folium.Element(html))
#
#
#     vals = merged[VALUE_COL].dropna()
#     if len(vals):
#         add_vertical_legend(m, LEGEND_TITLE, vals.min(), vals.max())
#
#     # Invisible layer on top that adds hover highlight + tooltip, and makes towns clickable.
#     # Tooltip now shows both money columns.
#     folium.GeoJson(
#         merged[["NAME", "spent", "saved", "geometry"]],
#         style_function=lambda f: {"fillOpacity": 0, "weight": 0},
#         highlight_function=lambda f: {"weight": 2, "color": "#333", "fillOpacity": 0.1},
#         tooltip=folium.GeoJsonTooltip(
#             fields=["NAME", "spent", "saved"],
#             aliases=["Town", "Spent", "Annual savings"],
#         ),
#     ).add_to(m)
#
#     # ---- Render the map and handle clicks ----
#     out = st_folium(m, width=500, height=800)
#     clicked = (out or {}).get("last_active_drawing")
#     if clicked:
#         p = clicked["properties"]
#         st.metric(p["NAME"], p["spent"])
#         st.metric(f"{p['NAME']} annual savings", p["saved"])





