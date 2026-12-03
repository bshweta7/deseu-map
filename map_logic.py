import math
import folium

MAX_RADIUS = 40   # pixel radius of the biggest bubble; tweak to taste
MIN_RADIUS = 3    # so tiny values are still visible

def bubble_radius(value, vmax):
    """Radius in pixels. Area ~ value, so radius ~ sqrt(value)."""
    return max(MIN_RADIUS, MAX_RADIUS * math.sqrt(value / vmax))


def add_bubble_legend(m, title, vmax, color):
    """Legend showing three reference bubble sizes (max, ~half, ~quarter)."""
    rows = ""
    for frac in (1, 0.5, 0.25):
        r = bubble_radius(vmax * frac, vmax)
        rows += f"""
        <div style="display:flex; align-items:center; margin-top:4px;">
          <div style="width:{2*MAX_RADIUS}px; display:flex; justify-content:center;">
            <div style="width:{2*r}px; height:{2*r}px; border-radius:50%;
                        background:{color}; opacity:0.6; border:1px solid #333;"></div>
          </div>
          <span style="margin-left:8px;">${vmax*frac:,.0f}</span>
        </div>"""
    html = f"""
    <div style="position: fixed; bottom: 30px; right: 10px; z-index: 9999;
                background: white; padding: 8px 10px; border: 1px solid #999;
                border-radius: 4px; font-size: 12px;">
      <b>{title}</b>{rows}
    </div>"""
    m.get_root().html.add_child(folium.Element(html))


def build_base_map():
    m = folium.Map(location=[39.2, -75.5], zoom_start=9, tiles=None)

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



# --------
# # Colored fill by value. Towns with no data are drawn light gray.
#     choro = folium.Choropleth(
#         geo_data=merged,
#         data=merged[["key", VALUE_COL]].dropna(),
#         columns=["key", VALUE_COL],
#         key_on="feature.properties.key",
#         fill_color="YlOrRd",
#         nan_fill_color="lightgray",
#     ).add_to(m)
#
#     # Remove the default horizontal color bar (it's stored as a child named "color_map...")
#     for child_name in list(choro._children):
#         if child_name.startswith("color_map"):
#             del choro._children[child_name]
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
