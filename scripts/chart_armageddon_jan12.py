"""chart_armageddon_jan12.py — Armageddon launch box on Amazon, 20 Jun → today: price vs list and Best Seller Rank.
Reads data/jan12/armageddon_amazon_daily.csv (keepa_jan12.py armageddon). eBay sold (New) weekly median and count
from data/jan12/armageddon_ebay_weekly.csv (Emma's eBay export via build_semrush_ebay_jan12.py). Output: data/jan12/armageddon_amazon.png"""
from pathlib import Path
import pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).parent.parent / "data" / "jan12"
d = pd.read_csv(OUT / "armageddon_amazon_daily.csv", parse_dates=["date"])
d = d[d["asin"] == "B0H3HSYVBD"]                     # Games Workshop's own listing, both marketplaces
e = pd.read_csv(OUT / "armageddon_ebay_weekly.csv", parse_dates=["week_start"])
fig, ax = plt.subplots(1, 3, figsize=(17, 4.4))
for (mkt, c) in (("amazon.com", "#2a6fdb"), ("amazon.co.uk", "#d9480f")):
    x = d[d["marketplace"] == mkt].set_index("date")
    price = x["buy_box_price"].fillna(x["lowest_3p_new_price"])
    ax[0].plot(price.index, (price / x["list_price"] - 1) * 100, color=c, label=f"{mkt} (list {x['list_price'].iloc[0]:.0f})")
    ax[1].plot(x.index, x["best_seller_rank"], color=c, label=f"{mkt} — {x['bsr_category'].iloc[0]}")
    ebm = "US" if mkt == "amazon.com" else "UK"
    for box, mk, ls in (("main_box", "o", "--"), ("kill_team", "s", ":")):
        y = e[(e["market"] == ebm) & (e["box"] == box)]
        lab = "launch box" if box == "main_box" else "Kill Team"
        ax[0].plot(y["week_start"] + pd.Timedelta(days=3), y["median_vs_list_pct"], ls, marker=mk, ms=3, color=c,
                   label=f"eBay {ebm} sold median, {lab}")
        ax[2].bar(y["week_start"] + pd.Timedelta(days=(0 if ebm == "UK" else 3) + (0 if box == "main_box" else 1.5)),
                  y["sold"], width=1.5, color=c, alpha=1 if box == "main_box" else .45, label=f"eBay {ebm}, {lab}")
ax[0].axhline(0, color="#888", lw=1)
ax[0].set(title="Price vs list (%): Amazon (lines) and eBay sold (dashed)", ylabel="% vs GW list price")
ax[2].set(title="eBay sold, New, per week (count of listings)")
ax[1].set(title="Best Seller Rank (lower = selling more)")
ax[1].invert_yaxis()
for a in ax:
    a.legend(frameon=False, fontsize=8); a.grid(alpha=.3)
    a.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%d %b"))
fig.text(0.01, 0.01, "Sources: Keepa (ASIN B0H3HSYVBD; Amazon itself never sold it, all offers third-party; no rank 12 Jun–18 Nov). "
         "eBay sold listings, New, Emma's export (history from mid-Aug only; US excludes UK-located listings; price excl. delivery). "
         "Resale and Amazon are small channels: direction only, not GW sales.",
         fontsize=7, color="#555")
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig(OUT / "armageddon_amazon.png", dpi=150)
print("✓ data/jan12/armageddon_amazon.png")
