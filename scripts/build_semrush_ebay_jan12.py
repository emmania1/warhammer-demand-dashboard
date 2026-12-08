"""build_semrush_ebay_jan12.py — turn Emma's manual exports into Jan 12 tables.
Inputs (manual exports, kept local, not committed):
  'GAW Semrush data/'  Semrush Traffic Analytics, warhammer.com, monthly visits by country (ESTIMATES)
  'GAW eBay data/'     eBay sold listings, condition New, Armageddon main box + Kill Team: Armageddon
Outputs:
  data/jan12/online_visits_by_country.csv     monthly visits per country + same month last year
  data/jan12/online_visits_yoy.csv            Jun-Nov 2026 vs Jun-Nov 2025 per country
  data/jan12/armageddon_ebay_weekly.csv       weekly sold count + median sold price vs list, per market and box
eBay rules: kind main_box / kill_team only (drops promos, halves, lots); US file drops listings located in the UK
(they also appear in the UK file); drops prices above 2x list (bundles). Sold price excludes delivery."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).parent.parent
OUT = ROOT / "data" / "jan12"
SEM, EBAY = ROOT / "GAW Semrush data", ROOT / "GAW eBay data"
LIST = {("UK", "main_box"): 185, ("UK", "kill_team"): 150, ("US", "main_box"): 295, ("US", "kill_team"): 240}


def visits():
    num = lambda s: pd.to_numeric(s.astype(str).str.replace(",", ""), errors="coerce")
    a = pd.read_csv(next(SEM.glob("Traffic Trend by Country*-2.csv")))           # US UK DE AU
    b = pd.read_csv(next(f for f in SEM.glob("Traffic Trend by Country*.csv") if not f.stem.endswith("-2")))  # + FR CA
    t = pd.read_csv(next(SEM.glob("Traffic Trend_*.csv")))[["Date", "warhammer.com"]].rename(columns={"warhammer.com": "Worldwide"})
    m = a.merge(b, on=[c for c in a.columns if c in b.columns]).merge(t, on="Date")
    m = m.melt(id_vars="Date", var_name="country", value_name="visits")
    m["visits"] = num(m["visits"])
    m["month"] = pd.to_datetime(m["Date"], format="%b %Y").dt.strftime("%Y-%m")
    m["partial_month"] = m["month"] == "2026-12"      # export taken 8 Dec: Semrush's Dec figure is not a full month
    ly = m.assign(month=(pd.to_datetime(m["month"]) + pd.DateOffset(years=1)).dt.strftime("%Y-%m"))[["country", "month", "visits"]]
    m = m.merge(ly.rename(columns={"visits": "visits_same_month_last_year"}), on=["country", "month"], how="left")
    m["yoy_pct"] = (100 * (m["visits"] / m["visits_same_month_last_year"] - 1)).round(1)
    m["source"] = "Semrush Traffic Analytics estimate (manual export 8 Dec 2026)"
    m = m[["month", "country", "visits", "visits_same_month_last_year", "yoy_pct", "partial_month", "source"]]
    m.to_csv(OUT / "online_visits_by_country.csv", index=False)
    h = lambda y: m[m["month"].between(f"{y}-06", f"{y}-11")].groupby("country")["visits"].sum()
    y = pd.DataFrame({"visits_jun_nov_2025": h(2025), "visits_jun_nov_2026": h(2026)})
    y["yoy_pct"] = (100 * (y["visits_jun_nov_2026"] / y["visits_jun_nov_2025"] - 1)).round(1)
    y = y.sort_values("visits_jun_nov_2026", ascending=False).reset_index()
    # Other GW domains, worldwide: news and previews moved toward warhammer-community.com, so read them together
    o = pd.read_csv(next(SEM.glob("Traffic Trend_*.csv")))
    o["month"] = pd.to_datetime(o["Date"], format="%b %Y").dt.strftime("%Y-%m")
    for dom in ("warhammer-community.com", "games-workshop.com"):
        o[dom] = num(o[dom])
        a25, a26 = (o.loc[o["month"].between(f"{yr}-06", f"{yr}-11"), dom].sum() for yr in (2025, 2026))
        y.loc[len(y)] = [f"Worldwide: {dom}", a25, a26, round(100 * (a26 / a25 - 1), 1)]
    s25, s26 = (y.loc[y["country"].isin(["Worldwide", "Worldwide: warhammer-community.com"]), c].sum()
                for c in ("visits_jun_nov_2025", "visits_jun_nov_2026"))
    y.loc[len(y)] = ["Worldwide: warhammer.com + warhammer-community.com", s25, s26, round(100 * (s26 / s25 - 1), 1)]
    y.to_csv(OUT / "online_visits_yoy.csv", index=False)
    print(y.to_string(index=False))


def ebay():
    rows = []
    for mkt in ("UK", "US"):
        d = pd.read_csv(next(EBAY.glob(f"eBay_{mkt}_sold_new_*.csv")))
        d = d[d["kind"].isin(["main_box", "kill_team"])]
        if mkt == "US":
            d = d[~d["origin"].fillna("").str.contains("United Kingdom")]
        d = d[d.apply(lambda r: r["price"] <= 2 * LIST[(mkt, r["kind"])], axis=1)]
        rows.append(d)
    d = pd.concat(rows)
    d["week_start"] = pd.to_datetime(d["sold_date"]).dt.to_period("W-SUN").dt.start_time.dt.date.astype(str)
    w = d.groupby(["market", "kind", "week_start"]).agg(sold=("price", "size"), median_price=("price", "median")).reset_index()
    w["list_price"] = w.apply(lambda r: LIST[(r["market"], r["kind"])], axis=1)
    w["median_price"] = w["median_price"].round(2)
    w["median_vs_list_pct"] = (100 * (w["median_price"] / w["list_price"] - 1)).round(1)
    w["currency"] = w["market"].map({"UK": "GBP", "US": "USD"})
    w.rename(columns={"kind": "box"}).to_csv(OUT / "armageddon_ebay_weekly.csv", index=False)
    s = d.groupby(["market", "kind"]).agg(sold=("price", "size"), first=("sold_date", "min"), median=("price", "median"))
    print(s.to_string())


if __name__ == "__main__":
    visits(); ebay()
