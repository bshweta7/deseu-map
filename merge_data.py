"""
Merge the cleaned input data onto the town boundaries.
"""
import geopandas as gpd
import pandas as pd


def _fmt_money(v) -> str:
    """Format a number as $1,234, or 'No data' if missing."""
    return "No data" if pd.isna(v) else f"${v:,.0f}"


def merge_data(gdf: gpd.GeoDataFrame, df: pd.DataFrame, programs=None):
    """Merge input rows onto boundaries.

    Args:
        gdf: boundaries from fetch_boundaries()  (has a "key" column)
        df: cleaned input from load_input()
        programs: optional list of program names to keep (for the future checkbox
                  filter). None = keep all programs.

    Returns:
        merged: GeoDataFrame, ONE row per town, with spending/savings summed
                across the selected programs, plus formatted text columns
                ("spent", "saved") for tooltips.
        unmatched: sorted list of towns in the CSV with no matching boundary.
    """
    # Optional program filter
    if programs is not None:
        df = df[df["program"].isin(programs)]

    # Report CSV towns that don't match any boundary (helps catch spelling issues)
    unmatched = sorted(df.loc[~df["key"].isin(gdf["key"]), "town"].unique())

    # A town can have many rows (multiple programs / dates). Collapse to one row per
    # town so the merge doesn't duplicate polygons. min_count=1 keeps NaN (not 0)
    # when a town has no values at all.
    per_town = df.groupby("key", as_index=False).agg(
        spending=("spending", lambda s: s.sum(min_count=1)),
        savings=("savings", lambda s: s.sum(min_count=1)),
    )

    # Left merge: every town boundary stays, even with no data
    merged = gdf.merge(per_town, on="key", how="left")

    # Pretty text for tooltips / the metric box
    merged["spent"] = merged["spending"].apply(_fmt_money)
    merged["saved"] = merged["savings"].apply(_fmt_money)

    return merged, unmatched