"""
fetch_google_reviews.py — Google Maps review counts for every GW-owned store (config/gw_stores_for_google_reviews.csv,
610 stores from the store finder), via the Apify actor kaix/google-maps-reviews-scraper. Task 6.

  python scripts/fetch_google_reviews.py baseline   # reviews since 2025-01-01, in 4 region batches (one Apify run each)
  python scripts/fetch_google_reviews.py weekly     # only reviews newer than the last pull minus 7 days, one run
  python scripts/fetch_google_reviews.py build      # rebuild the tables from the saved reviews (no Apify)
  python scripts/fetch_google_reviews.py rematch    # re-read finished runs' datasets, redo store matching (no scraping)

Cost (pay per event, Dec 2026): $0.04 per 1,000 reviews + platform compute. The 60-store US test (8 Dec) returned 996
reviews since Jun 2025 for $0.06. Every run is started with maxTotalChargeUsd=1.00 and the script stops if a finished
run cost more than $1. Needs APIFY_TOKEN (.env or environment).

Store match: each review's place carries Google's map coordinates; it is assigned to the nearest store in the list
within 1.5 km (the search URL is centred on that store). Stores with no reviews in the window simply don't appear.
Only place id, review id, date and star rating are kept (no review text or author names).

Outputs: data/jan12/google_reviews_raw.csv.gz              one row per review
         data/jan12/google_reviews_monthly_by_store.csv    place_id, store, country, month, reviews
         data/jan12/google_reviews_same_store_yoy.csv      Jun-Nov 2026 vs Jun-Nov 2025 by country, same stores only
         data/jan12/google_reviews_runs.csv                Apify run id, stores, reviews, cost
A review is not a sale: review volume tracks footfall loosely and Google also filters reviews. Direction only.
"""
import os, re, sys, math, time, datetime as dt
from pathlib import Path
import requests, pandas as pd

ROOT = Path(__file__).parent.parent
OUT = ROOT / "data" / "jan12"
STORES = ROOT / "config" / "gw_stores_for_google_reviews.csv"
RAW, MONTHLY = OUT / "google_reviews_raw.csv.gz", OUT / "google_reviews_monthly_by_store.csv"
YOY, RUNS = OUT / "google_reviews_same_store_yoy.csv", OUT / "google_reviews_runs.csv"
ACTOR = "kaix~google-maps-reviews-scraper"
GW_NAME = re.compile(r"(?i)warhammer|games workshop|ウォーハンマー|战锤|戰鎚|워해머")   # drops malls/shops the search landed on
MAX_USD = 1.00
BATCHES = {"US": ["US"], "GB+IE": ["GB", "IE"],
           "Europe": ["DE", "FR", "ES", "NL", "IT", "PL", "AT", "BE", "SE", "CH", "DK", "FI", "NO", "EH"],
           "AsiaPac+CA": ["AU", "JP", "CA", "CN", "NZ", "KR", "MY", "SG"]}
API = "https://api.apify.com/v2"


def token():
    if os.environ.get("APIFY_TOKEN"):
        return os.environ["APIFY_TOKEN"]
    return next(l.split("=", 1)[1].strip() for l in open(ROOT / ".env") if l.startswith("APIFY_TOKEN="))


def auth():
    return {"Authorization": f"Bearer {token()}"}


def url(s):
    return f"https://www.google.com/maps/search/{requests.utils.quote(s['name']).replace('%20', '+')}/@{s['lat']},{s['lng']},17z"


def run(stores, since, label):
    body = {"urls": [url(s) for _, s in stores.iterrows()], "reviewsNewerThan": since, "sort": "newest",
            "maxReviews": 0, "language": "en", "region": "US", "proxyConfiguration": {"useApifyProxy": True}}
    est = len(stores) * 25 * 0.00004 + len(stores) * 0.0004
    print(f"  {label}: {len(stores)} stores since {since} · est. ~${est:.2f}", flush=True)
    r = requests.post(f"{API}/acts/{ACTOR}/runs", headers=auth(), json=body,
                      params={"maxTotalChargeUsd": MAX_USD}, timeout=60).json()["data"]
    rid = r["id"]
    while True:
        time.sleep(30)
        r = requests.get(f"{API}/actor-runs/{rid}", headers=auth(), timeout=60).json()["data"]
        if r["status"] not in ("READY", "RUNNING"):
            break
        if (r.get("usageTotalUsd") or 0) > MAX_USD:
            requests.post(f"{API}/actor-runs/{rid}/abort", headers=auth(), timeout=60)
            raise SystemExit(f"  {label}: run {rid} passed ${MAX_USD:.2f} — aborted")
    cost = r.get("usageTotalUsd") or 0
    items, off = [], 0
    while True:
        page = requests.get(f"{API}/datasets/{r['defaultDatasetId']}/items", headers=auth(), timeout=120,
                            params={"offset": off, "limit": 5000, "fields": "place,reviewId,publishedAt,rating"}).json()
        items += page
        off += len(page)
        if len(page) < 5000:
            break
    print(f"  {label}: {r['status']} · {len(items)} reviews · ${cost:.3f} · run {rid}", flush=True)
    log = pd.DataFrame([{"date": str(dt.date.today()), "batch": label, "run_id": rid, "status": r["status"],
                         "stores": len(stores), "since": since, "reviews": len(items), "cost_usd": round(cost, 4)}])
    log.to_csv(RUNS, mode="a", header=not RUNS.exists(), index=False)
    if cost > MAX_USD:
        raise SystemExit(f"  stopping: run cost ${cost:.2f} > ${MAX_USD:.2f}")
    return items


def to_rows(items, stores):
    rows, cache = [], {}
    for it in items:
        p = it.get("place") or {}
        uri = p.get("googleMapsUri", "")
        m = re.search(r"@(-?\d+\.\d+),(-?\d+\.\d+)", uri)
        sid, km, la, ln = cache.get(uri, ("", None, None, None))
        if m and uri not in cache:
            la, ln = float(m.group(1)), float(m.group(2))
            d = stores.apply(lambda s: 6371 * math.hypot(math.radians(s["lat"] - la),
                                                         math.radians(s["lng"] - ln) * math.cos(math.radians(la))), axis=1)
            if d.min() <= 1.5:
                s = stores.loc[d.idxmin()]
                sid, km = f"{s['store_id']}|{s['country']}", round(d.min(), 2)   # store ids repeat across countries
            cache[uri] = (sid, km, la, ln)
        rows.append({"review_id": it.get("reviewId"), "published": (it.get("publishedAt") or "")[:10],
                     "rating": it.get("rating"), "place_id": p.get("placeId"), "place_name": p.get("name"),
                     "place_address": p.get("address"), "place_lat": la, "place_lng": ln, "store_uid": sid,
                     "match_km": km, "is_gw_place": bool(GW_NAME.search(p.get("name") or ""))})
    return pd.DataFrame(rows)


def save(new):
    if RAW.exists():
        new = pd.concat([pd.read_csv(RAW, dtype=str, keep_default_na=False), new.astype(str)], ignore_index=True)
    new = new.drop_duplicates("review_id", keep="last")
    new.to_csv(RAW, index=False, compression={"method": "gzip", "mtime": 0})
    return new


def build():
    st = pd.read_csv(STORES, dtype={"store_id": str})
    st["store_uid"] = st["store_id"] + "|" + st["country"]
    r = pd.read_csv(RAW, dtype=str, keep_default_na=False)
    dropped = r[(r["store_uid"] != "") & (r["is_gw_place"] != "True")]
    r = r[(r["store_uid"] != "") & (r["is_gw_place"] == "True") & (r["published"] >= "2025-01-01")].merge(
        st[["store_uid", "store_id", "name", "city", "country"]], on="store_uid")
    r["month"] = r["published"].str[:7]
    m = r.groupby(["place_id", "store_uid", "name", "city", "country", "month"]).size().rename("reviews").reset_index()
    m.rename(columns={"name": "store"}).to_csv(MONTHLY, index=False)
    by = r.groupby("store_uid")
    first = by["published"].min()
    y25 = r[r["published"].str[:4] == "2025"].groupby("store_uid").size()
    same = st.set_index("store_uid")
    same["reviews_2025"] = y25.reindex(same.index).fillna(0).astype(int)
    same["first_review_seen"] = first.reindex(same.index)
    same["same_store"] = same["reviews_2025"] > 0
    w = lambda y: r[r["month"].between(f"{y}-06", f"{y}-11")].groupby("store_uid").size()
    same["jun_nov_2025"] = w(2025).reindex(same.index).fillna(0).astype(int)
    same["jun_nov_2026"] = w(2026).reindex(same.index).fillna(0).astype(int)
    flags = same.reset_index()
    flags[["store_uid", "store_id", "name", "city", "country", "reviews_2025", "first_review_seen", "same_store",
           "jun_nov_2025", "jun_nov_2026"]].to_csv(OUT / "google_reviews_store_flags.csv", index=False)
    s = flags[flags["same_store"]]
    y = s.groupby("country").agg(stores=("store_uid", "size"), reviews_jun_nov_2025=("jun_nov_2025", "sum"),
                                 reviews_jun_nov_2026=("jun_nov_2026", "sum")).reset_index()
    y.loc[len(y)] = ["ALL", y["stores"].sum(), y["reviews_jun_nov_2025"].sum(), y["reviews_jun_nov_2026"].sum()]
    y["yoy_pct"] = (100 * (y["reviews_jun_nov_2026"] / y["reviews_jun_nov_2025"] - 1)).round(1)
    y = y.sort_values("stores", ascending=False)
    y.to_csv(YOY, index=False)
    print(f"  dropped {len(dropped)} reviews of non-GW places: " + ", ".join(dropped["place_name"].value_counts().index[:5]))
    print(f"✓ {r['review_id'].nunique()} reviews matched to {r['store_uid'].nunique()}/{len(st)} stores; "
          f"{(~flags['same_store']).sum()} stores with no 2025 reviews (excluded from same-store)")
    print(y.to_string(index=False))


def main(mode):
    st = pd.read_csv(STORES, dtype={"store_id": str})
    if mode == "build":
        return build()
    if mode == "rematch":    # re-read the saved Apify datasets and redo the store match (dataset reads only)
        RAW.unlink(missing_ok=True)
        for rid in pd.read_csv(RUNS)["run_id"]:
            ds = requests.get(f"{API}/actor-runs/{rid}", headers=auth(), timeout=60).json()["data"]["defaultDatasetId"]
            items, off = [], 0
            while True:
                page = requests.get(f"{API}/datasets/{ds}/items", headers=auth(), timeout=120, params={
                    "offset": off, "limit": 5000, "fields": "place,reviewId,publishedAt,rating"}).json()
                items += page; off += len(page)
                if len(page) < 5000:
                    break
            save(to_rows(items, st)); print(f"  {rid}: {len(items)} reviews")
        return build()
    if mode == "baseline":
        groups = [(lbl, st[st["country"].isin(cc)]) for lbl, cc in BATCHES.items()]
        missing = st[~st["country"].isin(sum(BATCHES.values(), []))]
        if len(missing):
            groups.append(("other", missing))
        since = "2025-01-01"
    else:
        last = pd.read_csv(RUNS)["date"].max()
        since = str(dt.date.fromisoformat(last) - dt.timedelta(days=7))
        groups = [("all", st)]
    for label, g in groups:
        save(to_rows(run(g, since, label), st))
    build()


if __name__ == "__main__":
    main(sys.argv[1])
