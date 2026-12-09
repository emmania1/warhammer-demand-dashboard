# warhammer-demand-dashboard

Public-data demand tracking for Games Workshop / Warhammer. The dashboard (`index.html`) is rebuilt by the daily
GitHub Action (`.github/workflows/daily_stock.yml`); Jan 12 write-up tables live in `data/jan12/`.

## Manual reminders

- **Emma re-exports eBay sold listings (UK + US, main box + Kill Team) before 1 Feb 2027** so Sep-Dec is never lost.
  eBay only shows ~90 days of sold listings, they can't be re-pulled later, and there is no automated scraper
  (eBay blocks bots). Drop the exports in `GAW eBay data/` and rerun `scripts/build_semrush_ebay_jan12.py`.
