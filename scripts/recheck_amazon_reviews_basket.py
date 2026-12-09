"""recheck_amazon_reviews_basket.py — Task 11 recheck of new Amazon reviews on the Jan 12 basket (0 Keepa tokens).
ONE method: per ASIN, Keepa's raw COUNT_REVIEWS history (csv index 17, from the 9 Dec 2026 pull cached in
data/keepa_cache/reviews_<domain>_2026-12-09.json), value in force at 23:59 UTC on the last day of the period minus the
value in force at 23:59 UTC on the last day before it. Exact month boundaries: Jun-Aug = 1 Jun-31 Aug, Sep-Nov = 1 Sep-30 Nov.
Same ASINs in both years: kept only if all four boundary values exist (31 May 2025 ... 30 Nov 2026). Negative changes
(Amazon removing/merging reviews) are kept, not clipped. Armageddon / Kill Team excluded (not on sale in 2025).
  python scripts/recheck_amazon_reviews_basket.py  ->  data/jan12/amazon_reviews_basket_recheck.csv (+ _asins.csv)"""
import sys, json, datetime as dt
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import keepa_jan12 as k

PERIODS = {"Jun-Aug": ("06-01", "08-31"), "Sep-Nov": ("09-01", "11-30")}
YEARS = (2025, 2026)


def at(s, day):
    """value in force at 23:59 UTC on `day` (None if no value yet / -1)."""
    t = pd.Timestamp(f"{day} 23:59", tz="UTC")
    x = s[s.index <= t]
    return None if x.empty or x.iloc[-1] < 0 else float(x.iloc[-1])


def main():
    basket = pd.read_csv(k.OUT / "online_amazon_basket_asins.csv", dtype=str)
    rows, gaps = [], []
    for dom, (mkt, _) in k.DOMAINS.items():
        prods = {p["asin"]: p for p in json.load(open(k.CACHE / f"reviews_{dom}_2026-12-09.json"))}
        for _, b in basket[basket["marketplace"] == mkt].iterrows():
            p = prods.get(b["asin"])
            s = k.series(p.get("csv"), 17) if p else pd.Series(dtype=float)
            r = {"marketplace": mkt, "group": b["group"], "asin": b["asin"], "title": b["title"][:70],
                 "first_review_point": s.index.min().date().isoformat() if len(s) else ""}
            for per, (a, z) in PERIODS.items():
                for y in YEARS:
                    before = (pd.Timestamp(f"{y}-{a}") - pd.Timedelta(days=1)).date().isoformat()
                    v0, v1 = at(s, before), at(s, f"{y}-{z}")
                    r[f"{per} {y}"] = (v1 - v0) if v0 is not None and v1 is not None else None
                    # missing data: weeks (Mon-Sun, overlapping the period) where no review value is in force
                    wk = pd.date_range(f"{y}-{a}", f"{y}-{z}", freq="D")
                    miss_days = sum(at(s, d.date().isoformat()) is None for d in wk)
                    weeks = pd.Series(wk).dt.to_period("W-SUN").nunique()
                    miss_weeks = pd.Series([d for d in wk if at(s, d.date().isoformat()) is None]).dt.to_period("W-SUN").nunique() if miss_days else 0
                    # a gap straddling a boundary: last Keepa point before the boundary and first after are > 30 days apart
                    straddle = []
                    for edge in (before, f"{y}-{z}"):
                        t = pd.Timestamp(f"{edge} 23:59", tz="UTC")
                        pb, pa = s[s.index <= t], s[s.index > t]
                        if len(pb) and len(pa) and (pa.index[0] - pb.index[-1]).days > 30:
                            straddle.append(f"{edge} ({(pa.index[0] - pb.index[-1]).days}d between points)")
                    gaps.append({"marketplace": mkt, "asin": b["asin"], "period": f"{per} {y}", "weeks": weeks,
                                 "weeks_without_review_value": miss_weeks, "gap_straddles_boundary": "; ".join(straddle)})
            r["kept"] = all(r[f"{per} {y}"] is not None for per in PERIODS for y in YEARS)
            r["drop_reason"] = "" if r["kept"] else ("no review history from Keepa" if s.empty else
                                                    f"review history starts {r['first_review_point']} (after 31 May 2025)")
            rows.append(r)
    a = pd.DataFrame(rows)
    a.to_csv(k.OUT / "amazon_reviews_basket_recheck_asins.csv", index=False)
    kept = a[a["kept"]]
    out = []
    for mkt in a["marketplace"].unique():
        for grp in ["ALL"] + sorted(kept["group"].unique()):
            x = kept[(kept["marketplace"] == mkt) & ((kept["group"] == grp) | (grp == "ALL"))]
            if x.empty:
                continue
            for per in PERIODS:
                v25, v26 = x[f"{per} 2025"].sum(), x[f"{per} 2026"].sum()
                out.append({"marketplace": mkt, "group": grp, "period": per, "asins": len(x),
                            "new_reviews_2025": int(v25), "new_reviews_2026": int(v26),
                            "change_pct": round((v26 / v25 - 1) * 100, 1) if v25 else None})
    o = pd.DataFrame(out)
    o["method"] = ("per ASIN: Keepa raw COUNT_REVIEWS in force at 23:59 UTC on last day of period minus last day before; "
                   "same ASINs both years; Armageddon/Kill Team excluded; negatives kept")
    o.to_csv(k.OUT / "amazon_reviews_basket_recheck.csv", index=False)
    g = pd.DataFrame(gaps)
    pd.set_option("display.width", 220)
    print(o.drop(columns="method").to_string(index=False))
    print("\nKept / dropped per market:\n", a.groupby("marketplace")["kept"].agg(["sum", "size"]).to_string())
    print("\nDropped:\n", a[~a["kept"]][["marketplace", "group", "asin", "title", "drop_reason"]].to_string(index=False))
    gk = g.merge(a[["marketplace", "asin", "kept"]])
    print("\nASIN-weeks without a review value (kept ASINs / all ASINs):")
    print(gk.groupby(["marketplace", "period"]).apply(lambda x: f"{x.loc[x.kept, 'weeks_without_review_value'].sum()} / "
          f"{x['weeks_without_review_value'].sum()} of {x['weeks'].sum()}", include_groups=False).to_string())
    st = gk[gk["gap_straddles_boundary"] != ""]
    print("\nGaps (>30 days between Keepa points) straddling a boundary:\n",
          st[["marketplace", "asin", "kept", "period", "gap_straddles_boundary"]].to_string(index=False) if len(st) else "none")
    neg = kept.melt(id_vars=["marketplace", "asin"], value_vars=[f"{p} {y}" for p in PERIODS for y in YEARS]).query("value < 0")
    print("\nNegative period changes (kept):\n", neg.to_string(index=False) if len(neg) else "none")


if __name__ == "__main__":
    main()
