"""discover_indie_counts.py — Task 14: find more independent stores whose public pages show a real stock number.

Re-runs the discover_indie_shopify.py search (store-finder stockist name → likely domain → Shopify shop with GW paint
collections; broad collection match) against the local store-finder roster (data/gw_storefinder_roster.csv: present
independent stockists ranging Warhammer Pro) for US, GB, CA, AU and DE, plus the three shops the source audit found the
first scan missed (tytongames.com, gamerealm.com, cardrade.com). Then, for each Shopify shop with GW paints, reads up to
4 paint pages with the same reader the weekly product-page step uses (fetch_page_qty_weekly.read_qty) and keeps the shop
only if those pages show a real per-product stock number (≥3 of 4 pages, not all the same value).

Politeness as in the existing fetchers: robots.txt honoured per host; step 1 is ≤2 requests per host (6 hosts in
parallel, never two requests to one host at once); step 2 is one host at a time, 3 s between requests.
Requests use a generic User-Agent for this one-off scan.

Output: data/indie_count_candidates.csv (every Shopify shop with GW paints, and whether it shows counts)
  python scripts/discover_indie_counts.py
"""
import re, sys, json, argparse, threading, concurrent.futures as cf, importlib.util
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(Path(__file__).parent))
import discover_indie_shopify as D

_spec = importlib.util.spec_from_file_location("pq", ROOT / "scripts" / "fetch_page_qty_weekly.py")
PQ = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(PQ)

UA = {"User-Agent": "research-dashboard/1.0 (stock-count discovery; low volume)",
      "Accept": "text/html,application/json;q=0.9,*/*;q=0.8"}
for mod in (D.panel, PQ.panel):
    mod.HEADERS = UA
D.TLDS.update({"AU": [".com.au", ".com"], "DE": [".de", ".com"]})
D.WIDE = True
EXTRA = {"tytongames.com": "US", "gamerealm.com": "US", "cardrade.com": "US"}
OUT = ROOT / "data" / "indie_count_candidates.csv"
KEEP = ROOT / "data" / "private" / "indie_count_keep.json"   # step-1 result, so a restart resumes at step 2
PROBE = ["Base: Abaddon Black", "Base: Mephiston Red", "Layer: Evil Sunz Scarlet", "Base: Macragge Blue",
         "Layer: Ushabti Bone", "Base: Leadbelcher"]


def count_check(host, handles, canon):
    f = D.panel.Fetcher(f"https://{host}")
    rec = {"domain": host}
    try:
        listing = PQ.shopify_listing(f, "|".join(D.pick_targets(handles)), canon)
        rec["paints_listed"] = len(listing)
        rec["tone_pro_listed"] = sum(p.startswith("Tone Pro:") for p in listing)
        probe = [p for p in PROBE if p in listing][:3] + [p for p in sorted(listing) if p.startswith("Tone Pro:")][:1]
        vals, notes = [], []
        for p in probe:
            q, note = PQ.read_qty(f, "shopify", listing[p])
            vals.append(q); notes.append(note or "count")
        got = [v for v in vals if v is not None]
        rec.update(probed=len(probe), counts=len(got), values="|".join("" if v is None else str(v) for v in vals),
                   how=";".join(sorted(set(notes))),
                   shows_counts=bool(len(probe) >= 3 and len(got) >= 3 and len(set(got)) > 1))
        rec["status"] = "ok"
        rec["sample_urls"] = "|".join(listing[p]["url"] for p in probe[:2])
        rec["targets"] = "|".join(D.pick_targets(handles))
    except D.panel.Blocked as e:
        rec["status"] = f"blocked: {e}"
    except Exception as e:
        rec["status"] = f"error: {type(e).__name__}"
    rec["requests"] = f.n
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--countries", default="US,GB,CA,AU,DE")
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--skip-done", default="", help="CSV(s) of shops already checked, comma-separated")
    ap.add_argument("--workers", type=int, default=6, help="shops checked at once (each shop: one request at a time, 3 s apart)")
    args = ap.parse_args()
    out = Path(args.out)
    countries = args.countries.split(",")
    r = pd.read_csv(ROOT / "data" / "gw_storefinder_roster.csv", dtype=str, keep_default_na=False)
    pool = r[(r["kind"] == "indie") & (r["present"] == "true") & r["country"].isin(countries) & r["stock_range"].str.endswith("_T150")]
    # skip only stores already counted (page-count list, or a daily-panel store with counts); availability-only panel
    # stores are re-checked, since their product pages may show a number the collection pages don't
    pq = pd.read_csv(ROOT / "config" / "page_qty_stores.csv", dtype=str)
    known = set(pq["domain"].str.replace("www.", "", regex=False))
    pan = pd.read_csv(ROOT / "config" / "indie_paint_panel.csv", dtype=str)
    counted = pan["qty_shown"].fillna("").str.contains("count") & ~pan["qty_shown"].fillna("").str.startswith("availability")
    known |= set(pan.loc[counted, "domain"].str.replace("www.", "", regex=False))
    for _, s in pan[(pan["platform"] == "shopify") & ~counted].iterrows():
        dom = s["domain"].replace("www.", "")
        if dom not in known:
            EXTRA.setdefault(dom, s["country"])
    guesses = {}
    for _, s in pool.iterrows():
        sl = D.slug(s["name"])
        if len(sl) < 5:
            continue
        for tld in D.TLDS.get(s["country"], [".com"]):
            if sl + tld not in known:
                guesses.setdefault(sl + tld, {"name": s["name"], "city": s["city"], "countryCode": s["country"]})
    for host, c in EXTRA.items():
        guesses.setdefault(host, {"name": host, "city": "", "countryCode": c})
    print(f"{len(pool)} Pro-range stockists ({','.join(countries)}) → {len(guesses)} candidate domains", flush=True)

    keep = {}
    if KEEP.exists():
        keep = json.loads(KEEP.read_text())
        print(f"resuming: {len(keep)} Shopify shops from step 1 ({KEEP.relative_to(ROOT)})", flush=True)
    with cf.ThreadPoolExecutor(12) as ex:   # step 1: ≤2 requests per host, never two at once to the same host
        for i, (host, hs) in enumerate(zip(guesses, ex.map(D.shopify_gw_collections, [] if keep else guesses)), 1):
            if hs and not isinstance(hs, tuple):
                keep[host] = hs
            if i % 250 == 0:
                print(f"  scanned {i}/{len(guesses)} · {len(keep)} Shopify shops with GW collections", flush=True)
    KEEP.parent.mkdir(parents=True, exist_ok=True); KEEP.write_text(json.dumps(keep))
    done = set()
    for f in filter(None, args.skip_done.split(",")):
        if Path(f).exists():
            done |= set(pd.read_csv(f, dtype=str)["domain"])
    todo = [h for h in keep if h not in done]
    print(f"{len(keep)} Shopify shops with GW collections ({len(done & set(keep))} already checked); "
          f"checking {len(todo)} for real stock numbers, {args.workers} shops at a time…", flush=True)

    D.panel.DELAY_S, D.panel.MAX_PAGES = 3.0, 3
    canon = D.panel.load_canon()
    rows, lock = [], threading.Lock()

    def one(host):
        sf = guesses.get(host, {"name": host, "city": "", "countryCode": ""})
        rec = count_check(host, keep[host], canon)
        rec.update(finder_name=sf["name"], finder_city=sf["city"], country=sf["countryCode"])
        with lock:
            rows.append(rec)
            pd.DataFrame(rows).to_csv(out, index=False)
        print(f"  {host:34} {rec.get('status', ''):8} listed={rec.get('paints_listed', 0):3} "
              f"counts={rec.get('counts', 0)}/{rec.get('probed', 0)} {rec.get('values', '')} → {rec.get('shows_counts')}", flush=True)

    with cf.ThreadPoolExecutor(args.workers) as ex:
        list(ex.map(one, todo))
    d = pd.DataFrame(rows)
    print(f"\n✓ {int(d.get('shows_counts', pd.Series(dtype=bool)).fillna(False).sum())} of {len(d)} shops show real counts → {out}")


if __name__ == "__main__":
    main()
