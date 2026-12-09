"""audit_indie_panel.py — classify every active indie store by what its stock data actually does (Task 14). No network.

Sources: data/indie_paint_panel_daily/ (daily panel, 75 active stores) and data/page_qty_weekly.csv (weekly product-page
counts, config/page_qty_stores.csv). Window: the last 28 days that have data in each source (the daily runs lost
12 Nov – 7 Dec 2026, and the weekly product-page step was off 2 Nov – 7 Dec, so the window reaches back into Oct/Nov).

Classes (per store, Base/Layer/Tone Pro paints with a count):
  broken     active, but no rows on the latest read, or the latest read returned no usable paints
  in-stock   rows, but never a unit count (availability only)
  capped     counts, but ≥50% of them are floors ("10+")
  frozen     counts, but <2% of paint-read pairs change
  erratic    counts change, but ≥40% of changes reverse at the next read (flip-flop) or the median move is ≥20 units
  moving     counts change and fall as paint sells: ≥10 falls across ≥5 paints, not erratic
  (anything else with counts = "sparse": too few reads or falls to say)
Output: data/indie_panel_audit.csv
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).parent.parent
D = ROOT / "data"


def panel_rows():
    files = sorted((D / "indie_paint_panel_daily").glob("*/*.csv.gz"))
    dates = sorted(f.stem.replace(".csv", "") for f in files)[-28:]
    d = pd.concat([pd.read_csv(f, usecols=["date", "store_id", "country", "paint", "status", "qty", "qty_is_floor"])
                   for f in files if f.stem.replace(".csv", "") in dates], ignore_index=True)
    return d, dates


def page_rows():
    p = pd.read_csv(D / "page_qty_weekly.csv", low_memory=False)
    dates = sorted(p["date"].unique())[-28:]
    p = p[p["date"].isin(dates)].copy()
    p["qty_is_floor"] = False
    return p, dates


def classify(g, latest_date):
    g = g.sort_values("date")
    if g.empty or g["date"].max() != latest_date and False:
        return "broken", {}
    c = g.dropna(subset=["qty"])
    info = {"reads": g["date"].nunique(), "paints": g["paint"].nunique(), "paints_with_count": c["paint"].nunique(),
            "first_read": g["date"].min(), "last_read": g["date"].max()}
    last = g[g["date"] == g["date"].max()]
    if c.empty:
        return ("broken" if last["status"].astype(str).eq("not_found").all() else "in-stock only"), info
    floor = c["qty_is_floor"].astype(str).str.lower().eq("true").mean()
    info["share_capped"] = round(floor, 2)
    if floor >= 0.5:
        return "capped", info
    c = c[~c["qty_is_floor"].astype(str).str.lower().eq("true")]
    c = c.assign(q=pd.to_numeric(c["qty"], errors="coerce")).sort_values(["paint", "date"])
    c["d"] = c.groupby("paint")["q"].diff()
    ch = c.dropna(subset=["d"])
    pairs, moves = len(ch), ch[ch["d"] != 0]
    falls = moves[moves["d"] < 0]
    info.update({"read_pairs": pairs, "changes": len(moves), "falls": len(falls), "paints_falling": falls["paint"].nunique(),
                 "units_fallen": int(-falls["d"].sum()), "units_risen": int(moves.loc[moves["d"] > 0, "d"].sum())})
    if pairs == 0:
        return "sparse", info
    if len(moves) / pairs < 0.02:
        return "frozen", info
    nxt = c.groupby("paint")["d"].shift(-1)
    rev = ((c["d"] * nxt < 0) & (c["d"].abs() == nxt.abs())).sum()
    info["reversals"] = int(rev)
    if len(moves) >= 5 and (rev / len(moves) >= 0.4 or moves["d"].abs().median() >= 20):
        return "erratic", info
    if len(falls) >= 10 and falls["paint"].nunique() >= 5:
        return "moving", info
    return "sparse", info


def main():
    cfg = pd.read_csv(ROOT / "config" / "indie_paint_panel.csv")
    pq = pd.read_csv(ROOT / "config" / "page_qty_stores.csv")
    out = []
    d, dates = panel_rows()
    for _, s in cfg[cfg["active"].astype(str).str.lower() == "true"].iterrows():
        g = d[d["store_id"] == s["store_id"]]
        cls, info = ("broken", {"reads": 0}) if g.empty or g["date"].max() != dates[-1] else classify(g, dates[-1])
        out.append({"source": "daily panel", "store_id": s["store_id"], "country": s["country"], "platform": s["platform"],
                    "class": cls, "window": f"{dates[0]}..{dates[-1]} ({len(dates)} days with data)", **info})
    p, pdates = page_rows()
    for _, s in pq[pq["active"].astype(str).str.lower() == "true"].iterrows():
        g = p[p["store_id"] == s["store_id"]].assign(status="")
        if g.empty:
            cls, info = "broken", {"reads": 0}
        else:
            cls, info = classify(g, None)
            lastread = g[g["date"] == g["date"].max()]
            if lastread["qty"].notna().sum() == 0:
                cls = "broken"
        out.append({"source": "weekly product pages", "store_id": s["store_id"], "country": s["country"],
                    "platform": s["platform"], "class": cls, "window": f"{pdates[0]}..{pdates[-1]}", **info})
    a = pd.DataFrame(out)
    a.to_csv(D / "indie_panel_audit.csv", index=False)
    pd.set_option("display.width", 250)
    print(a.groupby(["source", "class"]).size().unstack(0).fillna(0).astype(int).to_string())
    cols = ["source", "store_id", "country", "class", "reads", "paints_with_count", "falls", "paints_falling", "units_fallen",
            "units_risen", "last_read"]
    print(a[a["class"].isin(["moving", "erratic", "broken", "frozen", "sparse", "capped"])][[c for c in cols if c in a]].to_string(index=False))


if __name__ == "__main__":
    main()
