# Tasks for Claude Code: GAW Jan 12 setup

Written by Claude (chat). Context, findings and status live in the doc "GAW Jan 12 Setup":
https://claude.ai/artifact/2CWQFK5JnTA54HkVDpxEgc
First cut due Fri 11 Dec 2026. GW half-year results 12 Jan 2027.

How to work:
- Pull first. Do the tasks in order, but if a step is blocked on Emma (Keepa API key, Semrush
  export, Terapeak), skip it, say what you need, and move on.
- Ask Emma before paying for anything or turning on a new recurring job; report store/request counts first.
- Put outputs in data/jan12/.
- When a task is done, tick it here, add a 2-3 line result under it (headline numbers + gaps),
  commit and push. End your reply to Emma with one line: "Done: <tasks>. Blocked: <what you need>."

## Task 4: Dawn of War 4 (no accounts needed)
- [ ] Confirm release date and Steam app ID (don't assume).
- [ ] Weekly SteamDB/SteamCharts peak and average concurrent players, Steam top sellers rank,
      review count, since release.
- [ ] Space Marine 2's first 8 weeks (Sept 2024) on the same chart, aligned by week since launch.
      data/steam_monthly_history.csv already has SM2 monthly; get weekly if available.
- Output: data/jan12/dow4_weekly.csv + chart.

## Task 5a: Google Trends (no accounts needed)
- [ ] "Warhammer", "Tone Pro", "Dawn of War", worldwide and US, weekly, Jun 2025 to now.
- Output: data/jan12/online_trends.csv.

## Task 3: Armageddon at Christmas
Boxes: main Armageddon box (GBP 185 list, launched 20 Jun 2026) and Kill Team: Armageddon
(limited edition, GBP 150, pre-order 5 Dec, on shelf 19 Dec).
- [ ] Kill Team only, do this first (deadline 19 Dec): add it to the daily indie panel and the GW
      webstore check (en-GB, en-US, en-AU). Log available vs sold out per store and the date each flipped.
- [ ] Find ASINs for both full boxes (not split halves) on amazon.co.uk and amazon.com.
- [ ] Keepa: scripts/fetch_keepa_stock.py already exists and needs KEEPA_API_KEY in .env
      (API plan ~EUR 49/month; the ~EUR 20 site plan only gives manual CSV export).
      Pull 20 Jun to now: Amazon price, lowest 3rd-party price, Buy Box seller, Best Seller Rank
      (Toys & Games), number of offers. Flag price vs list.
- [ ] eBay (ebay.co.uk, ebay.com): Sold items, condition New. Weekly count of sealed boxes sold
      and median sold price vs list since launch. If scraping is blocked, say so; Emma can export
      from Terapeak instead.
- Output: data/jan12/armageddon_*.csv + one chart (price vs list, BSR, eBay median) 20 Jun to now.

## Task 5b: Online traffic and Amazon basket
- [ ] Traffic: warhammer.com monthly visits by country (UK, US, DE, AU, JP), Jun-Nov 2026 vs
      Jun-Nov 2025, then weekly through Dec. Source: Semrush (Emma has access; she may need to
      export manually). Label Semrush numbers as estimates.
- [ ] Amazon basket (Keepa): ~30 GW ASINs on .com and .co.uk: 3 starter sets, top 10 Combat Patrol
      boxes, top 10 paints, Space Marines and Orks codexes. Weekly Best Seller Rank since June.
      Reuse ASINs already in scripts/fetch_keepa_stock.py where they fit.
- [ ] Weekly count of GW items in Amazon Toys & Games "Hobby and Tabletop" top 100.
- Caveat for write-up: Amazon is a small share of GW sales; direction signal, not revenue proxy.
- Output: data/jan12/online_*.csv + one chart: visits YoY by country, Trends, basket BSR.

## Housekeeping
- [ ] Split data/indie_paint_panel_daily.csv.gz by month so the repo stops growing ~12 MB/day.
