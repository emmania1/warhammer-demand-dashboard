"""add_count_stores.py — Task 14: add every store confirmed by discover_indie_counts.py to the product-page count run.

For each shop in data/indie_count_candidates.csv with shows_counts=True that isn't in config/page_qty_stores.csv yet:
  - append it (mode=sample, daily=true, weekday = least-used weekday, verified_on = today),
  - take its first full read now (same reader and pace as the daily run; robots.txt honoured; 3 s between requests),
    so today is its start date → data/page_qty_weekly.csv + data/page_qty_plan.csv.
From then on the daily run reads it every day (12-paint subset) and in full once a week.
Safe to re-run: only stores not yet in the config are added.

  python scripts/add_count_stores.py           # add + first read
  python scripts/add_count_stores.py --dry-run # list what would be added
"""
import re, sys, importlib.util
from datetime import date
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).parent.parent
CAND = ROOT / "data" / "indie_count_candidates.csv"
CFG = ROOT / "config" / "page_qty_stores.csv"
_spec = importlib.util.spec_from_file_location("pq", ROOT / "scripts" / "fetch_page_qty_weekly.py")
PQ = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(PQ)
PQ.panel.HEADERS = {"User-Agent": "research-dashboard/1.0 (stock-count check; low volume)",
                    "Accept": "text/html,application/json;q=0.9,*/*;q=0.8"}
PQ.panel.DELAY_S = PQ.DELAY_S


def sid(name: str) -> str:
    return re.sub(r"_+", "_", re.sub(r"[^a-z0-9]+", "_", name.lower())).strip("_")[:40]


def main():
    files = sorted(CAND.parent.glob("indie_count_candidates*.csv"))      # main run + resumed parallel run
    if not files:
        print("no candidates yet"); return
    c = pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False) for f in files], ignore_index=True)
    if "shows_counts" not in c.columns:
        print("no confirmed stores yet"); return
    c = c[c["shows_counts"].str.lower() == "true"].drop_duplicates("domain")
    raw = open(CFG, newline="").read()
    crlf = "\r\n" in raw
    cfg = pd.read_csv(CFG, dtype=str, keep_default_na=False)
    if "daily" not in cfg.columns:
        cfg["daily"] = ""
    have = set(cfg["domain"].str.replace("www.", "", regex=False))
    new = c[~c["domain"].str.replace("www.", "", regex=False).isin(have)]
    if new.empty:
        print("nothing new to add"); return
    load = cfg[cfg["active"].str.lower() == "true"]["weekday"].astype(int).value_counts().reindex(range(7), fill_value=0)
    rows = []
    for _, n in new.iterrows():
        wd = int(load.idxmin()); load[wd] += 1
        name = n["finder_name"] if n["finder_name"] != n["domain"] else n["domain"].split(".")[0]
        s = sid(name.title() if name.isupper() else name)
        if s in set(cfg["store_id"]) | {r["store_id"] for r in rows}:
            s = sid(n["domain"].split(".")[0])
        rows.append({"store_id": s, "store_name": name.title() if name.isupper() else name, "country": n["country"],
                     "domain": n["domain"], "platform": "shopify", "targets": n["targets"], "mode": "sample",
                     "weekday": str(wd), "active": "true", "verified_on": str(date.today()),
                     "method": f"Task 14 discovery {date.today()}: product page shows a per-item count ({n['how']}); "
                               f"probe {n['values']}", "daily": "true"})
    for r in rows:
        print(f"  + {r['store_id']:30} {r['country']} {r['domain']:30} weekday {r['weekday']}")
    if "--dry-run" in sys.argv:
        return
    cfg = pd.concat([cfg, pd.DataFrame(rows)], ignore_index=True)
    out = cfg.to_csv(index=False, lineterminator="\r\n" if crlf else "\n")
    open(CFG, "w", newline="").write(out)

    canon = PQ.panel.load_canon()
    got = []
    for r in rows:
        got += PQ.run_store(pd.Series(r), canon, "weekly")
    if got:
        old = pd.read_csv(PQ.OUT, dtype=str, keep_default_na=False)
        pd.concat([old, pd.DataFrame(got).astype(str)], ignore_index=True).to_csv(PQ.OUT, index=False)
    print(f"✓ {len(rows)} store(s) added; {sum(1 for g in got if g['qty'] != '')}/{len(got)} counts on the first read")


if __name__ == "__main__":
    main()
