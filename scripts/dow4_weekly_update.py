"""dow4_weekly_update.py — Mondays through week 8 (late Jan 2027): keep Dawn of War IV's weekly rows current (Task 8).
Same sources as build_dow4_jan12.py, all public and light:
  • SteamDB charts page as archived by the Wayback Machine (never read from SteamDB directly; steamdb.info/robots.txt
    allows /app/*/charts/). If this week has no capture yet, ask the Wayback Machine to archive the page once
    (web.archive.org/save/) — if SteamDB's bot check blocks the archiver, the week is left without a capture.
  • Steam weekly top sellers (US + global) and Steam's review histogram (official Steam APIs).
New captures are parsed once and appended to data/jan12/dow4_snapshots.csv (with the Twitch block); then the Dawn of
War IV rows of dow4_weekly.csv and dow4_twitch_weekly.csv are rebuilt from all captures. Space Marine 2 rows untouched.
  python scripts/dow4_weekly_update.py"""
import re, sys, html, time, tempfile, datetime as dt
from pathlib import Path
import requests, pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import build_dow4_jan12 as B

OUT = B.OUT
GAME, G = "Dawn of War IV", B.GAMES["Dawn of War IV"]
PAGE = f"https://steamdb.info/app/{G['appid']}/charts/"
EARLY = dt.date.fromisoformat(G["early"])
H = {"User-Agent": "research-dashboard/1.0 (weekly; archive.org lookups)"}
num = lambda s: int(s.replace(",", "")) if s else None


def get(url, **kw):
    for i in range(4):
        try:
            r = requests.get(url, headers=H, timeout=kw.pop("timeout", 90), **kw)
            if r.status_code < 500:
                return r
        except requests.RequestException:
            pass
        time.sleep(20 * (i + 1))
    return None


def captures():
    r = get("https://web.archive.org/cdx/search/cdx", params={"url": PAGE, "from": EARLY.strftime("%Y%m%d"),
                                                              "fl": "timestamp,statuscode"})
    return sorted({l.split()[0] for l in (r.text.splitlines() if r is not None else []) if l.endswith(" 200")})


def twitch(text):
    t = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text)))
    m = re.search(r"Twitch stats\s+([\d,]+) viewers right now\s+([\d,]+) 24-hour peak\s+([\d,]+) all-time peak", t)
    return dict(zip(["twitch_viewers_at_capture", "twitch_24h_peak", "twitch_all_time_peak"],
                    [num(m.group(i)) for i in (1, 2, 3)] if m else [None] * 3))


def main():
    today = dt.date.today()
    week_now = (today - EARLY).days // 7 + 1
    if week_now > B.WEEKS + 1:
        print(f"Week {week_now} since launch — past week {B.WEEKS}; nothing to do."); return
    caps = captures()
    this_week = [c for c in caps if (dt.date(int(c[:4]), int(c[4:6]), int(c[6:8])) - EARLY).days // 7 + 1 == week_now]
    if not this_week and week_now <= B.WEEKS:
        r = get(f"https://web.archive.org/save/{PAGE}", timeout=180)
        print(f"  no capture yet for week {week_now}; asked the Wayback Machine to archive it → "
              f"{r.status_code if r is not None else 'no response'}")
        time.sleep(90)
        caps = captures()
    snaps = pd.read_csv(OUT / "dow4_snapshots.csv", dtype={"capture_timestamp_utc": str})
    have = set(snaps["capture_timestamp_utc"])
    new = []
    for ts in caps:
        if ts in have:
            continue
        r = get(f"https://web.archive.org/web/{ts}id_/{PAGE}")
        time.sleep(3)
        if r is None or r.status_code != 200:
            continue
        with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False) as f:
            f.write(r.text)
        row = B.parse_steamdb(Path(f.name))
        if not row.get("peak_24h"):
            print(f"  {ts}: page without player stats (bot check?) — skipped"); continue
        d = dt.date(int(ts[:4]), int(ts[4:6]), int(ts[6:8]))
        new.append({"game": GAME, "capture_date": d.isoformat(), "capture_timestamp_utc": ts,
                    "days_since_early_access": (d - EARLY).days, "source": "SteamDB charts page via Wayback",
                    **row, **twitch(r.text)})
    snaps = pd.concat([snaps, pd.DataFrame(new)], ignore_index=True).sort_values(["game", "capture_timestamp_utc"])
    snaps.to_csv(OUT / "dow4_snapshots.csv", index=False)
    print(f"  {len(new)} new capture(s); {int((snaps['game'] == GAME).sum())} Dawn of War IV captures in all")

    # rebuild Dawn of War IV weekly rows (same rules as build_dow4_jan12.py)
    s = snaps[snaps["game"] == GAME].copy()
    s["week"] = s["days_since_early_access"].astype(int) // 7 + 1
    first_tue = EARLY - dt.timedelta(days=(EARLY.weekday() - 1) % 7)
    n = min(B.WEEKS, (today - first_tue).days // 7 + 1)
    ranks = B.top_sellers(first_tue, n, G["appid"], "US") + B.top_sellers(first_tue, n, G["appid"], "")
    rtype, revs = B.review_weeks(G["appid"])
    rows, tw = [], []
    for i in range(B.WEEKS):
        ws = EARLY + dt.timedelta(weeks=i)
        if ws > today:
            break
        we, x = ws + dt.timedelta(days=6), s[s["week"] == i + 1]
        chart_wk = first_tue + dt.timedelta(weeks=i)
        rk = {r["region"]: r["rank"] for r in ranks if r["chart_week_start"] == chart_wk.isoformat()}
        rv = [r for r in revs if ws.isoformat() <= r["date"] <= we.isoformat()] if rtype == "week" else []
        mx = lambda c: (x[c].max() if len(x) and x[c].notna().any() else None)
        rows.append({"game": GAME, "week_since_launch": i + 1, "week_start": ws.isoformat(),
                     "peak_24h_max_of_captures": mx("peak_24h"), "all_time_peak_by_week_end": mx("all_time_peak"),
                     "archived_captures": len(x), "steam_top_sellers_rank_US": rk.get("US", ""),
                     "steam_top_sellers_rank_global": rk.get("global", ""), "chart_week_start": chart_wk.isoformat(),
                     "reviews_cumulative_at_last_capture": mx("reviews_total"),
                     "reviews_new_this_week": sum(r["up"] + r["down"] for r in rv) if rv else "",
                     "reviews_positive_pct_this_week": round(100 * sum(r["up"] for r in rv) / max(1, sum(r["up"] + r["down"] for r in rv)), 1) if rv else ""})
        if len(x):
            tw.append({"game": GAME, "week_since_launch": i + 1, "twitch_24h_peak_max": mx("twitch_24h_peak"),
                       "twitch_all_time_peak_by_week_end": mx("twitch_all_time_peak"), "captures": len(x),
                       "captures_with_twitch": int(x["twitch_24h_peak"].notna().sum())})
    w = pd.read_csv(OUT / "dow4_weekly.csv")
    w = pd.concat([pd.DataFrame(rows), w[w["game"] != GAME]], ignore_index=True)
    w.to_csv(OUT / "dow4_weekly.csv", index=False)
    t = pd.read_csv(OUT / "dow4_twitch_weekly.csv")
    pd.concat([pd.DataFrame(tw), t[t["game"] != GAME]], ignore_index=True).to_csv(OUT / "dow4_twitch_weekly.csv", index=False)
    try:
        B.chart(w)
    except ImportError:
        print("  (matplotlib not installed — chart not redrawn)")
    print(pd.DataFrame(rows).to_string(index=False))


if __name__ == "__main__":
    main()
