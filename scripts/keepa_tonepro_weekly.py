"""keepa_tonepro_weekly.py — Tone Pro on Amazon through Christmas (Task 9). Mondays, ~20 Keepa tokens.
The 10 best-ranked Games Workshop Tone/Tech Pro listings on 9 Dec 2026 (5 per marketplace, from Keepa search).
All are sold by third parties only (Amazon itself sells none); prices ~60-160% above GW list (£4.10 / $6.75 a pot).
Keepa keeps history, so each run rebuilds the full weekly series from 20 Oct 2026 (end-of-week values):
sales rank (main category), Tabletop & Miniature Gaming sub-rank (UK), review count, lowest new price, new offers.
Amazon is a small share of GW sales and this is a third-party resale channel: read as direction only.
  python scripts/keepa_tonepro_weekly.py  ->  data/jan12/amazon_tonepro_weekly.csv"""
import re, sys, datetime as dt
from pathlib import Path
import requests, pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import keepa_jan12 as k

START = "2026-10-20"
LIST = {1: 6.75, 2: 4.10}
WATCH = {2: ["B0HKL41JM7", "B0HKLFJGWG", "B0HKL1ZVSM", "B0HKL224P1", "B0HKKYV8J5"],   # UK: Blackstone Void 5,
                                                                                      # Hawkshroud Yellow 3, Tech Pro Shading
                                                                                      # Medium, Bloodtoof Red 3, Blackstone Void 1
         1: ["B0HKL41JM7", "B0HKKYV8J5", "B0HKLFJGWG", "B0HKLH92GX", "B0HKLHQHLP"]}   # US: Blackstone Void 5 & 1,
                                                                                      # Hawkshroud Yellow 3, Bloodtoof Red 4, Ultramar Blue 3


def fetch(asins, dom):
    import time
    while (t := requests.get("https://api.keepa.com/token", params={"key": k.key()}, timeout=30).json()).get("tokensLeft", 0) < 2 * len(asins):
        print(f"  waiting for Keepa tokens ({t.get('tokensLeft')} left)", flush=True); time.sleep(120)
    r = requests.get("https://api.keepa.com/product", timeout=180, params={
        "key": k.key(), "domain": dom, "asin": ",".join(asins), "history": 1, "rating": 1}).json()
    if r.get("error"):
        raise SystemExit(f"Keepa error: {r['error']}")
    print(f"  {k.DOMAINS[dom][0]}: {len(asins)} products · {r.get('tokensConsumed')} tokens · {r.get('tokensLeft')} left")
    return r.get("products") or []


def main():
    end = str(dt.date.today())
    rows = []
    for dom, asins in WATCH.items():
        for p in fetch(asins, dom):
            csv = p.get("csv") or []
            tree = {c["catId"]: c["name"] for c in (p.get("categoryTree") or [])}
            sub = next(((tree.get(int(c)), v) for c, v in (p.get("salesRanks") or {}).items()
                        if re.search(r"(?i)tabletop|miniature", tree.get(int(c), ""))), ("", []))
            d = pd.DataFrame({"sales_rank": k.daily(k.series(csv, 3), START, end),
                              "sub_rank": k.daily(k.series([sub[1]], 0), START, end),     # salesRanks: [t, v, t, v ...]
                              "reviews": k.daily(k.series(csv, 17), START, end),
                              "lowest_new_price": k.daily(k.series(csv, 1), START, end, True),
                              "new_offers": k.daily(k.series(csv, 11), START, end)})
            d["week_start"] = d.index.to_period("W-SUN").start_time.date.astype(str)
            w = d.groupby("week_start").last().reset_index()            # end-of-week value
            w.insert(1, "marketplace", k.DOMAINS[dom][0]); w.insert(2, "asin", p["asin"])
            w.insert(3, "title", re.sub(r"^Games Workshop - Warhammer\W+", "", p.get("title") or "")[:60])
            w["sub_category"] = sub[0]
            w["price_vs_list_pct"] = ((w["lowest_new_price"] / LIST[dom] - 1) * 100).round(0)
            w["amazon_sells"] = bool(k.series(csv, 0).loc[lambda s: s > 0].size and k.daily(k.series(csv, 0), end, end).notna().any())
            rows.append(w)
    out = pd.concat(rows, ignore_index=True)
    out.to_csv(k.OUT / "amazon_tonepro_weekly.csv", index=False)
    last = out[out["week_start"] == out["week_start"].max()]
    print(last[["marketplace", "title", "sales_rank", "sub_rank", "reviews", "lowest_new_price", "new_offers"]].to_string(index=False))


if __name__ == "__main__":
    main()
