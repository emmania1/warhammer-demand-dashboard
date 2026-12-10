"""check_daily_outputs.py — last step of the daily run (Task 16): turn the run red if today's data didn't land.

Run on a FRESH checkout of main after both jobs have pushed, so it checks what is actually on GitHub, not what the
runner wrote locally (12 Nov - 7 Dec 2026: every push was rejected at GitHub's 100 MB limit and the day's data lost).
Fails (exit 1, one ::error:: line per problem) if:
  - an expected daily/weekly output has no row dated today (UTC),
  - any tracked file is over 90 MB (GitHub rejects 100 MB).
A failed run sends GitHub's failure email and the Slack DM (alert job).

  python scripts/check_daily_outputs.py            # daily + weekly checks
  python scripts/check_daily_outputs.py --no-daily  # manual top-100-only run: weekly checks only
Env (from the workflow): PANEL_ENABLED, RIVAL_ENABLED, KILLTEAM_ENABLED, PAGE_QTY_ENABLED, WEEKLY_DUE, TOP100_DUE.
"""
import gzip, os, sys, subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent.parent
TODAY = datetime.now(timezone.utc).strftime("%Y-%m-%d")
LIMIT_MB = 90
on = lambda k: os.environ.get(k, "").lower() == "true"


def has_today(path: Path) -> bool:
    """True if any line of the file starts with today's date (CSV first column = date)."""
    if not path.exists():
        return False
    op = gzip.open if path.suffix == ".gz" else open
    with op(path, "rt", encoding="utf-8", errors="replace") as f:
        return any(line.startswith(TODAY) for line in f)


def main():
    daily = "--no-daily" not in sys.argv
    expect = []                                                  # (file, why)
    if daily:
        expect += [("data/gw_stock_summary.csv", "GW.com stock"), ("data/gw_paint_stock_summary.csv", "paint SKUs"),
                   ("data/gw_paint_stock_regions_summary.csv", "paint SKUs by warehouse"),
                   ("data/gw_storefinder_summary.csv", "store finder"), ("data/element_games_stock_daily.csv", "Element Games"),
                   ("data/jan12/app_rank_daily.csv", "Warhammer 40k app rank / ratings")]
        if on("PANEL_ENABLED"):
            expect.append((f"data/indie_paint_panel_daily/{TODAY[:7]}/{TODAY}.csv.gz", "indie panel (file for today)"))
        if on("RIVAL_ENABLED"):
            expect.append(("data/rival_paint_qty.csv.gz", "rival paint counts"))
        if on("KILLTEAM_ENABLED"):
            expect.append(("data/jan12/armageddon_killteam_daily.csv", "Kill Team Armageddon"))
        if on("PAGE_QTY_ENABLED"):
            wd = str(datetime.now(timezone.utc).weekday())
            cfg = (ROOT / "config/page_qty_stores.csv").read_text(encoding="utf-8").splitlines()
            hdr = cfg[0].split(",")
            due = [l for l in cfg[1:] if l.split(",")[hdr.index("weekday")] == wd and l.split(",")[hdr.index("active")].lower() == "true"]
            if due:
                expect.append(("data/page_qty_weekly.csv", f"product-page counts ({len(due)} store(s) due today)"))
    if on("TOP100_DUE"):
        expect.append(("data/jan12/online_amazon_top100_snapshots.csv", "Amazon top 100"))
    if on("WEEKLY_DUE"):
        expect.append(("data/weekly_last_run.txt", "weekly steps (marker)"))

    problems = []
    for f, why in expect:
        p = ROOT / f
        if not has_today(p):
            problems.append(f"{f} has no {TODAY} data on main ({why}) — the step failed or the push didn't land")
        else:
            print(f"  ok  {f}")
    tracked = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True).stdout.split("\0")
    for f in filter(None, tracked):
        p = ROOT / f
        if p.is_file() and p.stat().st_size > LIMIT_MB * 1048576:
            problems.append(f"{f} is {p.stat().st_size / 1048576:.1f} MB (limit {LIMIT_MB} MB; GitHub rejects 100 MB) — gzip or split it")
        elif p.is_file() and p.stat().st_size > 50 * 1048576:
            print(f"::warning::{f} is {p.stat().st_size / 1048576:.1f} MB (guard fails at {LIMIT_MB} MB)")
    for msg in problems:
        print(f"::error::{msg}")
    if problems:
        sys.exit(1)
    print(f"✓ all {len(expect)} expected outputs have {TODAY} data on main; no tracked file over {LIMIT_MB} MB")


if __name__ == "__main__":
    main()
