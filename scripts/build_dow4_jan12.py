"""
build_dow4_jan12.py — Dawn of War IV vs Space Marine 2, aligned by week since launch.

Dawn of War IV: Steam app 2272360 (KING Art / Deep Silver). Advanced Access from 30 Nov 2026,
full release 3 Dec 2026 16:00 UTC (Steam store + SteamDB page, checked 8 Dec 2026).
Space Marine 2: Steam app 2183900. Advanced Access 5 Sep 2024, full release 9 Sep 2024.
Week 1 = the first 7 days from Advanced Access (both games sold early access the same way).

Sources (all public, light):
  • Steam weekly top sellers (IStoreTopSellersService/GetWeeklyTopSellers): rank by week, US and
    global — 1 request per week per region.
  • Steam review histogram (store.steampowered.com/appreviewhistogram) — 1 request per game.
  • SteamDB charts pages as archived by the Wayback Machine (not read from SteamDB itself, which
    asks not to be scraped): players at capture time, 24-hour peak, top-seller rank, review totals.
  • SteamCharts monthly average/peak (chart-data.json) — 1 request per game.
Weekly AVERAGE concurrent players is not available for either game at weekly resolution from public
sources (SteamCharts keeps monthly averages for old months; SteamDB's history needs its site).
Week "peak" here = highest 24-hour peak among the archived captures that week (a floor on the true peak).

  python scripts/build_dow4_jan12.py <dir with archived SteamDB/SteamCharts html>
Outputs: data/jan12/dow4_weekly.csv, data/jan12/dow4_snapshots.csv, data/jan12/dow4_vs_sm2.png
"""
import re, sys, json, html, time, datetime as dt
from pathlib import Path
import requests, pandas as pd

ROOT = Path(__file__).parent.parent
OUT = ROOT / "data" / "jan12"
H = {"User-Agent": "research-dashboard/1.0"}
GAMES = {"Dawn of War IV": {"appid": 2272360, "early": "2026-11-30", "release": "2026-12-03", "prefix": "dow4_"},
         "Space Marine 2": {"appid": 2183900, "early": "2024-09-05", "release": "2024-09-09", "prefix": "sm2_"}}
WEEKS = 8


def num(s):
    return int(s.replace(",", "")) if s else None


def parse_steamdb(path):
    t = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", path.read_text(encoding="utf-8", errors="replace"))))
    g = lambda p: (m.group(1) if (m := re.search(p, t)) else None)
    pos, neg = g(r"([\d,]+) positive reviews"), g(r"([\d,]+) negative reviews")
    return {"players_at_capture": num(g(r"([\d,]+) players right now")),
            "peak_24h": num(g(r"([\d,]+) 24-hour peak")),
            "all_time_peak": num(g(r"([\d,]+) all-time peak")),
            "top_sellers_rank": num(g(r"#([\d,]+) in top sellers")),
            "followers": num(g(r"([\d,]+) followers")),
            "reviews_total": (num(pos) + num(neg)) if pos and neg else num(g(r"([\d,]+) reviews ")),
            "reviews_positive_pct": float(m) if (m := g(r"([\d.]+)% positive")) else None}


def top_sellers(start: dt.date, n_weeks: int, appid: int, country: str):
    rows = []
    for i in range(n_weeks):
        d = start + dt.timedelta(weeks=i)
        ts = int(dt.datetime(d.year, d.month, d.day, tzinfo=dt.timezone.utc).timestamp())
        q = {"context": {"language": "english", "country_code": country or "US"}, "page_start": 0, "page_count": 100,
             "start_date": ts, **({"country_code": country} if country else {})}
        r = requests.get("https://api.steampowered.com/IStoreTopSellersService/GetWeeklyTopSellers/v1/",
                         params={"input_json": json.dumps(q)}, headers=H, timeout=30).json().get("response", {})
        time.sleep(1.5)
        week = dt.datetime.fromtimestamp(r.get("start_date", ts), dt.timezone.utc).date().isoformat()
        rank = next((x["rank"] for x in r.get("ranks", []) if x["appid"] == appid), None)
        rows.append({"chart_week_start": week, "region": country or "global", "rank": rank if rank else ">100"})
    return rows


def review_weeks(appid):
    r = requests.get(f"https://store.steampowered.com/appreviewhistogram/{appid}",
                     params={"l": "english", "review_score_preference": 0}, headers=H, timeout=30).json()["results"]
    time.sleep(1.5)
    return r["rollup_type"], [{"date": dt.datetime.fromtimestamp(x["date"], dt.timezone.utc).date().isoformat(),
                               "up": x["recommendations_up"], "down": x["recommendations_down"]} for x in r["rollups"]]


def main(archive_dir):
    adir = Path(archive_dir)
    snaps, weekly = [], []
    for game, g in GAMES.items():
        early = dt.date.fromisoformat(g["early"])
        for f in sorted(adir.glob(f"{g['prefix']}2*.html")):
            ts = re.search(r"_(\d{8,14})$", f.stem).group(1)      # exact Wayback capture timestamp
            d = dt.date(int(ts[:4]), int(ts[4:6]), int(ts[6:8]))
            if d < early:      # e.g. SM2 capture of 4 Sep 2024 shows a 219,951 "peak" before the game opened: unreliable
                continue
            snaps.append({"game": game, "capture_date": d.isoformat(), "capture_timestamp_utc": ts, "days_since_early_access": (d - early).days,
                          "source": "SteamDB charts page via Wayback", **parse_steamdb(f)})
        # Steam weekly top sellers: the chart week containing Advanced Access, then 7 more
        first_tue = early - dt.timedelta(days=(early.weekday() - 1) % 7)
        n = min(WEEKS, (dt.date.today() - first_tue).days // 7 + 1)
        ranks = top_sellers(first_tue, n, g["appid"], "US") + top_sellers(first_tue, n, g["appid"], "")
        rtype, revs = review_weeks(g["appid"])
        for i in range(WEEKS):
            ws = early + dt.timedelta(weeks=i)
            we = ws + dt.timedelta(days=6)
            if ws > dt.date.today():
                break
            s = [x for x in snaps if x["game"] == game and ws.isoformat() <= x["capture_date"] <= we.isoformat()]
            chart_wk = first_tue + dt.timedelta(weeks=i)
            rk = {x["region"]: x["rank"] for x in ranks if x["chart_week_start"] == chart_wk.isoformat()}
            rv = [x for x in revs if ws.isoformat() <= x["date"] <= we.isoformat()] if rtype == "week" else []
            weekly.append({"game": game, "week_since_launch": i + 1, "week_start": ws.isoformat(),
                           "peak_24h_max_of_captures": max((x["peak_24h"] or 0 for x in s), default=None) or None,
                           "all_time_peak_by_week_end": max((x["all_time_peak"] or 0 for x in s), default=None) or None,
                           "archived_captures": len(s),
                           "steam_top_sellers_rank_US": rk.get("US", ""), "steam_top_sellers_rank_global": rk.get("global", ""),
                           "chart_week_start": chart_wk.isoformat(),
                           "reviews_cumulative_at_last_capture": max((x["reviews_total"] or 0 for x in s), default=None) or None,
                           "reviews_new_this_week": sum(x["up"] + x["down"] for x in rv) if rv else "",
                           "reviews_positive_pct_this_week": round(100 * sum(x["up"] for x in rv) / max(1, sum(x["up"] + x["down"] for x in rv)), 1) if rv else ""})
        print(f"✓ {game}: {len([x for x in snaps if x['game'] == game])} archived captures, review rollups by {rtype}")
    # SteamCharts monthly (average + peak), for context
    for game, g in GAMES.items():
        r = requests.get(f"https://steamcharts.com/app/{g['appid']}/chart-data.json", headers=H, timeout=30)
        time.sleep(1.5)
        print(f"  SteamCharts {game}: {len(r.json()) if r.ok else r.status_code} points (monthly for past months)")
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(snaps).to_csv(OUT / "dow4_snapshots.csv", index=False)
    w = pd.DataFrame(weekly)
    w.to_csv(OUT / "dow4_weekly.csv", index=False)
    chart(w)
    print(w.to_string(index=False))


def chart(w):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    for game, c in (("Space Marine 2", "#2a6fdb"), ("Dawn of War IV", "#d9480f")):
        x = w[w["game"] == game]
        ax[0].plot(x["week_since_launch"], x["peak_24h_max_of_captures"], "o-", color=c, label=game)
        r = pd.to_numeric(x["steam_top_sellers_rank_global"], errors="coerce")
        ax[1].plot(x["week_since_launch"], r, "o-", color=c, label=game)
    ax[0].set(title="Peak concurrent players (highest 24h peak seen that week)", xlabel="Week since launch (week 1 = early access)")
    ax[0].yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v/1000:.0f}k"))
    ax[1].set(title="Steam weekly top sellers rank (global)", xlabel="Week since launch")
    ax[1].invert_yaxis()
    for a in ax:
        a.legend(frameon=False); a.grid(alpha=.3); a.set_xticks(range(1, WEEKS + 1))
    fig.text(0.01, 0.01, "Sources: SteamDB pages via Wayback Machine; Steam weekly top sellers. Peaks are a floor "
             "(only days with an archived capture). Rank >100 not shown.", fontsize=7, color="#555")
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(OUT / "dow4_vs_sm2.png", dpi=150)


if __name__ == "__main__":
    if sys.argv[1] == "--chart-only":
        chart(pd.read_csv(OUT / "dow4_weekly.csv"))
    else:
        main(sys.argv[1])
