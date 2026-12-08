"""build_tiktok_tonepro_jan12.py — TikTok #tonepro, weekly (Task 7). Reads Apify dataset QbZfZaON2P8We6d4W (300 videos,
pulled by Claude chat on 8 Dec with parseforge/tiktok-hashtag scraping; dataset read only, no new scraping).
#tonepro is polluted (guitar pedals, cologne, apps), so only videos whose caption or hashtags match the Warhammer
pattern count. Plays are TikTok's view counter at pull time (they keep growing after posting).
Output: data/jan12/tiktok_tonepro_weekly.csv (week_start, videos, plays, likes, creators)"""
import os, re
from pathlib import Path
import requests, pandas as pd

ROOT = Path(__file__).parent.parent
DS = "QbZfZaON2P8We6d4W"
WH = re.compile(r"(?i)warhammer|citadel|40k|miniature|paint|games ?workshop|sigmar|kill ?team|wargam|grimdark|space ?marine")
tok = os.environ.get("APIFY_TOKEN") or next(l.split("=", 1)[1].strip() for l in open(ROOT / ".env") if l.startswith("APIFY_TOKEN="))
items = requests.get(f"https://api.apify.com/v2/datasets/{DS}/items", headers={"Authorization": f"Bearer {tok}"}, timeout=120,
                     params={"fields": "id,text,createTimeISO,playCount,diggCount,hashtags,authorMeta"}).json()
rows = []
for it in items:
    tags = " ".join(h.get("name") or "" for h in (it.get("hashtags") or []))
    rows.append({"id": it["id"], "created": (it.get("createTimeISO") or "")[:10], "plays": it.get("playCount") or 0,
                 "likes": it.get("diggCount") or 0, "creator": (it.get("authorMeta") or {}).get("id"),
                 "warhammer": bool(WH.search(f"{it.get('text') or ''} {tags}"))})
d = pd.DataFrame(rows).drop_duplicates("id")
w = d[d["warhammer"]].copy()
w["week_start"] = pd.to_datetime(w["created"]).dt.to_period("W-SUN").dt.start_time.dt.date.astype(str)
out = w.groupby("week_start").agg(videos=("id", "size"), plays=("plays", "sum"), likes=("likes", "sum"),
                                  creators=("creator", "nunique")).reset_index()
out.to_csv(ROOT / "data" / "jan12" / "tiktok_tonepro_weekly.csv", index=False)
print(f"{len(d)} videos, {len(w)} Warhammer ({(w['created'] >= '2026-09-14').sum()} since 14 Sep 2026); "
      f"first {w['created'].min()}, plays {int(w['plays'].sum()):,}")
print(out.to_string(index=False))
