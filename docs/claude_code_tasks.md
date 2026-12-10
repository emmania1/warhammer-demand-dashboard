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
- [x] Confirm release date and Steam app ID (don't assume).
- [x] Weekly SteamDB/SteamCharts peak and average concurrent players, Steam top sellers rank,
      review count, since release.
- [x] Space Marine 2's first 8 weeks (Sept 2024) on the same chart, aligned by week since launch.
      data/steam_monthly_history.csv already has SM2 monthly; get weekly if available.
- Output: data/jan12/dow4_weekly.csv + chart.
- **Result (8 Dec):** Steam app 2272360; Advanced Access 30 Nov, full release 3 Dec 2026. Peak 71,163
  (6 Dec) vs SM2 225,690, ~32%. Steam top sellers: US #1 weeks 1-2, global #2 then #1 (SM2: 1,1,3,5,8,16,20,26).
  Reviews 11,433 by 7 Dec, 79.5% positive in week 1. Files: dow4_weekly.csv, dow4_snapshots.csv, dow4_vs_sm2.png.
  Gaps: no public weekly AVERAGE players; peaks are a floor (SteamDB read only via Wayback captures);
  SM2 weeks 6-8 have no captures; DoW4 has only 2 weeks so far (rerun scripts/build_dow4_jan12.py weekly).

## Task 5a: Google Trends (no accounts needed)
- [x] "Warhammer", "Tone Pro", "Dawn of War", worldwide and US, weekly, Jun 2025 to now.
- Output: data/jan12/online_trends.csv.
- **Result:** 960 rows (each term on its own 0-100 scale, plus all three on a shared scale). "Dawn of War"
  hit 100 in w/c 29 Nov 2026 (WW and US). "Warhammer" WW runs 70-80s; its 100 was ~31 May 2026
  (Armageddon pre-orders). Gap: "Tone Pro" is ambiguous (spike Apr 2026, no launch bump; ~1 on shared scale).

## Task 3: Armageddon at Christmas
Boxes: main Armageddon box (GBP 185 list, launched 20 Jun 2026) and Kill Team: Armageddon
(limited edition, GBP 150, pre-order 5 Dec, on shelf 19 Dec).
- [x] Kill Team only, do this first (deadline 19 Dec): add it to the daily indie panel and the GW
      webstore check (en-GB, en-US, en-AU). Log available vs sold out per store and the date each flipped.
      **Result:** scripts/fetch_killteam_armageddon.py; 27 of 69 Shopify panel stores list it. Baseline 8 Dec:
      GW pre-order in all 3 regions (GBP 150 / USD 240 / AUD 405); indie 16 sold out, 11 available.
      Daily step is in the Action but OFF until Emma sets repo variable KILLTEAM_ENABLED=true (~30 requests/day).
- [x] Find ASINs for both full boxes (not split halves) on amazon.co.uk and amazon.com.
      **Result:** main box B0H3HSYVBD (both markets; also B0H4VZQMZP, B0H46HPLKQ); Kill Team B0HTCJWZQT (.co.uk,
      no offers yet), B0HTY5R874 (.com, one 3rd-party offer at USD 240).
- [x] Keepa: scripts/fetch_keepa_stock.py already exists and needs KEEPA_API_KEY in .env
      (API plan ~EUR 49/month; the ~EUR 20 site plan only gives manual CSV export).
      Pull 20 Jun to now: Amazon price, lowest 3rd-party price, Buy Box seller, Best Seller Rank
      (Toys & Games), number of offers. Flag price vs list.
      **Result:** armageddon_amazon_daily.csv / _weekly.csv + armageddon_amazon.png. Amazon itself never sold
      either box; all 3rd-party. .com main box ~USD 249 (-15% vs 295) since launch, ~38 offers; .co.uk -11% to +5%
      vs GBP 185, ~10 offers. Gaps: Keepa has no BSR 12 Jun-18 Nov; US rank is in Arts, Crafts & Sewing, not Toys.
- [x] eBay (ebay.co.uk, ebay.com): Sold items, condition New. Weekly count of sealed boxes sold
      and median sold price vs list since launch. If scraping is blocked, say so; Emma can export
      from Terapeak instead.
      **Result (from Emma's export; eBay robots.txt blocks automated search):** armageddon_ebay_weekly.csv; eBay panels in
      armageddon_amazon.png. Launch box: UK 134 sold since 17 Aug, median GBP 161 (-13% vs 185), 5-14/week;
      US 83 since 1 Sep, median USD 225 (-24% vs 295). Kill Team pre-sales from 29 Nov: UK 33, median GBP 157 (+5%);
      US 33, USD 230 (-4%). Gaps: no history before mid-Aug; counts are listings, not units; US drops UK-located sellers.
- Output: data/jan12/armageddon_*.csv + one chart (price vs list, BSR, eBay median) 20 Jun to now.

## Task 5b: Online traffic and Amazon basket
- [x] Traffic: warhammer.com monthly visits by country (UK, US, DE, AU, JP), Jun-Nov 2026 vs
      Jun-Nov 2025, then weekly through Dec. Source: Semrush (Emma has access; she may need to
      export manually). Label Semrush numbers as estimates.
      **Result (Semrush estimates, Emma's export):** online_visits_by_country.csv, online_visits_yoy.csv. Jun-Nov 2026 vs 2025:
      warhammer.com WW -24%, US -32%, UK -38%, DE -9%, FR -10%, AU -4%, CA +11%. But warhammer-community.com +27%, so the two
      sites together are -3%: news traffic is moving sites, so read warhammer.com alone with care. Gaps: no Japan in the
      export; monthly only (weekly through Dec not exported); Dec 2026 is partial.
- [x] Amazon basket (Keepa): ~30 GW ASINs on .com and .co.uk: 3 starter sets, top 10 Combat Patrol
      boxes, top 10 paints, Space Marines and Orks codexes. Weekly Best Seller Rank since June.
      Reuse ASINs already in scripts/fetch_keepa_stock.py where they fit.
      **Result:** 42 ASINs (24 .co.uk, 18 .com; .com found only 3 single paints). Index = each product's rank vs its own
      June rank, median. .co.uk flat Jun-Sep, then ~1.6-2.0x worse Oct-Dec; .com ~1.3-1.4x worse. Gaps: BSR is relative to
      the whole category, so Q4 toy demand pushes GW ranks down (not a GW fall by itself); .com index has only 6 products with
      June ranks; US ranks sit in Arts, Crafts & Sewing; .com SM codex is an old Books listing.
- [x] Weekly count of GW items in Amazon Toys & Games "Hobby and Tabletop" top 100.
      **Partial:** history only for basket items (UK: 4-9 in the Tabletop top 100 Jun-Sep, 1 since mid-Nov; US 0-1).
      Keepa keeps no history of the full top-100 list; a weekly snapshot (~50 tokens/market) is a new recurring job: needs Emma's OK.
      **Result:** Emma OK'd it; scripts/keepa_top100_weekly.py, weekly step (Mondays). First snapshot 8 Dec: GW brand items
      UK Tabletop top 100 = 43 (1 in top 10, best #4); US Figure Kits top 100 = 26 (best #12). Counts all GW-brand items, so
      not comparable with the 16-19-item basket history above; week-on-week comparison starts 14 Dec.
- Caveat for write-up: Amazon is a small share of GW sales; direction signal, not revenue proxy.
- Output: data/jan12/online_*.csv + one chart: visits YoY by country, Trends, basket BSR.
  Chart: data/jan12/online_trends_basket.png. Trends stand-in: "Warhammer" Jun-Nov 2026 vs 2025 avg WW +17%, US +24%.

## Housekeeping
- [x] Split data/indie_paint_panel_daily.csv.gz by month so the repo stops growing ~12 MB/day.
      **Result:** one file per day in month folders (data/indie_paint_panel_daily/YYYY-MM/YYYY-MM-DD.csv.gz,
      ~0.43 MB/day); monthly files would still rewrite ~6 MB/day. Readers use scripts/panel_daily.py.
      Verified by the 8 Dec Action run (75/75 stores ok).

## Task 6: Extra signals via Apify and Keepa (added 8 Dec by Claude chat)
Needs APIFY_TOKEN: Emma adds it to .env and as a GitHub repo secret. Apify free plan = $5/month credit;
report the cost of each run and stop if a run would go over $1.
- [x] Google reviews for all GW-owned stores, weekly. Store list: config/gw_stores_for_google_reviews.csv (610 stores,
      built from the store finder). Actor: kaix/google-maps-reviews-scraper (~$0.04 per 1,000 reviews). Input per store:
      https://www.google.com/maps/search/<store name>/@<lat>,<lng>,17z ; sort newest; first run reviewsNewerThan 2025-01-01,
      then weekly only new reviews. A 60-store test (Apify dataset Otti49XUOoZ1LOLiJ) matched 57/60 stores correctly.
      Output: data/jan12/google_reviews_monthly_by_store.csv (place_id, store, country, month, reviews) and same-store
      Jun-Nov 2026 vs Jun-Nov 2025 by country. Flag stores with zero reviews in 2025 (new or moved) and exclude them
      from same-store.
      **Result (baseline 8 Dec, 4 Apify runs, $0.79 total: US $0.21, UK+IE $0.22, Europe $0.24, AsiaPac+CA $0.12):**
      16,320 reviews since Jan 2025 matched to 534/610 stores (exact match with the 60-store test). Same-store (508 stores
      with 2025 reviews) Jun-Nov 2026 vs 2025: +6% overall; US +0.5%, UK +4%, DE +4%, FR +12%, JP +35%, CA +32%, AU -6%.
      Gaps: reviews track footfall loosely, not sales; 76 stores not found on Google Maps by the search; 2 non-GW places
      dropped (a Japanese mall, a US shop); store ids repeat across countries so stores are keyed id+country.
      Weekly step on (GREVIEWS_ENABLED, ~$0.25/week).
- [x] GW job postings, weekly snapshot of https://jobs.games-workshop.com/search-and-apply (plain HTTP, no Apify needed).
      Save title, location, country, closing date; dedupe same job posted in two languages. Baseline from 8 Dec is in
      Emma's Desktop folder "GAW job postings". Output: data/jan12/gw_jobs_weekly.csv + list of new and closed postings.
      **Result:** scripts/fetch_gw_jobs.py; 8 Dec: 41 listings, 34 unique roles (matches Emma's baseline): retail stores 14,
      trade sales 7, design 5, marketing 5, manufacturing 2, support 1; UK 14, Spain 6, US 4, Japan 4, Germany 3, China 2,
      Canada 1. New/closed roles in gw_jobs_changes.csv from next week. Weekly step on (JOBS_ENABLED, 1 request).
- [x] Amazon review counts from Keepa (no Apify): review-count history (COUNT_REVIEWS) for the Armageddon boxes, Kill Team,
      and the 42-product basket on .com and .co.uk, Jun 2025 to now. New reviews per week is a sales-volume proxy.
      Output: data/jan12/amazon_review_counts_weekly.csv.
      **Result:** 38 products, 36 with review history. New reviews, Sep-Nov 2026 vs 2025, excluding Armageddon (new):
      UK 456 → 443 (-3%), US 313 → 371 (+19%); Jun-Aug +18% in both. Armageddon adds 112 UK / 62 US Sep-Nov. UK paint
      197 → 260, US paint 73 → 131; starter sets down in both. Gaps: no Kill Team ASINs with review history; codex
      listings change by edition; reviews are a small, unknown share of buyers.
- [x] Rerun the Meta Ad Library pull weekly for the Warhammer page (page ID 230219510706368) with
      apify/facebook-ads-scraper, active + inactive, since 2026-06-01. Baseline in "GAW Apify data" (69 ads on 8 Dec).
      **Result:** scripts/fetch_meta_ads.py; weekly step on (META_ADS_ENABLED, Emma accepted that facebook.com robots.txt
      disallows crawling). 69 ads since 1 Jun ($0.40); 52 started Oct-Dec vs 3-4/month in summer; 21 active on 8 Dec
      (12 Christmas gifting, 9 Warhammer Academy). Weekly runs pull only the last 3 weeks. Gap: Meta shows no spend/reach.

## Task 7: Turn snapshots into trends (added 8 Dec by Claude chat)
- [x] Twitch history for Dawn of War 4 and Space Marine 2 from archived SteamDB pages (no new scraping): for each
      Wayback capture of steamdb.info/app/2272360/charts/ and steamdb.info/app/2183900/charts/ (same captures used for
      dow4_weekly.csv), read the "Twitch stats" block (viewers right now, 24-hour peak). Output:
      data/jan12/dow4_twitch_weekly.csv (game, week_since_launch, max 24h Twitch peak in that week, captures). SM2 weeks 1-8.
      TwitchTracker/SullyGnome are behind bot checks; don't try to get around them.
      **Result:** dow4_twitch_weekly.csv (from the same SteamDB Wayback captures; copies kept in data/private/). Peak Twitch
      viewers (max of captured 24h peaks): DoW4 week 1 42,122, week 2 26,300 (1 capture so far); SM2 week 1 195,879, week 2
      41,124, week 3 16,102, week 4 7,529, week 5 2,664. DoW4 week 1 is ~22% of SM2's. Gaps: SM2 weeks 6-8 have no capture;
      peaks are a floor; SM2's Twitch all-time peak (219,951) was set before its early access opened.
- [x] GW job postings history from the Wayback Machine: captures of jobs.games-workshop.com/search-and-apply (and the
      en-GB page if separate) since Jan 2025. Per capture month: count of open roles, store roles, trade sales roles, and
      store-manager roles in cities not on the store finder. Output: data/jan12/gw_jobs_history_monthly.csv. Say plainly
      how many months have a capture.
      **Result:** gw_jobs_history_monthly.csv (+ _roles.csv). 17 of 23 months Jan 2025-Nov 2026 have a capture (none for
      May-Jul 2025, Oct 2025, Feb 2026, Oct 2026). Unique roles 38-59 per capture through Sep 2026 (Aug 58, Sep 59, the
      highest), then 27 on 23 Nov 2026 and 34 live on 8 Dec. Store roles 13-31 (31 in Aug and Sep 2026). Store-manager roles
      in cities not on the store finder: Kyoto (Nov 2025-Jan 2026), Utsunomiya (Mar 2026), Okinawa (Apr-Jul 2026), Berlin
      Spandau / Frankfurter Allee, Hamburg Bergedorf, Ghent (Aug-Sep 2026); "Texas", "Northeast" (Apr 2025) are regions, not
      cities. Gap: one day per month; roles open and close between captures.
- [x] TikTok #tonepro weekly (already pulled by Claude chat, Apify dataset QbZfZaON2P8We6d4W, 300 videos). The hashtag is
      polluted (guitar pedals, cologne, apps), so count only videos whose caption or hashtags match
      warhammer|citadel|40k|miniature|paint|games workshop|sigmar|kill team|wargam|grimdark|space marine.
      Save data/jan12/tiktok_tonepro_weekly.csv (week_start, videos, plays). Claude chat's count: 116 Warhammer videos since
      14 Sep 2026. Weekly re-pull on Mondays is optional; ask Emma before adding it (~$0.90/run).
      **Result:** tiktok_tonepro_weekly.csv: 115 of 300 videos are Warhammer (chat counted 116; same pattern, one
      borderline caption), all since 19 Sep 2026; 949k plays in total, 526k of them in w/c 21 Sep. Videos per week: 19 (w/c
      21 Sep), 7-16 in Oct, 4-10 in Nov, 6 in w/c 30 Nov. Gaps: one pull of 300 videos; plays are counted at pull time.
      Weekly re-pull NOT added (needs Emma's OK; ~$0.90/run would take the Apify plan past $5/month).
- [x] Google review text (Task 7 add-on, no new scraping): re-download the four baseline Apify datasets
      (runs oLxjrMJJ1LW2oAdWz, qWWPrmZmeDA0YMWvB, 33dX1criFXzSje6du, aRPFHb7OsCuGDJsUG) with review text. Keep only
      place_id, store, country, date, stars, text (and Google's translated text if present). Drop reviewer names/IDs.
      Do this first: free-plan Apify storage expires.
      Outputs: data/jan12/google_reviews_text.csv.gz; data/jan12/google_reviews_themes_monthly.csv = per month and
      country, count of reviews mentioning each theme (case-insensitive, any language you can match):
      tone pro / paint; kill team / armageddon; out of stock / sold out / no stock; price / expensive; staff / helpful;
      event / painting night / tournament; new player / beginner / kid; plus average stars per month.
      Compare Jun-Nov 2026 vs Jun-Nov 2025 on the same 508 stores. Save 5-10 short example quotes per theme (no names)
      to data/jan12/google_reviews_theme_examples.csv. Report counts as facts; no interpretation.
      **Result:** 16,320 GW-store reviews since Jan 2025, 12,166 with text. Repo is PUBLIC, so the full text stays local
      (data/private/, git-ignored); committed: google_reviews_themes_monthly.csv, _themes_yoy.csv, _theme_examples.csv
      (quotes that might name staff removed). Same 508 stores, Jun-Nov 2025 → 2026 (reviews with text 3,070 → 3,289):
      paint/Tone Pro 465 → 583 (15.1% → 17.7%); Tone Pro by name 0 → 13; Kill Team/Armageddon 17 → 26; out of stock 17 → 20;
      price/expensive 88 → 101 (2.9% → 3.1%); staff/helpful 1,875 → 2,039; events/tournaments 70 → 47 (2.3% → 1.4%);
      new player/beginner/kid 427 → 544 (13.9% → 16.5%); average stars 4.69 → 4.67.
      Gaps: keyword matching (EN + DE/FR/ES/IT/NL/JA terms, translations where Google gave them), not sentiment; reviewer
      names never kept.

## Task 8: Keep everything tracked through Jan 12 (added 9 Dec by Claude chat)
Goal: nothing we used in the Jan 12 doc stops updating, and nothing that can't be re-pulled later gets lost.
Already automatic (leave as is): daily GW stock, paint stock, store finder, indie panel, rival paints, Kill Team daily,
Element Games; Mondays: Amazon top-100, GW jobs, Google reviews, Meta ads.
- [x] Steam: steam_monthly_history.csv stopped on 4 Sep 2026 (dashboard "Monthly Avg Players" is stale). Add a monthly
      step (1st of month) that refreshes it from SteamCharts and add Dawn of War 4 (app 2272360) as a fifth game.
      **Result:** scripts/fetch_steam_monthly.py (SteamCharts, 5 requests, free; append-only). Runs on the 1st and every
      Monday as a backup. Backfilled Sep-Nov 2026 now (e.g. SM2 Oct 17.4k avg, Nov 10.5k; TW:WH3 Oct 41.7k). Dawn of War IV
      added to the file and the dashboard's Steam table; its first full month (Dec) lands 1 Jan, shows "—" until then.
- [x] Dawn of War 4 weekly: add a weekly step (Mondays) that appends this week's peak players, top-seller rank, review
      count/positive % and Twitch peak to dow4_weekly.csv / dow4_twitch weekly, through week 8 (late Jan). Use the same
      source as now (SteamDB via Wayback; if no capture exists that week, request one with web.archive.org/save/ first).
      Don't get around bot checks.
      **Result:** scripts/dow4_weekly_update.py, Mondays; stops itself after week 8. Reads new SteamDB captures from
      Wayback (steamdb.info robots.txt allows /app/*/charts/), asks web.archive.org/save/ once if the week has none,
      adds Twitch to dow4_snapshots.csv, rebuilds DoW4 rows of dow4_weekly / dow4_twitch_weekly (SM2 untouched).
      Free. First run today found 4 new captures: week 2 now 3 captures, peak 70,798, 1,670 new reviews (75% positive).
      Gap: if SteamDB's bot check blocks the archiver, that week has no capture (not worked around).
- [x] Keepa Armageddon price/sellers/rank (keepa_jan12.py): run it weekly (Mondays) so armageddon_amazon_daily.csv keeps
      going past 8 Dec. Keepa keeps history, so this is about keeping the file current, not about losing data.
      **Result:** Monday step, ~26 Keepa tokens/week (key now read from the Actions secret too). Ran today: file current to 9 Dec.
- [x] eBay sold listings only go back ~90 days and can't be re-pulled later. No automated scraper (eBay blocks bots;
      Apify would cost credit). Instead add a line to docs/claude_code_tasks.md and the README: "Emma re-exports eBay
      sold listings (UK + US, main box + Kill Team) before 1 Feb 2027" so Sep-Dec is never lost.
      **Result:** reminder added to README.md (Manual reminders) and below. Not automated (by design).
- **Emma re-exports eBay sold listings (UK + US, main box + Kill Team) before 1 Feb 2027** so Sep-Dec is never lost.
- [x] Dashboard: add a "Jan 12" panel linking the data/jan12 tables is NOT needed now; just confirm the daily run
      still regenerates index.html and nothing in data/jan12 is overwritten by the daily job.
      **Result:** confirmed. The daily job regenerates index.html every run (last 5 bot commits all include it) and only
      commits its own data/jan12 files (armageddon_killteam_daily/flips); weekly steps write only their own files.
      Also fixed: weekly steps now run on the first run after a missed Monday (GitHub dropped 9 Dec's 07:15 run), tracked
      in data/weekly_last_run.txt so a failed step can't trigger a daily re-run of paid Apify pulls.
Report which steps you added, their cost (Keepa tokens / Apify $), and anything you couldn't automate.

## Task 9: Is Tone Pro on Amazon? (quick check, added 9 Dec by Claude chat)
- [x] Search Keepa (product finder / search, few tokens) on amazon.co.uk and amazon.com for "Tone Pro" Citadel/Warhammer
      Colour paints and the Tone Pro sets. Report: how many listings exist, who sells them (Amazon itself or third-party),
      price vs GW list, current sales rank and category, and since when they've had a rank.
      **Result:** yes. amazon.co.uk: ~198 Tone Pro + 4 Tech Pro listings (Keepa finder; GW pots plus a "Warhammer Colour"
      brand listing per colour with the 5 steps as variations, and one £575 full-range listing). amazon.com: at least 12
      GW pots (finder count of 1,329 is unreliable, brand filter didn't hold). All third-party: Amazon sells none. Price
      £7.99-10.65 vs GW £4.10 (+95-160%); US $10.65-12.99 vs $6.75 (+58-92%). Ranked since late Oct (UK) / mid-Nov (US);
      best UK #276 in Tabletop & Miniature Gaming (66k in Toys & Games), best US #37k in Arts, Crafts & Sewing. 0-1 reviews each.
- [x] If there are listings with ranks, add up to 10 of them to the weekly Monday Keepa step (rank + review count) so
      we can watch Tone Pro on Amazon through Christmas. If none, just say so and change nothing.
      **Result:** scripts/keepa_tonepro_weekly.py, Monday step, ~20 tokens/week: 5 best-ranked per marketplace (Blackstone
      Void 5/1, Hawkshroud Yellow 3, Bloodtoof Red 3/4, Ultramar Blue 3, Tech Pro Shading Medium). Rebuilds weekly
      rank / Tabletop sub-rank / reviews / lowest price / offers from 20 Oct each run → data/jan12/amazon_tonepro_weekly.csv.

## Task 10: Amazon top 100 daily instead of weekly (added 9 Dec by Claude chat)

Emma approved this. Cost is about 100 Keepa tokens a day (2 lists × 50) plus a few lookups for new products.

- [x] In `.github/workflows/daily_stock.yml`, make the "Amazon top-100 snapshot (Keepa)" step run every day instead of
      only when `monday == 'true'`. Leave all the other weekly steps (Armageddon, DoW4, jobs, Google reviews, Meta ads) on Monday.
      **Result:** done 9 Dec: the top-100 step runs every day through 12 Jan 2027 (then back to Mondays); Armageddon,
      Tone Pro, DoW4, jobs, Google reviews, Meta ads stay weekly (Monday, or first run after a missed Monday).
- [x] Keep `data/jan12/online_amazon_top100_snapshots.csv` as one row per product per day, and don't overwrite earlier days.
      **Result:** append-only, one row per product per day (200 rows on 9 Dec); daily counts in online_amazon_top100_daily.csv.
- [x] In `online_amazon_top100_weekly.csv`, give each week the average daily count of GW products in the top 100
      (UK and US separately), plus the best GW rank that week and how many days went into the average.
      Week-on-week comparisons should use those weekly averages.
      **Result:** weekly = average daily GW count (UK, US separately), average in top 10, best GW rank, min/max, days
      used, week-on-week change of the averages. Week of 7 Dec so far (2 days): UK 36.5 (43 on 8 Dec, 30 on 9 Dec), US 25.5.
- [x] Keep it running through Jan 12, 2027. Make sure the Keepa wait-for-tokens logic still leaves room for the
      Monday steps, so nothing else gets starved.
      **Result:** the top-100 step runs first in the weekly job; Monday steps (~46 tokens: Armageddon ~26, Tone Pro ~20) wait for the bucket to refill
      (1/min) inside the 210-min timeout, so ~100 + ~46 tokens fit on Mondays. New verify job flags a missing day.
- [x] Report back: confirm the first daily run worked and show the token balance after it.

      **Result:** first daily cloud run 9 Dec (run 48347246589) succeeded. It waited 54 min for tokens because my local
      test runs had left the balance at -50; balance after the run: 0 (refills 1/min, ~1,440/day vs ~100 used).
## Task 11: Recheck the Amazon basket review counts (added 9 Dec by Claude chat)

The doc quotes your Task 5/6 result: new reviews on the 42-product basket (Armageddon excluded), Sep-Nov 2026 vs 2025,
UK 456 -> 443 (-3%), US 313 -> 371 (+19%), Jun-Aug +18% in both. Claude chat could not rebuild these numbers from
`data/jan12/amazon_review_counts_weekly.csv`:
- Summing `new_reviews_this_week` by calendar month of week_start gives UK 451 -> 434 (-4%), US 311 -> 318 (+2%);
  Jun-Aug UK +12%, US +10%.
- Taking reviews_total at the end of the period minus the start, per ASIN, gives UK 405 -> 423 (+4%), US 271 -> 318 (+17%).
- The paint and starter-set splits do match (UK paint 196 -> 259, US paint 73 -> 131; starter sets down in both).

- [x] Pick ONE method and say which one it is. Preferred: per ASIN, reviews_total on the last day of the period minus
      the last day before it, using Keepa's raw COUNT_REVIEWS history (not the weekly file), with exact month boundaries.
      **Result:** method = the preferred one: per ASIN, Keepa raw COUNT_REVIEWS in force at 23:59 UTC on the last day of
      the period minus the last day before it (31 May / 31 Aug / 30 Nov), from the cached 9 Dec pull (0 tokens). Negatives kept (none occurred).
- [x] Use the same ASINs in both years. Only count products that have review history covering both periods. Report how
      many ASINs that is per market, and list any you dropped and why.
      **Result:** kept UK 18 of 25, US 10 of 17. Dropped 14, all because review history starts after 31 May 2025: the
      2026 Starter Set (UK+US), and 2025-edition Combat Patrols (Death Guard, Emperor's Children, Thousand Sons, Space
      Wolves, Black Templars, Tyranids, Grey Knights; Custodes 2026). List in amazon_reviews_basket_recheck_asins.csv.
- [x] Report missing data: per market, how many ASIN-weeks have no review value in each period, and whether a gap
      straddles a period boundary.
      **Result:** kept ASINs: 0 ASIN-weeks without a review value in any period, except 1 US week (Jun-Aug 2025). All 42:
      UK 85/350 (Jun-Aug 25), 31/325 (Sep-Nov 25), 25/350, 9/350; US 78/238, 20/221, 11/238, 0/238 (= the dropped products).
      Keepa stores changes only; 10 kept ASIN-periods have >30 days between points across a boundary (34-53 d; one US
      codex unchanged for 3 years), so a few reviews may sit in the neighbouring period.
- [x] Output: Jun-Aug and Sep-Nov, 2025 vs 2026, UK and US: totals, % change, and the split by group (paint, combat
      patrol, starter set, codex). Save to data/jan12/amazon_reviews_basket_recheck.csv and explain in 3-4 lines why your
      earlier numbers differed.
      **Result:** data/jan12/amazon_reviews_basket_recheck.csv. Same 28 ASINs, 2025 → 2026:
      UK Jun-Aug 384 → 319 (-17%), Sep-Nov 372 → 342 (-8%); US Jun-Aug 264 → 191 (-28%), Sep-Nov 229 → 217 (-5%).
      Sep-Nov by group: paint UK 196 → 263 (+34%), US 73 → 125 (+71%); combat patrol UK 60 → 49, US 85 → 68;
      starter set UK 41 → 8, US 71 → 24; codex UK 75 → 22, US 0 → 0.
      Why the earlier numbers differed: (1) they mixed ASINs: products launched mid-2025 or 2026 (new Combat Patrols,
      2026 Starter Set) added reviews in 2026 but had no 2025 base, which lifted 2026; (2) negative weekly changes were
      clipped to 0; (3) periods were Monday-start weeks, not exact months. Caveat on this method: the same-ASIN set is
      older products whose reviews naturally slow; GW's demand moved to the new editions, so this understates the
      category. Paint (same products both years) is the cleanest like-for-like signal: up in both markets.
- [x] Don't change anything else. This is a recheck only (0 or a few Keepa tokens).
      **Result:** nothing else changed (new script scripts/recheck_amazon_reviews_basket.py, 0 Keepa tokens). The Task 6
      result line above still shows the old numbers; superseded by this recheck.
- [ ] Follow-up (added after the recheck): also give the same-ASIN Sep-Nov totals without codexes (Amazon re-lists
      codexes per edition) and the paint total without Nuln Oil (UK 21 -> 80, US 39 -> 81 in the weekly file),
      since one paint may drive most of the paint rise. Add as columns/rows in amazon_reviews_basket_recheck.csv.

## Task 12: Track what Reddit is saying (added 9 Dec by Claude chat)

**Approved 9 Dec:** PLC signed off on automated Reddit collection. Go ahead. Keep it light: Arctic Shift only, polite
rate (the existing WAIT), counts plus short quotes in the repo, full text in data/private/.

Emma wants Reddit tracked so the dashboard picks up what hobbyists say about Tone Pro, paints and Warhammer
in general. Right now we only have `scripts/fetch_reddit_intel.py` (top posts 2023-2025, one-off, not in the
workflow) and `data/reddit_members_weekly.csv` (last row Sep 4, 2026). Nothing tracks ongoing discussion.

- [ ] Source: the Arctic Shift API (free, already used in fetch_reddit_intel.py), posts AND comments. No Reddit login, no
      Apify, no bot-check workarounds. If Arctic Shift is down or limited, say so and stop; don't switch sources without asking.
- [ ] Subreddits: Warhammer, Warhammer40k, minipainting, killteam, ageofsigmar, WarhammerCompetitive, Grimdank, 40kLore
      (drop any that don't exist or return nothing, and say which).
- [ ] Topics (case-insensitive keyword groups; put the list in config/reddit_topics.csv so we can edit it):
      Tone Pro / Warhammer Colour / Tech Pro; Contrast paint (incl. "discontinued", "cut", "removed"); Nuln Oil and other
      shades; paint price; Armageddon / Kill Team; Dawn of War 4 / DoW4; Space Marine 2; price increase; "sold out" /
      "restock" / "out of stock"; starter set; new edition / 11th edition; Warhammer store / GW store.
- [ ] Backfill Jun 2025 to today, then add a weekly step on Monday (Mondays only). Output:
      data/jan12/reddit_mentions_monthly.csv (month, subreddit, topic, posts, comments, total score) and a weekly
      version. Same months a year apart where we have both (e.g. Nov 2025 vs Nov 2026).
- [ ] Text stays local: full post/comment text goes to data/private/ (already git-ignored), same rule as Google reviews.
      Commit only counts, plus at most 3 short quotes (under 15 words) per topic per month, with link and date.
- [ ] Also refresh data/reddit_members_weekly.csv weekly for the same subreddits.
- [ ] Report: per topic, Nov 2025 vs Nov 2026 mention counts; the 5 highest-scoring Tone Pro threads since launch (title,
      date, score, link); anything unusual (spikes, a topic that came from nowhere). Facts only, no interpretation.
- [ ] **Go beyond the fixed subreddit list (Emma's ask):** catch discussion anywhere on Reddit, not just the main
      Warhammer subs. Two parts:
      1. *Sitewide search for distinctive terms*: "Tone Pro", "Nuln Oil", "Games Workshop", "Citadel paint",
         "Warhammer Colour", "Kill Team Armageddon", "Dawn of War 4"/"Dawn of War IV". First test whether Arctic Shift allows
         keyword search with no subreddit filter. If it does, use it. If it needs a subreddit, say so and use part 2 only.
         Don't search sitewide for the bare word "Warhammer"; it's too noisy. Don't use Reddit's own API or reddit.com
         search pages without asking Emma first (Reddit's terms for business use).
      2. *Discovery*: once a month, list which subreddits mentioned those terms in the last 30 days and how often. Add any
         with 5+ mentions a month to the tracked list (e.g. faction subs like Tau40k or Necrontyr, wargaming, miniatures,
         HobbyDrama) and log what was added, and when, in config/reddit_subreddits.csv.
      Keep counts split by subreddit, so "main Warhammer subs" and "everywhere else" can be shown separately.
- [ ] **Let our own data pick Reddit search terms (feedback loop):** each Monday, build an "auto" list of extra terms
      from what our other data flags that week, and search Reddit for them alongside config/reddit_topics.csv:
      - Amazon: any basket product whose weekly new reviews or sales rank moved a lot vs its own last 8 weeks
        (e.g. Nuln Oil), and any GW product newly in the top 100.
      - GW webstore and indie scraper: products that went sold out or came back this week.
      - Google store review themes: a theme whose weekly count or average stars moved a lot.
      Save the list to config/reddit_terms_auto.csv (term, source, reason, date added), and keep each term for 8 weeks
      unless it's flagged again.
      Reverse direction: list terms that newly show up often on Reddit (product names, "sold out", "price increase")
      in data/jan12/reddit_suggested_terms.csv for Emma to review. Don't add them to our other trackers automatically.

## Task 13: Add star ratings per theme to the Google review themes (added 9 Dec by Claude chat)

- [ ] In scripts/build_google_review_themes.py, for each theme and each period (Jun-Nov 2025, Jun-Nov 2026, same-store,
      written reviews only), add the average stars and the share of reviews rated 1-3 stars. Also add an "all written
      reviews" row. Save as data/jan12/google_reviews_themes_stars_yoy.csv, and keep it updating with the weekly run.
      Claude chat already ran this once from data/private on Emma's Mac. Expected: all 4.64 -> 4.62 (9% -> 10% at 1-3 stars),
      out_of_stock 3.76 -> 2.85 (41% -> 55%), tone_pro 2026 4.69 (13 reviews). Confirm you get the same numbers.


## Task 14: Get more indie stores with real stock counts (added 9 Dec by Claude chat)

**TOP PRIORITY (Emma, 9 Dec 10:04):** do the store discovery below before Tasks 12 and 13. Every day a store is added
earlier is another day of sell-through data before Jan 12. Add stores to the daily run as soon as each is confirmed, and
don't wait to finish the whole search.

Tone Pro sell-through (Ask 1) rests on only 5-8 stores whose counts actually move (the 17.2% vs 14.4% figure is from
5 stores). Goal: as many stores as possible with counts that fall as paint sells, before Jan 12. No bot-check
workarounds, no add-to-cart tricks, no logins; only what each shop shows the public.

- [ ] Audit the current panel (config/indie_paint_panel.csv, ~115 rows): for each active store, classify the last 4 weeks
      of data as moving counts / in-stock only / capped / frozen / erratic / broken. Report the counts per class and list
      the moving-count stores. Fix any store that's "broken" because of a scraper problem (changed URL, collection renamed).
- [ ] Re-run scripts/discover_indie_shopify.py against the current store finder (8,402 indies; it last ran Oct 13), adding
      AU and DE alongside US/GB/CA. Include the three Shopify shops the source audit says the first scan missed (Tyton
      Games, Game Realm, Cardrade). Keep only shops whose public pages or product JSON show a real stock number.
- [ ] Add every new store with real counts to the panel and the daily run. Report: how many stores now have moving counts
      (by country), and the date each new one started. New stores have no history before they're added, so list the
      sell-through comparison twice: the original 5 stores (Oct 24 onward) and all moving-count stores (from their
      start date).
- [ ] Keep request rates as in the existing fetchers (polite, robots.txt respected).

## Task 15: Which stores dropped off the store finder on Dec 2? (quick check, added 9 Dec by Claude chat)

On Dec 2 the store finder lost 144 independents (20 of them tagged Full Pro range) in one day.
- [x] Compare the Dec 1 and Dec 2 store-finder snapshots and list the stores that disappeared: name, country, city,
      store type/tags, Full Pro yes/no. Save to data/jan12/storefinder_drop_2026-12-02.csv.
      **Result:** the Dec 1 and Dec 2 per-store snapshots don't exist: the daily runs 12 Nov-7 Dec were lost (100 MB
      push failure) and the run logs printed only totals (recovered_storefinder_daily.csv: indies 8,544 → 8,400, Pro
      3,089 → 3,069 on Dec 2), not names. Closest exact list: independents in the 11 Nov snapshot and gone in the 8 Dec
      one = 245 stores, which contain the Dec 2 drop → data/jan12/storefinder_drop_2026-12-02.csv (name, country, city,
      region, range tag, Full Pro, first seen, back on list). Can't split the 245 by day.
- [x] Summarise in 3-4 lines: counts by country and by store type; whether they're clustered (one country, one type,
      online-only, etc.); and how many have reappeared on the list since Dec 2 (check every daily snapshot to today).
      **Result:** 245 dropped 11 Nov → 8 Dec: GB 51, FR 44, ES 34, IT 21, DE 18, NL 9, AU 8, CZ 7, BE 6, PL 5, US 4,
      CA 1, 18 other countries 1-4 each. Range: 174 BSF (20-paint Warhammer Colour tier), P150 31, P210 17, P360 9, no
      label 14; Full Pro 27 (GB 9, FR 4). Clustered: Europe (231 of 245) and the smallest paint tier (71% BSF); 93 were
      first listed in Oct 2026, 92 in Jun 2025. Back on the list: totals flat at 8,402 from Dec 3 to Dec 9 (+2 on Dec 3);
      by name, 5 are listed again on Dec 9 with the same name and city (new map position) and 2 under the same name in
      another city; 238 not back. Per-day check Dec 3-7 not possible (snapshots lost).
- [x] Facts only. No new scraping needed.
      **Result:** no new scraping; from saved snapshots, the change log and the recovered run-log totals.

## Task 16: Make sure daily data can't be lost silently again (added 9 Dec by Claude chat)

Task 15 found the daily store-finder snapshots for Nov 12 - Dec 7 were lost (100 MB push failure). Emma wants no more silent losses.
- [x] Confirm what caused it and that it's fixed: which file(s) hit GitHub's 100 MB limit, and how they're handled now
      (split, compress, rotate, or keep big raw files out of git and save them elsewhere, e.g. gzip + a dated archive folder
      on Emma's Mac). Check every daily/weekly output, not just the store finder.
      **Result:** cause: data/indie_paint_panel_daily.csv (one file, every day appended) passed 100 MB on 12 Nov, so
      GitHub rejected every push 12 Nov-7 Dec and each day's data was thrown away. Runs were red, but nobody saw the emails. Fixed 8 Dec:
      the panel is now one gzip file per day (data/indie_paint_panel_daily/YYYY-MM/, 12 MB for 32 days) and the
      rival file is gzipped; the old 97 MB CSV is git-ignored on Emma's Mac (every date also in the gzip files).
      Checked all tracked files: largest now gw_stock_daily.csv 6.2 MB (~2 years of headroom at current growth).
- [x] Add a guard step at the end of daily_stock.yml: fail the run (so GitHub emails Emma) if the push fails, if any
      expected output file wasn't updated today, or if any file is over 90 MB.
      **Result:** new `verify` job (scripts/check_daily_outputs.py) runs after both jobs on a fresh checkout of
      main: red if any expected output (GW stock, paint SKUs, warehouses, store finder, Element, indie panel file,
      rival, Kill Team, product pages when due, Amazon top 100, weekly marker on Mondays) has no row dated today on
      GitHub, or a tracked file is over 90 MB. Push failures already turn the run red (3 tries then exit 1); the
      90 MB pre-check and Slack DM (tested 8 Dec, delivered) were added 8 Dec; the alert now also covers `verify`.
- [x] Recover what you can for Nov 12 - Dec 7 from anything still around (run artifacts, caches, logs) and list what's
      gone for good.
      **Result:** recovered (from run logs, still kept by GitHub): daily totals for store finder, GW paint lines,
      Pro warehouse stock, Pro out-of-stock names (24 Nov on), paints listed per indie store → data/jan12/recovered_*.
      Amazon Armageddon daily is complete (Keepa history). No run artifacts or caches from the window (only Pages
      deploys from 8 Dec); Wayback has no store-finder capture after 5 Apr 2026. Gone for good (12 Nov-7 Dec):
      per-store store-finder lists, indie panel units on hand, rival paint counts, GW.com per-product stock,
      Element Games, Kill Team Armageddon daily, product-page counts (step also off 2 Nov-7 Dec).
- [x] Report back in 3-4 lines.
      **Result:** see the three lines above; the reply to Emma has the 3-4 line summary.

## Task 17: Warhammer 40,000 app rank, App Store and Google Play (added 9 Dec by Claude chat)

Oleg asks for the Warhammer 40,000 app's store rank weekly since June: if people shifted from warhammer.com to the
app, that changes the read on falling website traffic. Free sources only; no logins, no bot-check workarounds.

- [x] Find the app's IDs: App Store (iOS) and Google Play (package name). Also note "Warhammer: The App"/companion apps
      if GW has more than one.
      **Result:** Warhammer 40,000: The App = iOS id6443503982 (Lifestyle, Jun 2023), Android com.gamesworkshop.w40k
      (500K+ downloads). GW also has: (OLD) 40k app id1207779766 / com.gamesworkshop.warhammer40k, Age of Sigmar
      id6467856784 / com.gamesworkshop.aos4, Kill Team id6479447973 / com.gamesworkshop.kt3, Warhammer TV, Paint
      Warhammer, Black Library. No separate "Warhammer: The App" found.
- [x] History, Jun 2025 to today: use Wayback Machine captures of the app's App Store and Google Play pages (US and UK
      storefronts) and record any chart position shown (e.g. "#45 in Reference"), rating count and rating, per capture
      date. Also check Wayback captures of Apple's top-chart pages for the app's category. Save to
      data/jan12/app_rank_history.csv (date, store, country, category, rank, ratings_count, rating, source_url).
      **Result:** data/jan12/app_rank_history.csv: App Store US 35 dated captures (Sep 2024 → 4 Dec 2026), UK 1,
      Google Play 25 (Jan 2024 → 16 Jun 2026, storefront country unknown); Apple Lifestyle chart pages 70 captures (US
      Jun-Nov 2025, UK Jun-Aug 2025). No capture shows a chart position: the app pages carry no "#N in Lifestyle"
      badge and the chart pages (top ~6-12 free) never list it. So no rank history exists; ratings counts do.
- [x] Going forward: add a daily step that reads Apple's public top-chart feed (top free, the app's category, US and UK)
      and records the app's position if listed (blank if not). Same for Google Play only if a public, no-login source exists.
      Save to data/jan12/app_rank_daily.csv.
      **Result:** scripts/fetch_app_rank_daily.py, daily step in daily_stock.yml (also checked by the verify job):
      Apple top-free RSS, all apps and Lifestyle, US + GB (Apple serves the top 100 only), Google Play Lifestyle
      top-charts page US + GB (public page shows the first ~60 only, so position is approximate), plus ratings
      counts from Apple's Lookup API and the Play page → data/jan12/app_rank_daily.csv. First read 10 Dec: not in
      any of those charts.
- [x] Rating counts over time are a usable stand-in for installs if ranks are sparse: report both.
      **Result:** both kept. Play's rating differs by storefront, but its reviews count is worldwide, so the count is
      comparable across captures; the Play rating in Wayback captures is not (unknown storefront).
- [x] Report: what history exists (how many dated points per store), June-to-now direction, and same months last year where
      available. Facts only.
      **Result:** App Store US ratings +61/month Jun-Dec 2026 (1,266 → 1,650) vs +23/month same months 2025
      (1,019 → 1,166); Google Play reviews (worldwide) +214/month (6,046 → 7,341) vs +119/month in 2025 (4,897 →
      5,414, May-Sep). The 2026 rise is front-loaded: +181 US ratings 18 Jun → 5 Jul, ~55/month Jul-Oct, flat since
      27 Oct (1,652 → 1,650). Play downloads band moved 100K+ → 500K+ between 24 Dec 2024 and 14 Jan 2025.
