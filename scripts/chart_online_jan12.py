"""chart_online_jan12.py — Task 5b chart: Google Trends + Amazon basket rank index (Keepa).
Visits YoY by country from data/jan12/online_visits_yoy.csv (Semrush estimates, Emma's export).
  venv/bin/python scripts/chart_online_jan12.py  ->  data/jan12/online_trends_basket.png"""
from pathlib import Path
import pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

D = Path(__file__).parent.parent / "data" / "jan12"
t = pd.read_csv(D / "online_trends.csv", parse_dates=["week_start"])
t = t[(t["scale"].str.startswith("own")) & (t["week_start"] >= "2025-06-01")]
b = pd.read_csv(D / "online_amazon_basket_weekly_index.csv", parse_dates=["week_start"])

v = pd.read_csv(D / "online_visits_yoy.csv")
fig, ax = plt.subplots(1, 3, figsize=(17, 4.4), gridspec_kw={"width_ratios": [1, 1.2, 1.2]})
lab = {"Worldwide: warhammer.com + warhammer-community.com": "warhammer.com +\ncommunity site (WW)",
       "Worldwide: warhammer-community.com": "warhammer-community.com (WW)", "Worldwide: games-workshop.com": "games-workshop.com (WW)",
       "Worldwide": "warhammer.com, worldwide"}
v = v.iloc[::-1]
ax[2].barh([lab.get(c, c) for c in v["country"]], v["yoy_pct"], color=["#2a6fdb" if x >= 0 else "#d9480f" for x in v["yoy_pct"]])
for i, x in enumerate(v["yoy_pct"]):
    ax[2].text(x + (1 if x >= 0 else -1), i, f"{x:+.0f}%", va="center", ha="left" if x >= 0 else "right", fontsize=7)
ax[2].axvline(0, color="#888", lw=.8); ax[2].set_xlim(-50, 40)
ax[2].set(title="Site visits, Jun–Nov 2026 vs 2025 (Semrush est.)")
ax[2].tick_params(axis="y", labelsize=7)
for (geo, term), c, ls in ((("worldwide", "Warhammer"), "#2a6fdb", "-"), (("US", "Warhammer"), "#2a6fdb", "--"),
                          (("worldwide", "Dawn of War"), "#d9480f", "-"), (("US", "Dawn of War"), "#d9480f", "--")):
    x = t[(t["geo"] == geo) & (t["term"] == term)]
    ax[0].plot(x["week_start"], x["value"], ls, color=c, lw=1.6, label=f"{term} — {geo}")
ax[0].set(title="Google Trends, weekly (each term: own peak = 100)", ylim=(0, 105))
for mkt, c in (("amazon.com", "#2a6fdb"), ("amazon.co.uk", "#d9480f")):
    x = b[b["marketplace"] == mkt]
    n = int(x["products_in_index"].max())
    ax[1].plot(x["week_start"], x["median_rank_vs_june"], "-", color=c, lw=1.8, label=f"{mkt} ({n} products)")
ax[1].axhline(1, color="#888", lw=.8)
ax[1].set(title="Amazon GW basket: Best Seller Rank vs June (median)", ylabel="rank ÷ June rank  (above 1 = selling less)")
ax[1].invert_yaxis()
for a in ax[:2]:
    a.legend(frameon=False, fontsize=8); a.grid(alpha=.3)
    a.xaxis.set_major_locator(matplotlib.dates.MonthLocator(bymonth=[1, 4, 7, 10])); a.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b %y"))
fig.text(0.01, 0.01, "Sources: Semrush Traffic Analytics estimates (warhammer.com by country; no Japan in export); Google Trends; Keepa (starters, Combat Patrols, Citadel paints, SM + Ork codexes). "
         "Amazon is a small share of GW sales: direction only, not sales. Rank is relative to all items in the category.",
         fontsize=7, color="#555")
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig(D / "online_trends_basket.png", dpi=150)
print("✓ data/jan12/online_trends_basket.png")
