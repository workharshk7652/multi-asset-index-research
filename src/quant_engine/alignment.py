from pathlib import Path

import pandas as pd


def aligned_prices(frames):
    prices = pd.DataFrame({s: f["Adj Close"] for s, f in frames.items()}).sort_index()
    if prices.empty or prices.isna().any().any() or not prices.index.is_unique:
        raise ValueError("Inspect unmatched or missing ETF sessions")
    return prices


def prior_values(series, sessions):
    """Use strictly earlier observations no older than seven calendar days."""
    valid = series.dropna().sort_index()
    positions = valid.index.searchsorted(sessions, side="left") - 1
    if (positions < 0).any() or ((sessions - valid.index[positions]) > pd.Timedelta(days=7)).any():
        raise ValueError("Missing or stale historical input")
    return pd.Series(valid.to_numpy()[positions], index=sessions)


def indicators(sessions, cache="data/raw"):
    result = {}
    for code in ("DGS3MO", "VIXCLS"):
        path = Path(cache) / f"{code}.csv"
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={code}"
        data = pd.read_csv(path if path.exists() else url, index_col=0,
                           parse_dates=True, na_values=["."])
        result[code] = prior_values(data[code], sessions) / 100
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            data.to_csv(path)
    return pd.DataFrame(result)
