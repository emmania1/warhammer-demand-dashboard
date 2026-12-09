"""
keepa_top100_weekly.py — how many Games Workshop items sit in Amazon's hobby/tabletop top 100, daily (weekly until 9 Dec 2026).

  python scripts/keepa_top100_weekly.py snapshot        # daily (GitHub Action, through 12 Jan 2027): save today's top 100
  python scripts/keepa_top100_weekly.py basket-history  # one-off: basket items in the top 100, Jun 2025 → now (cached data, 0 tokens)

Charts read (Keepa /bestsellers, sub-category rank list, 50 tokens each):
  amazon.co.uk  364159031  Toys & Games > Games & Accessories > Tabletop & Miniature Gaming
  amazon.com    166111011  Arts, Crafts & Sewing > Model & Hobby Building > Model Kits > Figure Kits
amazon.com has no "Tabletop & Miniature Gaming" under Toys & Games (checked 8 Dec 2026); GW's US listings are ranked
in Figure Kits, so that is the closest US hobby chart. Brand/title per ASIN is looked up once (1 token) and kept in
config/keepa_asin_brands.csv, so later days only pay for new entrants. Budget ≈ 100 tokens/day + a few lookups.

Outputs: data/jan12/online_amazon_top100_snapshots.csv  one row per (date, marketplace, rank, asin); earlier days kept
         data/jan12/online_amazon_top100_daily.csv      GW items in the top 100 per day
         data/jan12/online_amazon_top100_weekly.csv     per Mon-Sun week: average daily GW count, best GW rank, days used
Amazon is a small share of GW sales and Q4 toys crowd these charts: direction only, not sales.
"""
import os, re, sys, json, time, datetime as dt
from pathlib import Path
import requests, pandas as pd
sys.path.insert(0, str(Path(__file__).parent)); import net_retry  # noqa: E402,F401  (survive Wi-Fi drops)

ROOT = Path(__file__).parent.parent
OUT = ROOT / "data" / "jan12"
BRANDS = ROOT / "config" / "keepa_asin_brands.csv"
SNAP, WEEKLY = OUT / "online_amazon_top100_snapshots.csv", OUT / "online_amazon_top100_weekly.csv"
DAILY = OUT / "online_amazon_top100_daily.csv"
CHARTS = {2: ("amazon.co.uk", 364159031, "Tabletop & Miniature Gaming"),
          1: ("amazon.com", 166111011, "Figure Kits")}
GW = re.compile(r"(?i)games workshop|citadel|warhammer|forge world|black library")
today = str(dt.date.today())


def key():
    if os.environ.get("KEEPA_API_KEY"):
        return os.environ["KEEPA_API_KEY"]
    return next(l.split("=", 1)[1].strip() for l in open(ROOT / ".env") if l.startswith("KEEPA_API_KEY"))


def wait_for(need):
    while True:
        t = requests.get("https://api.keepa.com/token", params={"key": key()}, timeout=30).json()
        if t.get("tokensLeft", 0) >= need:
            return
        wait = (need - t.get("tokensLeft", 0)) * 60 + 5
        print(f"  waiting {wait // 60} min for Keepa tokens ({t.get('tokensLeft')} left, need {need})", flush=True)
        time.sleep(wait)


def brands(asins, domain):
    have = pd.read_csv(BRANDS, dtype=str, keep_default_na=False) if BRANDS.exists() else \
        pd.DataFrame(columns=["domain", "asin", "brand", "manufacturer", "title", "looked_up"])
    known = set(have.loc[have["domain"] == str(domain), "asin"])
    new = [a for a in asins if a not in known]
    rows = []
    for i in range(0, len(new), 20):
        chunk = new[i:i + 20]
        wait_for(len(chunk))
        r = requests.get("https://api.keepa.com/product", timeout=120,
                         params={"key": key(), "domain": domain, "asin": ",".join(chunk)}).json()
        if r.get("error"):
            raise SystemExit(f"Keepa error: {r['error']}")
        for p in r.get("products") or []:
            rows.append({"domain": str(domain), "asin": p["asin"], "brand": p.get("brand") or "",
                         "manufacturer": p.get("manufacturer") or "", "title": (p.get("title") or "")[:150], "looked_up": today})
        print(f"  {CHARTS[domain][0]}: looked up {len(chunk)} new ASINs · {r.get('tokensLeft')} tokens left", flush=True)
    if rows:
        have = pd.concat([have, pd.DataFrame(rows)], ignore_index=True)
        BRANDS.parent.mkdir(exist_ok=True)
        have.to_csv(BRANDS, index=False)
    return have[have["domain"] == str(domain)].set_index("asin")


def snapshot():
    rows = []
    for domain, (mkt, cat, name) in CHARTS.items():
        wait_for(50)
        r = requests.get("https://api.keepa.com/bestsellers", timeout=120,
                         params={"key": key(), "domain": domain, "category": cat, "range": 0, "sublist": 1}).json()
        if r.get("error"):
            raise SystemExit(f"Keepa error: {r['error']}")
        bl = r.get("bestSellersList") or {}
        top = (bl.get("asinList") or [])[:100]
        list_time = (dt.datetime(2011, 1, 1) + dt.timedelta(minutes=bl.get("lastUpdate", 0))).isoformat(timespec="minutes")
        print(f"  {mkt} {name}: {len(top)} ASINs (Keepa list updated {list_time} UTC) · {r.get('tokensLeft')} tokens left", flush=True)
        b = brands(top, domain)
        for i, a in enumerate(top, 1):
            info = b.loc[a] if a in b.index else {}
            text = " ".join(str(info.get(c, "")) for c in ("brand", "manufacturer", "title"))
            rows.append({"date": today, "marketplace": mkt, "chart": name, "category_id": cat, "rank": i, "asin": a,
                         "brand": info.get("brand", ""), "title": info.get("title", ""),
                         "is_games_workshop": bool(GW.search(text)), "keepa_list_updated_utc": list_time})
    new = pd.DataFrame(rows)
    if SNAP.exists():
        old = pd.read_csv(SNAP, dtype=str, keep_default_na=False)
        new = pd.concat([old[old["date"] != today], new.astype(str)], ignore_index=True)
    new.to_csv(SNAP, index=False)
    s = new.assign(gw=new["is_games_workshop"].astype(str) == "True")
    w = s.groupby(["date", "marketplace", "chart"]).agg(
        items_in_list=("asin", "size"), gw_items_in_top100=("gw", "sum"),
        gw_items_in_top10=("gw", lambda x: int(x[s.loc[x.index, "rank"].astype(int) <= 10].sum())),
        best_gw_rank=("rank", lambda x: min((int(r) for r, g in zip(x, s.loc[x.index, "gw"]) if g), default=None))).reset_index()
    w.to_csv(DAILY, index=False)
    # weekly = average of the daily counts (Mon-Sun weeks), best GW rank that week, and days that went in.
    # Week-on-week comparisons should use these averages, not single days.
    w["week_start"] = pd.to_datetime(w["date"]).dt.to_period("W-SUN").dt.start_time.dt.date.astype(str)
    wk = w.groupby(["week_start", "marketplace", "chart"]).agg(
        days=("date", "nunique"), avg_gw_items_in_top100=("gw_items_in_top100", "mean"),
        avg_gw_items_in_top10=("gw_items_in_top10", "mean"), best_gw_rank=("best_gw_rank", "min"),
        min_gw_items_in_top100=("gw_items_in_top100", "min"), max_gw_items_in_top100=("gw_items_in_top100", "max")).reset_index()
    for c in ("avg_gw_items_in_top100", "avg_gw_items_in_top10"):
        wk[c] = wk[c].round(1)
    wk = wk.sort_values(["marketplace", "week_start"])
    wk["wow_change_avg_gw_items"] = wk.groupby("marketplace")["avg_gw_items_in_top100"].diff().round(1)
    wk.to_csv(WEEKLY, index=False)
    print(w[w["date"] == today].drop(columns="week_start").to_string(index=False))
    print(wk.tail(4).to_string(index=False))


def basket_history():
    """Basket items (online_amazon_basket_asins.csv) with a weekly median sub-category rank ≤ 100, Jun 2025 → now.
    Uses the Keepa search responses already cached on 8 Dec 2026 (no tokens)."""
    sys.path.insert(0, str(Path(__file__).parent))
    import keepa_jan12 as k
    picks = pd.read_csv(OUT / "online_amazon_basket_asins.csv", dtype=str)
    prods = {}
    for f in (ROOT / "data" / "keepa_cache").glob("search_*_2026-12-08.json"):
        dom = int(f.name.split("_")[1])
        for p in json.load(open(f)):
            prods[(k.DOMAINS[dom][0], p["asin"])] = p
    rows = []
    for _, r in picks.iterrows():
        p = prods.get((r["marketplace"], r["asin"]))
        sub, arr = k.tabletop_rank(p) if p else ("", None)
        if not arr:
            continue
        s = k.series([arr], 0)
        d = k.daily(s, "2025-06-01", str(dt.date.today()))
        d = d.where(d > 0)
        d.index = d.index.tz_localize(None)
        wk = d.groupby(d.index.to_period("W-SUN").start_time.date).median()
        for week, v in wk.items():
            rows.append({"marketplace": r["marketplace"], "asin": r["asin"], "week_start": str(week), "sub_category": sub,
                         "median_rank": v})
    a = pd.DataFrame(rows)
    h = a.groupby(["marketplace", "week_start"]).agg(
        basket_items_with_rank=("median_rank", lambda x: int(x.notna().sum())),
        basket_items_in_top100=("median_rank", lambda x: int((x <= 100).sum()))).reset_index()
    h["note"] = ("Basket items only (42 GW products picked 8 Dec 2026), not every GW item. Q4 toys crowd the chart, so "
                 "compare Nov-Dec 2026 with Nov-Dec 2025 rather than with Jun-Sep. Some basket items did not exist in 2025 "
                 "(e.g. 2026 starter set), so the 2025 count covers fewer products. Rank = weekly median of Keepa's "
                 "sub-category rank (UK: Tabletop & Miniature Gaming; US: Figure Kits or similar).")
    h.to_csv(OUT / "online_amazon_top100_basket_history.csv", index=False)
    pd.set_option("display.width", 200)
    for mkt in h["marketplace"].unique():
        x = h[h["marketplace"] == mkt]
        print(mkt, " ".join(f"{w[5:]}:{n}/{m}" for w, n, m in zip(x["week_start"], x["basket_items_in_top100"], x["basket_items_with_rank"])))


if __name__ == "__main__":
    {"snapshot": snapshot, "basket-history": basket_history}[sys.argv[1]]()
