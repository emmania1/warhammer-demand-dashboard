"""selldown_two_views.py — Task 14: Tone Pro vs Citadel Base/Layer sell-down, shown two ways (same method as
build_jan12_outputs.py → b_selldown_rates.csv: units gone between restocks ÷ average stock, per paint per week; uniform
drops, glitches and the 12 Nov–7 Dec gap left out; steps ≤8 days apart only).

  View 1 — the original 5 stores (draco_gaming, firestorm_games, loaded_dice, the_outpost, travelling_man_uk), 24 Oct on.
  View 2 — every store whose counts move (in both lines, ≥5 paints read), each from its own start date.

Outputs (data/jan12/):
  selldown_two_views.csv       view, line, stores, units_gone, paint_days, avg_stock_per_paint, pct_of_stock_per_week
  moving_count_stores.csv      store, country, source, start date (first count read), reads, paints, included / reason
  python scripts/selldown_two_views.py
"""
import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import build_jan12_outputs as B

ORIGINAL5 = ["draco_gaming", "firestorm_games", "loaded_dice", "the_outpost", "travelling_man_uk"]


def main():
    o_all, _ = B.drop_glitches(B.load_obs())
    inc = B.inclusion(o_all)
    start = o_all.groupby("store_id")["date"].min()
    country = o_all.groupby("store_id")["country"].first()
    paints = o_all.groupby(["store_id", "grp"])["paint"].nunique().unstack()
    keep = set(map(tuple, inc.loc[inc["included"], ["store_id", "grp"]].values))
    o = o_all[[(a, b) in keep for a, b in zip(o_all["store_id"], o_all["grp"])]]

    s = B.steps(o)
    uni = B.uniform_drops(s)
    uk = set(zip(uni["store_id"], uni["date"], uni["line"]))
    s["uniform"] = [(a, b, c) in uk for a, b, c in zip(s["store_id"], s["date"], s["grp"])]
    fall = s[s["days"].between(1, B.MAX_STEP_DAYS) & ~s["uniform"]]

    per = fall.groupby(["store_id", "grp"])["paint"].nunique().unstack().fillna(0)
    both = sorted(per[(per.get("Tone Pro", 0) >= 5) & (per.get("Citadel Base/Layer", 0) >= 5)].index)

    def pooled(f, view, stores):
        f = f[f["store_id"].isin(stores)]
        r = f.groupby("grp").agg(stores=("store_id", "nunique"), units_gone=("d", lambda x: int(-x[x < 0].sum())),
                                 paint_days=("days", "sum"), avg_stock_per_paint=("prev_pos", "mean"),
                                 first=("prev_date", "min"), last=("date", "max")).reset_index()
        r["units_gone_per_paint_per_week"] = (r["units_gone"] / r["paint_days"] * 7).round(3)
        r["pct_of_stock_per_week"] = (r["units_gone_per_paint_per_week"] / r["avg_stock_per_paint"] * 100).round(1)
        r["avg_stock_per_paint"] = r["avg_stock_per_paint"].round(2)
        r.insert(0, "view", view)
        r["store_list"] = ", ".join(sorted(f["store_id"].unique()))
        return r.rename(columns={"grp": "line"})

    v1 = pooled(fall[fall["prev_date"] >= B.START], "1: original 5 stores, 24 Oct on", ORIGINAL5)
    v2 = pooled(fall, "2: all moving-count stores (both lines, ≥5 paints), from each store's start", both)
    out = pd.concat([v1, v2], ignore_index=True)
    out.to_csv(B.OUT / "selldown_two_views.csv", index=False)

    m = inc.pivot_table(index="store_id", columns="grp", values="included", aggfunc="first")
    lst = pd.DataFrame({"country": country, "start": start, "source": o_all.groupby("store_id")["source"].first(),
                        "tone_pro_paints": paints.get("Tone Pro"), "base_layer_paints": paints.get("Citadel Base/Layer"),
                        "moving_tone_pro": m.get("Tone Pro"), "moving_base_layer": m.get("Citadel Base/Layer")})
    lst["in_view_2"] = lst.index.isin(both)
    reason = inc.groupby("store_id")["reason"].agg(lambda x: "; ".join(sorted(set(x))))
    lst["reason"] = reason
    lst.index.name = "store_id"
    lst.sort_values(["country", "start"]).to_csv(B.OUT / "moving_count_stores.csv")
    print(out[["view", "line", "stores", "first", "last", "units_gone", "paint_days", "pct_of_stock_per_week"]].to_string(index=False))
    print("\nview-2 stores by country:", lst[lst["in_view_2"]]["country"].value_counts().to_dict())


if __name__ == "__main__":
    main()
