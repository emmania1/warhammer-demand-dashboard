"""build_app_rank_history.py — Task 17: Warhammer 40,000: The App, store rank / ratings history from Wayback captures.

Apps (found 9 Dec 2026 via Apple's public iTunes Search API and Google Play's public pages):
  Warhammer 40,000: The App   iOS id 6443503982 (Lifestyle)   Android com.gamesworkshop.w40k   (current app, Jun 2023)
  Others by GW: (OLD) 40k app id1207779766 / com.gamesworkshop.warhammer40k, Age of Sigmar id6467856784 /
  com.gamesworkshop.aos4, Kill Team id6479447973 / com.gamesworkshop.kt3, Warhammer TV id1552710012,
  Paint Warhammer id1238189867, Black Library id6717585932.

Source: Wayback Machine captures (CDX list, then each capture's raw page), one request every 5 s, cached in
data/private/app_wayback/ so re-runs only fetch new captures. Reads what the page showed that day:
  App Store: chart position ("#27 in Lifestyle"), rating, ratings count.
  Google Play: rating, reviews count, downloads band (Play pages show no chart position).
Output: data/jan12/app_rank_history.csv (date, store, country, category, rank, ratings_count, rating, downloads, source_url)
  python scripts/build_app_rank_history.py
"""
import re, json, time, html, gzip
from pathlib import Path
import requests, pandas as pd

ROOT = Path(__file__).parent.parent
CACHE = ROOT / "data" / "private" / "app_wayback"
OUT = ROOT / "data" / "jan12" / "app_rank_history.csv"
H = {"User-Agent": "research-dashboard/1.0 (archive read; low volume)"}
PAGES = [("app_store", "US", "apps.apple.com/us/app/warhammer-40-000-the-app/id6443503982"),
         ("app_store", "GB", "apps.apple.com/gb/app/warhammer-40-000-the-app/id6443503982"),
         ("google_play", "", "play.google.com/store/apps/details?id=com.gamesworkshop.w40k")]
FROM = "20240101"
CHARTS = [("US", "apps.apple.com/us/charts/iphone/lifestyle-apps/6012"), ("GB", "apps.apple.com/gb/charts/iphone/lifestyle-apps/6012")]
APP_ID = "6443503982"
_last = [0.0]


def get(url, **kw):
    for wait in (0, 20, 60):
        time.sleep(max(0, 5 - (time.time() - _last[0])) + wait)
        _last[0] = time.time()
        try:
            r = requests.get(url, headers=H, timeout=120, **kw)
            if r.status_code == 200:
                return r
            if r.status_code == 404:
                return None
        except requests.RequestException:
            pass
    return None


def captures(url):
    r = get("https://web.archive.org/cdx/search/cdx", params={"url": url, "matchType": "prefix", "from": FROM, "output": "json",
            "fl": "timestamp,original,statuscode", "filter": "statuscode:200", "collapse": "timestamp:8"})
    return r.json()[1:] if r is not None else []


def parse_apple(t):
    rec = {}
    m = re.search(r"#\s?(\d+)\s+in\s+([A-Z][A-Za-z &]+?)(?:<|\"|\\)", t)
    if m:
        rec["rank"], rec["category"] = int(m.group(1)), m.group(2).strip()
    for js in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', t, re.S):
        try:
            j = json.loads(html.unescape(js))
        except Exception:
            continue
        a = j.get("aggregateRating") if isinstance(j, dict) else None
        if a:
            rec["rating"] = float(a.get("ratingValue")); rec["ratings_count"] = int(str(a.get("reviewCount") or a.get("ratingCount")).replace(",", ""))
    if "ratings_count" not in rec:
        m = re.search(r"([\d.,]+)\s*([KkM]?)\s+Ratings", t)
        if m:
            n = float(m.group(1).replace(",", "")) * {"": 1, "K": 1e3, "k": 1e3, "M": 1e6}[m.group(2)]
            rec["ratings_count"] = int(n)
        m = re.search(r"(\d\.\d)\s*out of 5", t)
        if m:
            rec["rating"] = float(m.group(1))
    rec.setdefault("category", "Lifestyle")
    return rec


def parse_play(t):
    rec = {"category": "Lifestyle"}
    m = re.search(r'"ratingValue":"?([\d.]+)', t) or re.search(r'>(\d\.\d)<[^>]*>?\s*<[^>]*star', t) or re.search(r'aria-label="Rated (\d\.\d) stars', t)
    if m:
        rec["rating"] = round(float(m.group(1)), 2)
    m = re.search(r'"ratingCount":"?(\d+)', t) or re.search(r'>([\d.,]+[KM]?)\s*reviews<', t)
    if m:
        v = m.group(1).replace(",", "")
        rec["ratings_count"] = int(float(v[:-1]) * (1e3 if v[-1] == "K" else 1e6)) if v[-1] in "KM" else int(v)
    m = re.search(r'>([\d,.]+[KMB]?\+)<\/div><div[^>]*>Downloads', t) or re.search(r'"([\d,]+\+)"\s*,\s*\d+,\s*\d+', t) \
        or re.search(r'>Installs<[^>]*>[^>]*>([\d,]+\+)<', t)
    if m:
        rec["downloads"] = m.group(1)
    return rec


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    rows = []
    for store, country, url in PAGES:
        caps = captures(url)
        print(f"{store} {country or 'any'}: {len(caps)} captures", flush=True)
        for ts, orig, _ in caps:
            f = CACHE / f"{store}_{country}_{ts}.html"
            if not f.exists():
                r = get(f"https://web.archive.org/web/{ts}id_/{orig}")
                if r is None:
                    continue
                f.write_text(r.text, encoding="utf-8")
            t = f.read_text(encoding="utf-8", errors="replace")
            rec = parse_apple(t) if store == "app_store" else parse_play(t)
            if store == "google_play":
                c = re.search(r"[?&]gl=([A-Za-z]{2})", orig)
                ctry = c.group(1).upper() if c else "not set"
            else:
                ctry = country
            rows.append({"date": f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}", "store": store, "country": ctry,
                         "category": rec.get("category", ""), "rank": rec.get("rank", ""),
                         "ratings_count": rec.get("ratings_count", ""), "rating": rec.get("rating", ""),
                         "downloads": rec.get("downloads", ""), "source_url": f"https://web.archive.org/web/{ts}/{orig}"})
    # Apple's Lifestyle top-chart pages (the page lists only the top ~12 free and ~12 paid apps)
    for country, url in CHARTS:
        caps = [c for c in captures(url) if c[0] >= "20250601"]
        print(f"app_store chart page {country}: {len(caps)} captures", flush=True)
        for ts, orig, _ in caps:
            f = CACHE / f"chart_{country}_{ts}.html"
            if not f.exists():
                r = get(f"https://web.archive.org/web/{ts}id_/{orig}")
                if r is None:
                    continue
                b = r.content
                f.write_text(gzip.decompress(b).decode("utf-8", "replace") if b[:2] == b"\x1f\x8b" else r.text, encoding="utf-8")
            t = f.read_text(encoding="utf-8", errors="replace")
            i = t.find("Top Free")
            free = list(dict.fromkeys(re.findall(r'/app/[^"\\]*?/id(\d{6,10})', t[i:] if i >= 0 else "")))
            paid_at = t.find("Top Paid", i + 1) if i >= 0 else -1
            if paid_at > i >= 0:
                free = list(dict.fromkeys(re.findall(r'/app/[^"\\]*?/id(\d{6,10})', t[i:paid_at])))
            if not free:
                continue
            rows.append({"date": f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}", "store": "app_store_chart_page", "country": country,
                         "category": "Lifestyle (top free)", "rank": free.index(APP_ID) + 1 if APP_ID in free else "",
                         "chart_size": len(free), "source_url": f"https://web.archive.org/web/{ts}/{orig}"})
    d = pd.DataFrame(rows).sort_values(["store", "country", "date"]).drop_duplicates(["store", "country", "date"], keep="last")
    d.to_csv(OUT, index=False)
    print(d.to_string(index=False))


if __name__ == "__main__":
    main()
