"""
keepa_jan12.py — Amazon history from Keepa for the Jan 12 set-up (needs KEEPA_API_KEY in .env).

  python scripts/keepa_jan12.py armageddon   # both Armageddon boxes, amazon.com + amazon.co.uk
  python scripts/keepa_jan12.py basket       # ~30 GW ASINs: weekly Best Seller Rank since June

Token-aware: the plan refills 1 token/minute (60 max); each product costs 1 token (+2 with buy box
history). Raw responses are cached in data/keepa_cache/ (git-ignored) so re-runs cost nothing.

Keepa series used (csv index): 0 Amazon price · 1 lowest new 3rd-party offer · 3 Best Seller Rank (main
category) · 11 number of new offers · 18 Buy Box price incl. shipping; buyBoxSellerIdHistory for the seller.
Amazon is a small share of GW sales: read these as direction, not a revenue proxy.
"""
import os, re, sys, json, time, datetime as dt
from pathlib import Path
import requests, pandas as pd
sys.path.insert(0, str(Path(__file__).parent)); import net_retry  # noqa: E402,F401  (survive Wi-Fi drops)

ROOT = Path(__file__).parent.parent
OUT, CACHE = ROOT / "data" / "jan12", ROOT / "data" / "keepa_cache"
DOMAINS = {1: ("amazon.com", "USD"), 2: ("amazon.co.uk", "GBP")}
AMAZON_SELLERS = {"ATVPDKIKX0DER": "Amazon", "A3P5ROKL5A1OLE": "Amazon"}
KEEPA_EPOCH = dt.datetime(2011, 1, 1, tzinfo=dt.timezone.utc)
START = "2026-06-20"

ARMAGEDDON = {   # asin: (product, listing, list price {domain: price})
    "B0H3HSYVBD": ("Warhammer 40,000: Armageddon (launch box)", "Games Workshop listing (primary)", {1: 295, 2: 185}),
    "B0H4VZQMZP": ("Warhammer 40,000: Armageddon (launch box)", "second listing, GW code 40-01", {1: 295, 2: 185}),
    "B0H46HPLKQ": ("Warhammer 40,000: Armageddon (launch box)", "third-party listing", {1: 295, 2: 185}),
    "B0HTCJWZQT": ("Kill Team: Armageddon", "Games Workshop listing (UK only)", {1: 240, 2: 150}),
    "B0HTY5R874": ("Kill Team: Armageddon", "third-party listing (US only)", {1: 240, 2: 150}),
}


def key():
    if os.environ.get("KEEPA_API_KEY"):                       # GitHub Actions secret
        return os.environ["KEEPA_API_KEY"]
    return next(l.split("=", 1)[1].strip() for l in open(ROOT / ".env") if l.startswith("KEEPA_API_KEY"))


def fetch(asins, domain, buybox=False, tag=""):
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"{tag}_{domain}_{dt.date.today()}.json"
    if f.exists():
        return json.load(open(f))
    prods = []
    for i in range(0, len(asins), 20):
        chunk = asins[i:i + 20]
        need = len(chunk) * (3 if buybox else 1)
        while True:
            t = requests.get("https://api.keepa.com/token", params={"key": key()}, timeout=30).json()
            if t.get("tokensLeft", 0) >= need:
                break
            wait = (need - t.get("tokensLeft", 0)) * 60 + 5
            print(f"  waiting {wait // 60} min for Keepa tokens ({t.get('tokensLeft')} left, need {need})")
            time.sleep(wait)
        r = requests.get("https://api.keepa.com/product", timeout=180, params={
            "key": key(), "domain": domain, "asin": ",".join(chunk), "history": 1, "stats": 180,
            **({"buybox": 1} if buybox else {})}).json()
        if r.get("error"):
            raise SystemExit(f"Keepa error: {r['error']}")
        prods += r.get("products", [])
        print(f"  {DOMAINS[domain][0]}: {len(chunk)} products · {r.get('tokensConsumed')} tokens · {r.get('tokensLeft')} left")
    json.dump(prods, open(f, "w"))
    return prods


def series(csv, idx, step=2):
    a = (csv or [])[idx] if csv and idx < len(csv) else None
    if not a:
        return pd.Series(dtype=float)
    t = [KEEPA_EPOCH + dt.timedelta(minutes=a[i]) for i in range(0, len(a), step)]
    v = [a[i + 1] for i in range(0, len(a), step)]
    return pd.Series(v, index=pd.DatetimeIndex(t)).sort_index()


def daily(s, start, end, price=False):
    """Value in force at the end of each day (Keepa stores changes only). -1 = no offer / no data."""
    days = pd.date_range(start, end, freq="D", tz="UTC")
    if s.empty:
        return pd.Series(index=days, dtype=float)
    s = s[~s.index.duplicated(keep="last")]
    out = s.reindex(s.index.union(days + pd.Timedelta(hours=23, minutes=59))).ffill().reindex(days + pd.Timedelta(hours=23, minutes=59))
    out.index = days
    out = out.where(out >= 0)
    return out / 100 if price else out


def armageddon():
    end = str(dt.date.today())
    rows = []
    for dom, (mkt, cur) in DOMAINS.items():
        for p in fetch(list(ARMAGEDDON), dom, buybox=True, tag="armageddon"):
            if not p.get("csv"):
                continue
            product, listing, lp = ARMAGEDDON[p["asin"]]
            csv = p["csv"]
            d = pd.DataFrame({"amazon_price": daily(series(csv, 0), START, end, True),
                              "lowest_3p_new_price": daily(series(csv, 1), START, end, True),
                              "best_seller_rank": daily(series(csv, 3), START, end),
                              "new_offers": daily(series(csv, 11), START, end),
                              "buy_box_price": daily(series(csv, 18, 3), START, end, True)})
            bb = p.get("buyBoxSellerIdHistory") or []
            bbs = pd.Series([AMAZON_SELLERS.get(x, "none" if x in ("-1", "-2") else "3rd party")
                             for x in bb[1::2]], index=pd.DatetimeIndex(
                             [KEEPA_EPOCH + dt.timedelta(minutes=int(x)) for x in bb[0::2]]), dtype=object) if bb else pd.Series(dtype=object)
            if len(bbs):
                bbs = bbs[~bbs.index.duplicated(keep="last")].sort_index()
                idx = d.index + pd.Timedelta(hours=23, minutes=59)
                d["buy_box_seller"] = bbs.reindex(bbs.index.union(idx)).ffill().reindex(idx).values
            d["list_price"] = lp[dom]
            ref = d["buy_box_price"].fillna(d["amazon_price"]).fillna(d["lowest_3p_new_price"])
            d["price_vs_list_pct"] = ((ref / lp[dom] - 1) * 100).round(1)
            d["flag"] = pd.cut(d["price_vs_list_pct"], [-1000, -15, -0.5, 0.5, 15, 1000],
                               labels=["discounted >15%", "below list", "at list", "above list", "above list >15%"]).astype(str).replace("nan", "")
            d.insert(0, "date", d.index.date.astype(str))
            d.insert(1, "marketplace", mkt); d.insert(2, "currency", cur)
            d.insert(3, "asin", p["asin"]); d.insert(4, "product", product); d.insert(5, "listing", listing)
            d["bsr_category"] = next((c["name"] for c in (p.get("categoryTree") or [])[:1]), "")
            rows.append(d)
    a = pd.concat(rows, ignore_index=True)
    OUT.mkdir(parents=True, exist_ok=True)
    a.to_csv(OUT / "armageddon_amazon_daily.csv", index=False)
    a["week_start"] = pd.to_datetime(a["date"]).dt.to_period("W-SUN").dt.start_time.dt.date.astype(str)
    w = a.groupby(["marketplace", "asin", "product", "listing", "week_start"]).agg(
        amazon_price=("amazon_price", "median"), lowest_3p_new_price=("lowest_3p_new_price", "median"),
        buy_box_price=("buy_box_price", "median"), list_price=("list_price", "first"),
        price_vs_list_pct=("price_vs_list_pct", "median"), best_seller_rank=("best_seller_rank", "median"),
        new_offers=("new_offers", "median"),
        days_buy_box_amazon=("buy_box_seller", lambda x: int((x == "Amazon").sum()) if x.notna().any() else None),
        days_amazon_in_stock=("amazon_price", lambda x: int(x.notna().sum()))).reset_index()
    w.to_csv(OUT / "armageddon_amazon_weekly.csv", index=False)
    print(f"✓ {len(a)} daily rows, {len(w)} weekly rows → data/jan12/armageddon_amazon_*.csv")
    return a


# ── Basket: ~30 GW products per marketplace, weekly Best Seller Rank since June ─────────────────
# Picked from Keepa product search (10 tokens per page, returns full history), Games Workshop brand only,
# the best-selling matches by current rank. Selection is by today's rank, so the basket leans to products
# that are selling now (survivor bias) — read the weekly series for direction.
BASKET = [  # (group, search term, how many, title must match, title must not match)
    ("starter set", "Warhammer 40,000 starter set", 3, r"(?i)(starter|introductory|recruit|command|elite|ultimate).*set|set.*(starter|introductory)", r"(?i)paint|kill team|age of sigmar|horus heresy|underworlds|tool|clipper"),
    ("combat patrol", "Warhammer 40,000 Combat Patrol", 10, r"(?i)combat patrol", r"(?i)age of sigmar|spearhead"),
    ("paint", "Citadel paint", 10, r"(?i)\b(base|layer|shade|contrast|technical|dry)\b", r"(?i)\bset\b|brush|spray|primer|case|mega|handle|tools?\b"),
    ("codex", "Warhammer 40,000 Codex Space Marines", 1, r"(?i)codex.*space marines|space marines.*codex", r"(?i)supplement|blood angels|dark angels|space wolves|black templars|chaos|grey knights|v\.9|9th"),
    ("codex", "Warhammer 40,000 Codex Orks", 1, r"(?i)codex\W+orks\b|\borks\W+codex", r"(?i)v\.9|9th|chaos|space marines"),
]
GW_BRANDS = ("games workshop", "citadel", "warhammer")


def search(term, domain):
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"search_{domain}_{re.sub(r'[^a-z0-9]+', '-', term.lower())}_{dt.date.today()}.json"
    if f.exists():
        return json.load(open(f))
    while True:
        t = requests.get("https://api.keepa.com/token", params={"key": key()}, timeout=30).json()
        if t.get("tokensLeft", 0) >= 10:
            break
        wait = (10 - t.get("tokensLeft", 0)) * 60 + 5
        print(f"  waiting {wait // 60} min for Keepa tokens"); time.sleep(wait)
    r = requests.get("https://api.keepa.com/search", timeout=180, params={
        "key": key(), "domain": domain, "type": "product", "term": term, "page": 0, "stats": 180, "history": 1}).json()
    if r.get("error"):
        raise SystemExit(f"Keepa error: {r['error']}")
    prods = r.get("products") or []
    json.dump(prods, open(f, "w"))
    print(f"  {DOMAINS[domain][0]} search '{term}': {len(prods)} products · {r.get('tokensLeft')} tokens left")
    return prods


def current_rank(p):
    st = (p.get("stats") or {}).get("current") or []
    return st[3] if len(st) > 3 and st[3] and st[3] > 0 else 10 ** 9


def tabletop_rank(p):
    """Rank in the 'Tabletop & Miniature Gaming' (UK) / closest hobby sub-category Keepa tracks."""
    tree = {c["catId"]: c["name"] for c in (p.get("categoryTree") or [])}
    for cid, a in (p.get("salesRanks") or {}).items():
        if int(cid) != p.get("salesRankReference") and re.search(r"(?i)tabletop|miniature|figure kits|model kits", tree.get(int(cid), "")):
            return tree.get(int(cid)), a
    return "", None


def basket():
    end = str(dt.date.today())
    rows, picks = [], []
    for dom, (mkt, _) in DOMAINS.items():
        seen = set()
        for group, term, n, must, mustnot in BASKET:
            cands = [p for p in search(term, dom)
                     if p.get("asin") not in seen and re.search(must, p.get("title") or "")
                     and not re.search(mustnot, p.get("title") or "")
                     and any(b in (p.get("brand") or "").lower() or b in (p.get("manufacturer") or "").lower() for b in GW_BRANDS)]
            for p in sorted(cands, key=current_rank)[:n]:
                seen.add(p["asin"])
                cat = next((c["name"] for c in (p.get("categoryTree") or [])[:1]), "")
                sub, sub_a = tabletop_rank(p)
                picks.append({"marketplace": mkt, "group": group, "asin": p["asin"], "title": p.get("title"),
                              "bsr_category": cat, "sub_category": sub, "rank_now": current_rank(p) if current_rank(p) < 10 ** 9 else ""})
                d = pd.DataFrame({"best_seller_rank": daily(series(p.get("csv"), 3), START.replace("06-20", "06-01"), end)})
                if sub_a:
                    d["sub_category_rank"] = daily(series([sub_a], 0), START.replace("06-20", "06-01"), end)
                d["date"] = d.index.date.astype(str)
                d["marketplace"], d["group"], d["asin"], d["title"] = mkt, group, p["asin"], (p.get("title") or "")[:90]
                d["bsr_category"], d["sub_category"] = cat, sub
                rows.append(d)
    a = pd.concat(rows, ignore_index=True)
    pd.DataFrame(picks).to_csv(OUT / "online_amazon_basket_asins.csv", index=False)
    a["week_start"] = pd.to_datetime(a["date"]).dt.to_period("W-SUN").dt.start_time.dt.date.astype(str)
    w = a.groupby(["marketplace", "group", "asin", "title", "bsr_category", "sub_category", "week_start"]).agg(
        best_seller_rank=("best_seller_rank", "median"),
        sub_category_rank=("sub_category_rank", "median") if "sub_category_rank" in a else ("best_seller_rank", "size"),
        days_with_rank=("best_seller_rank", lambda x: int(x.notna().sum()))).reset_index()
    w.to_csv(OUT / "online_amazon_basket_bsr_weekly.csv", index=False)
    # basket index: median rank across products with a rank that week, and how many sit in the hobby top 100
    # Each product's rank vs its own June base (same product, same category), so products whose rank starts
    # later or sits in another Amazon category don't shift the index. <1 = selling better than in June.
    base = w[w["week_start"] < "2026-07-01"].groupby(["marketplace", "asin"])["best_seller_rank"].median().rename("june_rank")
    w = w.join(base, on=["marketplace", "asin"])
    w["rank_vs_june"] = w["best_seller_rank"] / w["june_rank"]
    idx = w.groupby(["marketplace", "week_start"]).agg(
        products_ranked=("best_seller_rank", lambda x: int(x.notna().sum())),
        products_in_index=("rank_vs_june", lambda x: int(x.notna().sum())),
        median_rank_vs_june=("rank_vs_june", "median"),
        median_bsr=("best_seller_rank", "median"),
        basket_items_in_hobby_top100=("sub_category_rank", lambda x: int((x <= 100).sum()))).reset_index()
    idx.to_csv(OUT / "online_amazon_basket_weekly_index.csv", index=False)
    print(f"✓ {len(picks)} basket ASINs · weekly BSR → data/jan12/online_amazon_basket_*.csv")


if __name__ == "__main__":
    {"armageddon": armageddon, "basket": basket}[sys.argv[1]]()
