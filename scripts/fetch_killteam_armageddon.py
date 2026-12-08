"""
fetch_killteam_armageddon.py — Kill Team: Armageddon (limited edition, GBP 150 / USD 240 / AUD 405;
pre-order 5 Dec 2026, on shelf 19 Dec): available vs sold out, daily, at
  • GW webstore en-GB / en-US / en-AU (public Algolia index, 1 query each)
  • independent panel stores that list it (Shopify product .js, 1 request per store)

  python scripts/fetch_killteam_armageddon.py --discover   # one-off: find the product at each panel store
  python scripts/fetch_killteam_armageddon.py              # daily read of GW + found stores

Discovery reads up to 8 collection lists per store (/collections/<pre-order|new-releases|kill-team…>/products.json;
Shopify robots.txt disallows /search) and caches the product handle in config/killteam_armageddon_stores.csv.
"available" = the store's own buy-button flag (true may be a pre-order). Not sales.

Outputs: data/jan12/armageddon_killteam_daily.csv   one row per (date, source, store)
         data/jan12/armageddon_killteam_flips.csv   each available ↔ sold out change, with date
"""
import re, sys, time, argparse
from datetime import date
from pathlib import Path
import requests, pandas as pd

ROOT = Path(__file__).parent.parent
PANEL = ROOT / "config" / "indie_paint_panel.csv"
STORES = ROOT / "config" / "killteam_armageddon_stores.csv"
DAILY = ROOT / "data" / "jan12" / "armageddon_killteam_daily.csv"
FLIPS = ROOT / "data" / "jan12" / "armageddon_killteam_flips.csv"
H = {"User-Agent": "research-dashboard/1.0 (stock availability study)"}
SKU = "P-268385-60010199083"
ALG = ("M5ZIQZNQ2H", "92c6a8254f9d34362df8e6d96475e5d8")     # GW's public search key (same as fetch_gw_stock.py)
COLLECTIONS = ["pre-order", "pre-orders", "preorders", "preorder", "new-releases", "new-arrivals",
               "kill-team", "warhammer-kill-team"]
MATCH = re.compile(r"kill\s*team\W*armageddon", re.I)
EXCLUDE = re.compile(r"\b(dice|card|tokens?|terrain|sleeves?|book|novel|upgrade)\b", re.I)
DELAY = 2.0
today = str(date.today())


def get(url):
    r = requests.get(url, headers=H, timeout=30)
    time.sleep(DELAY)
    return r


def discover():
    panel = pd.read_csv(PANEL, dtype=str, keep_default_na=False)
    panel = panel[(panel["active"] == "true") & (panel["platform"] == "shopify")]
    rows, n = [], 0
    for _, s in panel.iterrows():
        hit = None
        for col in COLLECTIONS:
            r = get(f"https://{s['domain']}/collections/{col}/products.json?limit=250"); n += 1
            if r.status_code != 200:
                continue
            for p in r.json().get("products", []):
                if MATCH.search(p["title"]) and not EXCLUDE.search(p["title"]):
                    hit = {"collection": col, "handle": p["handle"], "title": p["title"]}
                    break
            if hit:
                break
        rows.append({"store_id": s["store_id"], "store_name": s["store_name"], "country": s["country"],
                     "domain": s["domain"], "found": bool(hit), **(hit or {"collection": "", "handle": "", "title": ""}),
                     "checked_on": today})
        print(f"  {s['store_id']:30} {'found: ' + hit['title'][:50] if hit else '—'}")
    pd.DataFrame(rows).to_csv(STORES, index=False)
    print(f"✓ {sum(r['found'] for r in rows)}/{len(rows)} stores list it · {n} requests → {STORES.relative_to(ROOT)}")


def gw_rows():
    out = []
    for loc, region in (("en-gb", "en-GB"), ("en-us", "en-US"), ("en-au", "en-AU")):
        r = requests.post(f"https://{ALG[0].lower()}-dsn.algolia.net/1/indexes/prod-lazarus-product-{loc}/query",
                          headers={**H, "x-algolia-application-id": ALG[0], "x-algolia-api-key": ALG[1]},
                          json={"query": "Kill Team Armageddon", "hitsPerPage": 20}, timeout=30)
        time.sleep(DELAY)
        hit = next((h for h in r.json().get("hits", []) if h.get("sku") == SKU), None)
        if hit is None:
            out.append({"source": "gw_webstore", "store_id": f"gw_{region}", "country": region, "listed": False})
            continue
        st = hit.get("statusCode", "")
        avail = bool(hit.get("isAvailable")) and st in ("A", "P")
        out.append({"source": "gw_webstore", "store_id": f"gw_{region}", "country": region, "listed": True,
                    "available": avail, "in_stock": hit.get("isInStock"), "preorder": hit.get("isPreOrder"),
                    "status_code": st, "price": hit.get("price"),
                    "state": "pre-order" if avail and hit.get("isPreOrder") else ("available" if avail else "sold out")})
    return out


def store_rows():
    stores = pd.read_csv(STORES, dtype=str, keep_default_na=False)
    out = []
    for _, s in stores[stores["found"] == "True"].iterrows():
        r = get(f"https://{s['domain']}/products/{s['handle']}.js")
        if r.status_code == 404:
            out.append({"source": "indie", "store_id": s["store_id"], "country": s["country"], "listed": False,
                        "state": "delisted (sold out)"})
            continue
        if r.status_code != 200:
            out.append({"source": "indie", "store_id": s["store_id"], "country": s["country"], "listed": None,
                        "state": f"error {r.status_code}"})
            continue
        j = r.json()
        avail = any(v.get("available") for v in j.get("variants", []))
        qty = [v.get("inventory_quantity") for v in j.get("variants", []) if v.get("inventory_quantity") is not None]
        out.append({"source": "indie", "store_id": s["store_id"], "country": s["country"], "listed": True,
                    "available": avail, "price": j.get("price", 0) / 100, "qty": qty[0] if qty else "",
                    "state": "available" if avail else "sold out"})
    return out


def read():
    rows = [dict(r, date=today) for r in gw_rows() + store_rows()]
    new = pd.DataFrame(rows)
    DAILY.parent.mkdir(parents=True, exist_ok=True)
    if DAILY.exists():
        old = pd.read_csv(DAILY, dtype=str, keep_default_na=False)
        new = pd.concat([old[old["date"] != today], new.astype(str)], ignore_index=True)
    cols = ["date", "source", "store_id", "country", "listed", "available", "state", "in_stock", "preorder",
            "status_code", "price", "qty"]
    new = new.reindex(columns=cols).fillna("")
    new.to_csv(DAILY, index=False)
    # flips: state changes between consecutive reads of each store
    d = new[~new["state"].str.startswith("error")].sort_values(["store_id", "date"])
    d["prev_state"], d["prev_date"] = d.groupby("store_id")["state"].shift(), d.groupby("store_id")["date"].shift()
    f = d[d["prev_state"].notna() & (d["state"] != d["prev_state"])]
    f[["store_id", "country", "source", "prev_date", "date", "prev_state", "state"]].rename(
        columns={"date": "flipped_on", "prev_date": "last_read_before"}).to_csv(FLIPS, index=False)
    t = new[new["date"] == today]
    print(f"Kill Team: Armageddon — {today}: " + ", ".join(f"{k} {v}" for k, v in t["state"].value_counts().items())
          + f" · {len(f)} flips logged")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--discover", action="store_true")
    a = ap.parse_args()
    discover() if a.discover else read()
