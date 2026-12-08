"""build_gw_jobs_history.py — GW careers page history from the Wayback Machine, Jan 2025 → now (Task 7).
One capture per month of jobs.games-workshop.com/search-and-apply (the en-GB path has no captures), fetched with the
exact timestamp (id_) and parsed with the same rules as fetch_gw_jobs.py. Months with no capture are listed as such.
Per month: listings, unique roles (language twins / repeats removed), store roles, trade-sales roles, and store-manager
roles in cities with no GW store on the store-finder roster (data/gw_storefinder_roster.csv; possible new stores).
Caveat: a capture shows the page on one day; roles open and close between captures.
  python scripts/build_gw_jobs_history.py  ->  data/jan12/gw_jobs_history_monthly.csv (+ _roles.csv, one row per role)"""
import re, sys, time, unicodedata
from pathlib import Path
import requests, pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import fetch_gw_jobs as J

ROOT = Path(__file__).parent.parent
OUT = ROOT / "data" / "jan12"
H = {"User-Agent": "research-dashboard/1.0 (archive study)"}
norm = lambda s: unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower().strip()


def get(url, tries=5):
    for i in range(tries):
        try:
            r = requests.get(url, headers=H, timeout=60)
            if r.status_code == 200:
                return r
        except requests.RequestException:
            pass
        time.sleep(5 * (i + 1))
    return None


def main():
    cdx = get("https://web.archive.org/cdx/search/cdx?url=jobs.games-workshop.com/search-and-apply&from=2025"
              "&fl=timestamp,statuscode").text.split("\n")
    caps = [l.split()[0] for l in cdx if l.strip().endswith(" 200")]
    by_month = {}
    for ts in caps:
        by_month.setdefault(ts[:6], ts)          # first capture of each month
    roster = pd.read_csv(ROOT / "data" / "gw_storefinder_roster.csv", dtype=str, keep_default_na=False)
    cities = {norm(c) for c in roster["city"]} | {norm(n.split(" - ", 1)[-1]) for n in roster["name"]}
    months = pd.period_range("2025-01", pd.Timestamp.today().strftime("%Y-%m"), freq="M").strftime("%Y%m")
    rows, roles = [], []
    for m in months:
        ts = by_month.get(m)
        if not ts:
            rows.append({"month": f"{m[:4]}-{m[4:]}", "capture_utc": "", "listings": None})
            continue
        r = get(f"https://web.archive.org/web/{ts}id_/https://jobs.games-workshop.com/search-and-apply")
        time.sleep(3)
        d = J.mark_duplicates(J.parse(r.text)) if r is not None else pd.DataFrame()
        if d.empty:
            rows.append({"month": f"{m[:4]}-{m[4:]}", "capture_utc": ts, "listings": 0, "note": "page not parsed"})
            continue
        u = d[d["duplicate_of"] == ""].copy()
        u["store_role"] = u["area"] == "Retail store"
        u["manager"] = u["store_role"] & u["title"].str.contains(r"(?i)manager|leiter|マネージャー|店长")
        u["city"] = u["title"].str.extract(r":\s*([^,(]+)")[0].str.strip()
        u["city_not_on_store_finder"] = u["manager"] & u["city"].notna() & ~u["city"].fillna("").map(norm).isin(cities) \
            & ~u["city"].fillna("").str.contains(r"(?i)pool|future|deutschland|germany|on call|east midlands|^us$|^uk$")
        u.insert(0, "month", f"{m[:4]}-{m[4:]}")
        roles.append(u)
        rows.append({"month": f"{m[:4]}-{m[4:]}", "capture_utc": ts, "listings": len(d), "unique_roles": len(u),
                     "store_roles": int(u["store_role"].sum()), "trade_sales_roles": int((u["area"] == "Trade sales").sum()),
                     "store_manager_roles": int(u["manager"].sum()),
                     "store_manager_roles_city_not_on_store_finder": int(u["city_not_on_store_finder"].sum()),
                     "those_cities": "; ".join(u.loc[u["city_not_on_store_finder"], "city"])})
        print(rows[-1], flush=True)
    h = pd.DataFrame(rows)
    h.to_csv(OUT / "gw_jobs_history_monthly.csv", index=False)
    pd.concat(roles).to_csv(OUT / "gw_jobs_history_roles.csv", index=False)
    print(f"✓ {h['capture_utc'].ne('').sum()} of {len(h)} months have a capture")


if __name__ == "__main__":
    main()
