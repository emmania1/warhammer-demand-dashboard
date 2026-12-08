"""build_dow4_twitch_jan12.py — Twitch viewers for Dawn of War IV and Space Marine 2 by week since launch (Task 7).
Reads the "Twitch stats" block of the archived SteamDB charts pages already used for dow4_weekly.csv (Wayback captures,
kept locally in data/private/steamdb_wayback/; no new scraping). Week 1 = first 7 days from Advanced Access.
"24-hour peak" is the highest concurrent Twitch viewers in the 24 h before the capture; the weekly value is the max over
that week's captures, so it is a floor. TwitchTracker / SullyGnome sit behind bot checks and are not used.
  python scripts/build_dow4_twitch_jan12.py   ->  data/jan12/dow4_twitch_weekly.csv"""
import re, html, datetime as dt
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).parent.parent
SRC = ROOT / "data" / "private" / "steamdb_wayback"
GAMES = {"Dawn of War IV": ("dow4_", "2026-11-30"), "Space Marine 2": ("sm2_", "2024-09-05")}
num = lambda s: int(s.replace(",", "")) if s else None
rows = []
for game, (prefix, early) in GAMES.items():
    e = dt.date.fromisoformat(early)
    for f in sorted(SRC.glob(f"{prefix}2*.html")):
        ts = re.search(r"_(\d{14})$", f.stem).group(1)
        d = dt.date(int(ts[:4]), int(ts[4:6]), int(ts[6:8]))
        if d < e:
            continue
        t = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", f.read_text(errors="replace"))))
        m = re.search(r"Twitch stats\s+([\d,]+) viewers right now\s+([\d,]+) 24-hour peak\s+([\d,]+) all-time peak", t)
        rows.append({"game": game, "capture_utc": ts, "week_since_launch": (d - e).days // 7 + 1,
                     "twitch_viewers_at_capture": num(m.group(1)) if m else None,
                     "twitch_24h_peak": num(m.group(2)) if m else None, "twitch_all_time_peak": num(m.group(3)) if m else None})
c = pd.DataFrame(rows)
w = c.groupby(["game", "week_since_launch"]).agg(
    twitch_24h_peak_max=("twitch_24h_peak", "max"), twitch_all_time_peak_by_week_end=("twitch_all_time_peak", "max"),
    captures=("capture_utc", "size"), captures_with_twitch=("twitch_24h_peak", lambda x: int(x.notna().sum()))).reset_index()
w = w[w["week_since_launch"] <= 8]
w.to_csv(ROOT / "data" / "jan12" / "dow4_twitch_weekly.csv", index=False)
print(c.to_string(index=False)); print(w.to_string(index=False))
