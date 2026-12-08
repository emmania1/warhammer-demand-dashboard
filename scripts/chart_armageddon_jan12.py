"""chart_armageddon_jan12.py — Armageddon launch box on Amazon, 20 Jun → today: price vs list and Best Seller Rank.
Reads data/jan12/armageddon_amazon_daily.csv (keepa_jan12.py armageddon). eBay sold median to be added from a
Terapeak export (eBay robots.txt disallows automated search). Output: data/jan12/armageddon_amazon.png"""
from pathlib import Path
import pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).parent.parent / "data" / "jan12"
d = pd.read_csv(OUT / "armageddon_amazon_daily.csv", parse_dates=["date"])
d = d[d["asin"] == "B0H3HSYVBD"]                     # Games Workshop's own listing, both marketplaces
fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
for (mkt, c) in (("amazon.com", "#2a6fdb"), ("amazon.co.uk", "#d9480f")):
    x = d[d["marketplace"] == mkt].set_index("date")
    price = x["buy_box_price"].fillna(x["lowest_3p_new_price"])
    ax[0].plot(price.index, (price / x["list_price"] - 1) * 100, color=c, label=f"{mkt} (list {x['list_price'].iloc[0]:.0f})")
    ax[1].plot(x.index, x["best_seller_rank"], color=c, label=f"{mkt} — {x['bsr_category'].iloc[0]}")
ax[0].axhline(0, color="#888", lw=1)
ax[0].set(title="Armageddon launch box: Amazon price vs list (%)", ylabel="Buy Box (else lowest new offer) vs list")
ax[1].set(title="Best Seller Rank (lower = selling more)")
ax[1].invert_yaxis()
for a in ax:
    a.legend(frameon=False, fontsize=8); a.grid(alpha=.3)
    a.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%d %b"))
fig.text(0.01, 0.01, "Source: Keepa (ASIN B0H3HSYVBD). Amazon itself never sold it: all offers are third-party. "
         "Keepa recorded no rank 12 Jun–18 Nov (gap). Amazon is a small share of GW sales: direction only.",
         fontsize=7, color="#555")
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig(OUT / "armageddon_amazon.png", dpi=150)
print("✓ data/jan12/armageddon_amazon.png")
