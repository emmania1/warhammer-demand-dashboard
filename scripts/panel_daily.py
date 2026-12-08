"""
panel_daily.py — storage for the indie panel's daily rows (one row per date, store, paint).

data/indie_paint_panel_daily/YYYY-MM/YYYY-MM-DD.csv.gz — one small file per day, grouped by month.
A day's file is written once (gzip with a fixed timestamp, so a re-run with the same rows leaves the
file byte-identical), so git stores ~0.4 MB per day instead of re-storing one ever-growing file
(the single file passed GitHub's 100 MB limit on 2026-11-12; the gzipped single file still added
~12 MB+ of history per day).
"""
from pathlib import Path
import pandas as pd

DIR = Path(__file__).parent.parent / "data" / "indie_paint_panel_daily"
KEYS = ["date", "store_id", "paint"]
GZ = {"method": "gzip", "mtime": 0}


def files(since: str = "") -> list[Path]:
    return [f for f in sorted(DIR.glob("*/*.csv.gz")) if f.name[:10] >= since]


def exists() -> bool:
    return bool(files())


def read(since: str = "", **kw) -> pd.DataFrame:
    """All daily rows (or from `since`, YYYY-MM-DD). Extra kwargs go to pd.read_csv (e.g. usecols)."""
    fs = files(since)
    if not fs:
        return pd.DataFrame()
    return pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False, **kw) for f in fs], ignore_index=True)


def write(new: pd.DataFrame) -> None:
    """Upsert rows into their day files on (date, store_id, paint)."""
    for d, g in new.astype(str).groupby("date"):
        path = DIR / d[:7] / f"{d}.csv.gz"
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            ex = pd.read_csv(path, dtype=str, keep_default_na=False)
            drop = ex.set_index(KEYS).index.isin(g.set_index(KEYS).index)
            g = pd.concat([ex[~drop], g], ignore_index=True)
        g.sort_values(["store_id", "paint"]).to_csv(path, index=False, compression=GZ)
