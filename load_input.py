"""
Read the input CSV and clean it up.

Expected CSV header:
    Program,Town,Spending,Annual Savings ($),Notes,Date
"""
import pandas as pd

INPUT_FILE = "data/all_data.csv"


def _money_to_float(series: pd.Series) -> pd.Series:
    """Turn strings like '$1,234.50' into floats. Blanks / junk become NaN."""
    return pd.to_numeric(
        series.astype(str)
        .str.replace("$", "", regex=False)
        .str.replace(",", "", regex=False)
        .str.strip(),
        errors="coerce",
    )


def load_input(path: str = INPUT_FILE) -> pd.DataFrame:
    """Read the CSV and return a clean DataFrame with columns:
    program, town, spending, savings, notes, date, key
    """
    df = pd.read_csv(path)

    # Normalize headers: strip spaces, lowercase, and give the savings column a simple name
    df.columns = df.columns.str.strip().str.lower()
    df = df.rename(columns={"annual savings ($)": "savings"})

    # Clean text columns
    df["program"] = df["program"].astype(str).str.strip()
    df["town"] = df["town"].astype(str).str.strip()

    # Both money columns -> floats
    df["spending"] = _money_to_float(df["spending"])
    df["savings"] = _money_to_float(df["savings"])

    # Date -> real datetime (bad values become NaT instead of crashing)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")

    # Join key: matches the "key" column on the boundary GeoDataFrame
    df["key"] = df["town"].str.lower().str.strip()

    return df