"""
recover_from_run_logs.py — rebuild what the failed daily runs (12 Nov – 8 Dec 2026) printed to their
GitHub Actions logs. The pushes were rejected (100 MB file limit) so the data files were lost, but each
run logged daily totals. Units on hand per paint were NOT printed, so they cannot be recovered.

  python scripts/recover_from_run_logs.py <dir of downloaded logs>
  (logs: gh api repos/<repo>/actions/jobs/<snapshot job id>/logs > <run id>.log)

Outputs (data/jan12/), one row per date (last run of the day wins):
  recovered_storefinder_daily.csv   GW stores, coming soon, indie stockists, Full Pro range indies
  recovered_gw_paint_lines_daily.csv  en-US webstore: products / out of stock / status A,P,O per paint line
  recovered_gw_pro_warehouse_daily.csv Pro line (Tone Pro + Tech Pro) products / out of stock / pre-order per warehouse
  recovered_gw_pro_oos_names.csv    names of Pro paints out of stock (en-US list printed by the job)
  recovered_panel_listed_daily.csv  per indie store: paints listed per line (a fall = paints delisted)
"""
import re, sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).parent.parent
OUT = ROOT / "data" / "jan12"
TS = re.compile(r"^.*?\d{4}-\d\d-\d\dT[\d:.]+Z ?")

def parse(path):
    lines = [TS.sub("", l.rstrip("\n")).lstrip("﻿") for l in open(path, encoding="utf-8", errors="replace")]
    run = path.stem
    out = {k: [] for k in ("sf", "lines", "wh", "names", "panel")}
    d_paint = d_panel = None; in_pro = False
    for l in lines:
        if m := re.match(r"GW Paint Stock Fetcher \(Algolia\) — (\S+)", l): d_paint = m[1]; continue
        if m := re.match(r"Indie paint panel — (\S+)", l): d_panel = m[1]; continue
        if m := re.match(r"\s+(\S+) \[live\s*\] GW\s+(\d+) \((\d+) coming soon.*?indie\s+(\d+)\s+Pro-range indies\s+(\d+)", l):
            out["sf"].append({"date": m[1], "run": run, "gw_stores": int(m[2]), "gw_coming_soon": int(m[3]),
                              "indie_stockists": int(m[4]), "full_pro_range": int(m[5])}); continue
        if d_paint and (m := re.match(r"\s{2}([A-Z][A-Za-z ]+?)\s+(\d+)\s+(\d+)\s+[\d.]+%\s+\d+\s+\d+\s+\d+\s+(\d+)/(\d+)/(\d+)$", l)):
            out["lines"].append({"date": d_paint, "run": run, "line": m[1], "products": int(m[2]), "out_of_stock": int(m[3]),
                                 "status_A": int(m[4]), "status_P": int(m[5]), "status_O": int(m[6])}); continue
        if "Pro SKUs out of stock today" in l: in_pro = True; continue
        if in_pro:
            if m := re.match(r"\s+\S+ (Tone Pro: .+|Tech Pro: .+)$", l):
                out["names"].append({"date": d_paint, "run": run, "paint": m[1].strip()}); continue
            if l.strip(): in_pro = False
        if d_paint and (m := re.match(r"\s+(ingleburn|lenton|memphis)\s+(\d+)/(\d+)/(\d+)$", l)):
            out["wh"].append({"date": d_paint, "run": run, "warehouse": m[1], "products": int(m[2]),
                              "out_of_stock": int(m[3]), "preorder": int(m[4])}); continue
        if d_panel and (m := re.match(r"\s{2}(\w+)\s+(ok|blocked[^r]*|error[^r]*)\s+req=(\d+)\s+seen=(\d+)\s+base=(\d+)\s+layer=(\d+)\s+tone_pro=(\d+)", l)):
            out["panel"].append({"date": d_panel, "run": run, "store_id": m[1], "status": m[2].strip(), "requests": int(m[3]),
                                 "seen": int(m[4]), "base": int(m[5]), "layer": int(m[6]), "tone_pro": int(m[7])})
    return out

def main(logdir):
    acc = {k: [] for k in ("sf", "lines", "wh", "names", "panel")}
    for p in sorted(Path(logdir).glob("*.log")):
        for k, v in parse(p).items(): acc[k] += v
    names = {"sf": "recovered_storefinder_daily", "lines": "recovered_gw_paint_lines_daily",
             "wh": "recovered_gw_pro_warehouse_daily", "names": "recovered_gw_pro_oos_names",
             "panel": "recovered_panel_listed_daily"}
    OUT.mkdir(parents=True, exist_ok=True)
    for k, rows in acc.items():
        df = pd.DataFrame(rows)
        if df.empty: print(k, "nothing parsed"); continue
        last = df.groupby("date")["run"].max()                       # later run id = later run that day
        df = df[df["run"] == df["date"].map(last)].sort_values([c for c in df.columns if c != "run"][:2])
        df.to_csv(OUT / f"{names[k]}.csv", index=False)
        print(f"{names[k]:36} {len(df):5} rows  {df['date'].min()} → {df['date'].max()}  ({df['date'].nunique()} days)")

if __name__ == "__main__":
    main(sys.argv[1])
