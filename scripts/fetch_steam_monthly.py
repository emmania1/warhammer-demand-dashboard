"""fetch_steam_monthly.py — refresh data/steam_monthly_history.csv (calendar-month average + peak players) from
SteamCharts' public game pages (no robots.txt; 1 request per game, 2 s apart). Task 8.
Completed months only ("Last 30 Days" is skipped). Append-only, as the dashboard expects: months already in the
file are left untouched, so a re-run is harmless. Dawn of War IV added 9 Dec 2026 (launched 30 Nov 2026, so its first full month is Dec 2026).
  python scripts/fetch_steam_monthly.py"""
import re, html, time, datetime as dt
from pathlib import Path
import requests, pandas as pd

OUT = Path(__file__).parent.parent / "data" / "steam_monthly_history.csv"
GAMES = {"tw_wh3": (1142710, "Total War: Warhammer III"), "space_marine_2": (2183900, "Space Marine 2"),
         "darktide": (1361210, "Darktide"), "vermintide_2": (552500, "Vermintide 2"), "dawn_of_war_4": (2272360, "Dawn of War IV")}
H = {"User-Agent": "research-dashboard/1.0 (monthly)"}


def months(appid):
    t = requests.get(f"https://steamcharts.com/app/{appid}", headers=H, timeout=30).text
    out = []
    for r in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S):
        c = [html.unescape(re.sub(r"<[^>]+>", "", x)).strip() for x in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)]
        try:
            m = dt.datetime.strptime(c[0], "%B %Y").strftime("%Y-%m")
        except (ValueError, IndexError):
            continue                                   # "Last 30 Days" or header
        out.append((m, float(c[1]), float(c[4])))
    return out


def main():
    old = pd.read_csv(OUT, dtype={"month": str})
    today = dt.date.today().isoformat()
    new = []
    for slug, (appid, name) in GAMES.items():
        rows = months(appid)
        time.sleep(2)
        print(f"  {name}: {len(rows)} months, latest {rows[0][0] if rows else '-'}")
        new += [{"month": m, "game_slug": slug, "game_name": name, "avg_players": a, "peak_players": p,
                 "source": "steamcharts", "as_of_date": today} for m, a, p in rows]
    if not new:
        raise SystemExit("SteamCharts returned nothing — file left as is")
    n = pd.DataFrame(new)
    add = n.merge(old[["month", "game_slug"]], how="left", indicator=True).query("_merge == 'left_only'").drop(columns="_merge")
    d = pd.concat([old, add]).sort_values(["game_slug", "month"], kind="stable")
    d.to_csv(OUT, index=False)
    print(f"✓ {len(d)} rows ({len(d) - len(old):+d}); latest month {d['month'].max()}")


if __name__ == "__main__":
    main()
