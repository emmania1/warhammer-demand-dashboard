"""
fetch_gw_jobs.py — weekly snapshot of Games Workshop's careers site (jobs.games-workshop.com/search-and-apply). Task 6.

One plain HTTP request (robots.txt allows all, Crawl-delay 10). Saves title, location, country, closing date and the
job area (from the listing's icon), and marks postings that duplicate another one: the same job posted in a second
language (Japanese/Chinese/German twin of an English posting) or listed twice.

  python scripts/fetch_gw_jobs.py
Outputs: data/jan12/gw_jobs_weekly.csv    one row per (snapshot date, posting)
         data/jan12/gw_jobs_changes.csv   new and closed roles between consecutive snapshots (duplicates excluded)
Job postings are a hiring signal, not a headcount: GW also hires through agencies and internal moves.
"""
import re, html, datetime as dt
from pathlib import Path
import requests, pandas as pd

ROOT = Path(__file__).parent.parent
OUT = ROOT / "data" / "jan12"
WEEKLY, CHANGES = OUT / "gw_jobs_weekly.csv", OUT / "gw_jobs_changes.csv"
URL = "https://jobs.games-workshop.com/search-and-apply"
H = {"User-Agent": "research-dashboard/1.0 (weekly job-count study)"}
AREA = {"Retail": "Retail store", "Trade": "Trade sales", "MiniDesign": "Design / studio", "Comms": "Marketing / comms",
        "Manufacturing": "Manufacturing", "CustServ": "Support / service"}
CJK = re.compile(r"[぀-ヿ㐀-鿿]")
ITEM = re.compile(r'__icon">\s*<img[^>]*src="([^"]+)".*?__title">\s*<a href="([^"]+)">(.*?)</a>.*?'
                  r'__location">(.*?)</div>.*?__closes">(.*?)</div>', re.S)


def parse(page):
    rows = []
    for icon, url, title, loc, closes in ITEM.findall(page):
        loc = " ".join(html.unescape(loc).split())
        region, _, country = loc.rpartition(", ")
        c = re.sub(r"(?i)closes:\s*", "", " ".join(closes.split()))
        try:
            c = dt.datetime.strptime(c, "%b %d, %Y").date().isoformat()
        except ValueError:
            pass
        fam = next((v for k, v in AREA.items() if k in icon.rsplit("/", 1)[-1]), "Other")
        rows.append({"title": html.unescape(title).strip(), "region": region, "country": country, "closes": c,
                     "area": fam, "url": url})
    return pd.DataFrame(rows)


def mark_duplicates(d):
    d["duplicate_of"] = ""
    for i, r in d.iterrows():
        same = d[(d.index != i) & (d["region"] == r["region"]) & (d["closes"] == r["closes"]) & (d["area"] == r["area"])]
        # listed twice: identical title
        twin = same[(same["title"] == r["title"]) & (same.index < i)]
        # second-language twin: CJK title next to a Latin-script one, or German "Laden-" next to the English store role
        if twin.empty and CJK.search(r["title"]):
            twin = same[~same["title"].str.contains(CJK)]
        if twin.empty and "Laden-" in r["title"]:
            city = r["title"].split(":")[-1].split(",")[0].strip()
            twin = same[same["title"].str.contains(rf"Store Manager: {re.escape(city)}\b")]
        if not twin.empty:
            d.at[i, "duplicate_of"] = twin.iloc[0]["title"]
    return d


def main():
    page = requests.get(URL, headers=H, timeout=60).text
    d = mark_duplicates(parse(page))
    if d.empty:
        raise SystemExit("No job listings parsed — page layout may have changed")
    today = str(dt.date.today())
    d.insert(0, "date", today)
    if WEEKLY.exists():
        old = pd.read_csv(WEEKLY, dtype=str, keep_default_na=False)
        d = pd.concat([old[old["date"] != today], d.astype(str)], ignore_index=True)
    d.to_csv(WEEKLY, index=False)
    roles = d[d["duplicate_of"] == ""]
    dates = sorted(roles["date"].unique())
    ch = []
    for a, b in zip(dates, dates[1:]):
        A = roles[roles["date"] == a].set_index("url")
        B = roles[roles["date"] == b].set_index("url")
        for u in B.index.difference(A.index):
            ch.append({"week_of": b, "change": "new", **B.loc[u, ["title", "region", "country", "closes", "area"]].to_dict(), "url": u})
        for u in A.index.difference(B.index):
            ch.append({"week_of": b, "change": "closed / removed", **A.loc[u, ["title", "region", "country", "closes", "area"]].to_dict(), "url": u})
    pd.DataFrame(ch, columns=["week_of", "change", "title", "region", "country", "closes", "area", "url"]).to_csv(CHANGES, index=False)
    t = roles[roles["date"] == today]
    print(f"GW jobs {today}: {len(d[d['date'] == today])} listings, {len(t)} unique roles · "
          + ", ".join(f"{k} {v}" for k, v in t["area"].value_counts().items()))
    print("  by country: " + ", ".join(f"{k} {v}" for k, v in t["country"].value_counts().items()))
    if ch:
        print(f"  changes logged: {len(ch)}")


if __name__ == "__main__":
    main()
