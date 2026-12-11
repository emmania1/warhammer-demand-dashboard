"""launch_sentiment_outcomes.py — core revenue growth for the GW reporting half containing each launch's pre-order date.

Source: ~/Downloads/Games Workshop Group PLC GAW LN.xlsx, 'Summary Page' (rows: Trade / Retail / Online / Licensing revenue, mm).
Core revenue = Trade + Retail + Online (licensing excluded, as GW reports it). Growth = vs the same half a year earlier.
Halves: H1 = early Jun – late Nov, H2 = early Dec – late May (period end dates from the sheet's header row).
Periods after the latest reported half (H1 FY27 onwards) are the workbook's MODEL ESTIMATES, flagged basis=estimate.
Before FY2021 the sheet has full years only, so Contrast (Jun 2019) gets FY2020 full-year growth, flagged.
Writes data/launch_sentiment/outcomes_core_growth.csv
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).parent.parent
XLSX = Path.home() / "Downloads" / "Games Workshop Group PLC GAW LN.xlsx"
LAST_REPORTED = "H2-2026"        # FY26 results (to 31 May 2026) are the latest actuals in the workbook

d = pd.read_excel(XLSX, "Summary Page", header=None)
lab = d.iloc[:, 0].astype(str).str.strip()
row = lambda name: d.iloc[lab[lab == name].index[0]]
p = pd.DataFrame({"end": pd.to_datetime(d.iloc[0, 2:], errors="coerce"), "period": d.iloc[1, 2:].astype(str)})
p["core"] = sum(pd.to_numeric(row(n).iloc[2:], errors="coerce") for n in ("Trade revenue, mm", "Retail revenue, mm", "Online revenue, mm")).values
p["licensing"] = pd.to_numeric(row("Licensing Revenue, mm").iloc[2:], errors="coerce").values
p = p.dropna(subset=["end"]).reset_index(drop=True)
order = list(p["period"])
p["basis"] = ["reported" if order.index(x) <= order.index(LAST_REPORTED) else "estimate (workbook model)" for x in p["period"]]

L = pd.read_csv(ROOT / "config" / "launch_sentiment_launches.csv", dtype=str)
out = []
for _, l in L.iterrows():
    pre = pd.Timestamp(l["preorder_date"])
    halves = p[p["period"].str.startswith("H")]
    h = halves[halves["end"] >= pre].head(1)
    if len(h) and (h["end"].iloc[0] - pre).days <= 190:
        cur = h.iloc[0]
        prev = halves[halves["period"] == cur["period"][:3] + str(int(cur["period"][3:]) - 1)]
        note = ""
    else:                                   # full-year fallback (pre-FY2021)
        fy = p[p["period"].str.startswith("FY") & (p["end"] >= pre)].head(1)
        cur = fy.iloc[0]
        prev = p[p["period"] == "FY" + str(int(cur["period"][2:]) - 1)]
        note = "no half-year split in workbook before FY2021; full-year growth used"
    g = cur["core"] / prev["core"].iloc[0] - 1 if len(prev) and prev["core"].iloc[0] else None
    out.append({"launch_id": l["launch_id"], "preorder_date": l["preorder_date"], "period": cur["period"],
                "period_end": cur["end"].date(), "core_revenue_mm": round(cur["core"], 1),
                "core_revenue_prior_mm": round(prev["core"].iloc[0], 1) if len(prev) else None,
                "core_growth_pct": round(100 * g, 1) if g is not None else None,
                "licensing_mm": cur["licensing"], "basis": cur["basis"], "note": note,
                "source": f"{XLSX.name}, Summary Page, Trade+Retail+Online revenue"})
o = pd.DataFrame(out)
o.to_csv(ROOT / "data" / "launch_sentiment" / "outcomes_core_growth.csv", index=False)
print(o[["launch_id", "period", "core_revenue_mm", "core_growth_pct", "basis", "note"]].to_string(index=False))
