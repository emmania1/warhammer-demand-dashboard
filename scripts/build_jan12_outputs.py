"""
build_jan12_outputs.py — Tone Pro vs regular Citadel (Base + Layer) read-outs for the Jan 12 set-up,
24 Oct 2026 → today. No network: reads the saved data plus what was recovered from the failed runs' logs
(scripts/recover_from_run_logs.py) and the weekly Wayback store-finder captures
(scripts/backfill_storefinder_weekly.py).

GAP: 12 Nov – 7 Dec 2026 unit counts were never saved (pushes rejected at GitHub's 100 MB file limit)
and are not recoverable. Across the gap only the net change 11 Nov → 8 Dec is known.

Every figure is units the store's system shows on hand (shelf + "on the way" at The Outpost).
Falls are "units gone" (sold, reserved, moved or written off) — not sales.

Outputs (data/jan12/):
  store_inclusion.csv              which count stores are used and why others are not
  a_units_on_hand_weekly.csv       weekly average units on hand per store, Tone Pro vs Citadel
  b_restock_events.csv             count went up: store, date, paints, units (+ net-across-gap rows)
  b_selldown_rates.csv             units gone between restocks: % of stock / week, pots per paint / week
  b_uniform_drops.csv              days where (nearly) every paint fell by the same amount — not normal selling
  b_glitches_removed.csv           one-off spikes dropped before any calculation
  c_pro_sold_out_by_store.csv      Tone Pro paints delisted or shown sold out, with date
  c_pro_sold_out_summary.csv       per store: paints listed at peak, sold out now, share
  d_gw_webstore_tone_pro_daily.csv GW webstore per region: Tone Pro in stock / temporarily out / sold out;
                                   Base/Layer out-of-stock % for comparison
  d_gw_region_first_sellout.csv    which region ran out first, paint-days out of stock
  e_stockists_weekly.csv           weekly store-finder counts 2026 vs same ISO week 2025
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).parent.parent
D, OUT = ROOT / "data", ROOT / "data" / "jan12"
START, GAP_LO, GAP_HI = "2026-10-24", "2026-11-11", "2026-12-08"   # last saved day before / first after the gap
GRP = {"Base": "Citadel Base/Layer", "Layer": "Citadel Base/Layer", "Tone Pro": "Tone Pro"}
MAX_STEP_DAYS = 8          # weekly product-page reads are 7 days apart; the 27-day gap is never one step

# Stores left out of the unit-count read-outs, with the reason (checked against the data 2026-12-08)
EXCLUDE = {
    "element_games":     "capped: shows 10 for anything at or above 10 ('10+')",
    "games_a_plunder":   "static: Tone Pro sits at 6 per paint; <1% of day-to-day reads change",
    "battle_city_games": "static: Base/Layer counts change on 0.1% of reads",
    "jeux_az_games":     "noise: counts of 1–3 flick up and down by 1 every day (as many rises as falls)",
}
MIN_MOVE_SHARE = 0.02      # any other store × line whose counts change on <2% of reads is treated as static


def iso_week(s):
    c = pd.to_datetime(s).dt.isocalendar()
    return c["year"].astype(str) + "-W" + c["week"].astype(int).map("{:02d}".format)


# ── Load count observations ──────────────────────────────────────────────────

def load_obs():
    p = pd.read_csv(D / "indie_paint_panel_daily.csv.gz", dtype=str, keep_default_na=False)
    p = p[(p["qty"] != "") & (p["qty_is_floor"] != "true") & p["line"].isin(GRP)]
    p = p.assign(source="daily listing",
                 pos=pd.to_numeric(p["qty"], errors="coerce") + pd.to_numeric(p["on_order"].replace("", "0"), errors="coerce").fillna(0))
    w = pd.read_csv(D / "page_qty_weekly.csv", dtype=str, keep_default_na=False)
    w = w[(w["qty"] != "") & w["line"].isin(GRP)]
    w = w.assign(source="product page", pos=pd.to_numeric(w["qty"], errors="coerce"))
    cols = ["date", "store_id", "country", "line", "paint", "pos", "source"]
    o = pd.concat([p[cols], w[cols]], ignore_index=True).dropna(subset=["pos"])
    o = o.drop_duplicates(["date", "store_id", "paint"], keep="first")      # daily listing wins
    o["grp"] = o["line"].map(GRP)
    return o.sort_values(["store_id", "paint", "date"]).reset_index(drop=True)


def steps(o):
    o = o.copy()
    g = o.groupby(["store_id", "paint"])
    o["prev_date"], o["prev_pos"] = g["date"].shift(), g["pos"].shift()
    o["next_pos"] = g["pos"].shift(-1)
    o["days"] = (pd.to_datetime(o["date"]) - pd.to_datetime(o["prev_date"])).dt.days
    o["d"] = o["pos"] - o["prev_pos"]
    return o


def drop_glitches(o):
    """Readings far above the paint's own normal level (Firestorm Blue Gorkshroom 2: 12 → 710 on 2–4 Nov → 10)."""
    s = steps(o)
    med = s.groupby(["store_id", "paint"])["pos"].transform("median")
    bad = s[(s["pos"] >= 50) & (s["pos"] >= 5 * med.clip(lower=1))].assign(paint_median=med)
    return o.drop(index=bad.index), bad[["date", "store_id", "paint", "prev_pos", "pos", "paint_median", "source"]]


# ── Store inclusion ──────────────────────────────────────────────────────────

def inclusion(o):
    s = steps(o[o["date"] >= START])
    s = s[s["days"].between(1, MAX_STEP_DAYS)]
    r = s.groupby(["store_id", "grp"]).agg(source=("source", "first"), reads=("d", "size"), paints=("paint", "nunique"),
                                          share_changed=("d", lambda x: round((x != 0).mean(), 3)),
                                          rises=("d", lambda x: int((x > 0).sum())), falls=("d", lambda x: int((x < 0).sum()))).reset_index()
    def why(row):
        if row.store_id in EXCLUDE: return False, EXCLUDE[row.store_id]
        if row.share_changed < MIN_MOVE_SHARE: return False, f"static: counts change on {row.share_changed:.1%} of reads"
        return True, "counts move"
    r[["included", "reason"]] = r.apply(lambda x: pd.Series(why(x)), axis=1)
    return r


# ── Uniform drops (stock moved / full-set orders) ────────────────────────────

def uniform_drops(s):
    s = s[s["days"].between(1, MAX_STEP_DAYS)]
    rows = []
    for (st, dte, grp), g in s.groupby(["store_id", "date", "grp"]):
        if len(g) < 20: continue
        falls = g[g["d"] < 0]
        if len(falls) < 0.8 * len(g): continue
        mode = falls["d"].mode().iloc[0]
        same = (falls["d"] == mode).mean()
        if same >= 0.8:
            rows.append({"store_id": st, "date": dte, "line": grp, "paints_read": len(g), "paints_fell": len(falls),
                         "common_fall": int(mode), "share_same_fall": round(same, 3), "units": int(-falls["d"].sum()),
                         "read_as": "stock moved or full-set orders — not normal selling; left out of sell-down rates"})
    return pd.DataFrame(rows, columns=["store_id", "date", "line", "paints_read", "paints_fell", "common_fall",
                                       "share_same_fall", "units", "read_as"])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    o_all = load_obs()
    o_all, glitches = drop_glitches(o_all)
    glitches.to_csv(OUT / "b_glitches_removed.csv", index=False)

    inc = inclusion(o_all)
    inc.to_csv(OUT / "store_inclusion.csv", index=False)
    keep = set(map(tuple, inc.loc[inc["included"], ["store_id", "grp"]].values))
    o = o_all[[(a, b) in keep for a, b in zip(o_all["store_id"], o_all["grp"])]]
    o = o[o["date"] >= START]

    # a) weekly units on hand per store
    day = o.groupby(["store_id", "source", "grp", "date"]).agg(units=("pos", "sum"), paints=("paint", "nunique")).reset_index()
    day["iso_week"] = iso_week(day["date"])
    a = day.groupby(["iso_week", "store_id", "source", "grp"]).agg(
        week_start=("date", "min"), days_read=("date", "nunique"), paints=("paints", "median"),
        units_on_hand=("units", "mean")).reset_index()
    a["units_per_paint"] = (a["units_on_hand"] / a["paints"]).round(2)
    a["units_on_hand"] = a["units_on_hand"].round(1)
    a["note"] = np.where(a["iso_week"].between("2026-W47", "2026-W49"), "", "")
    a = a.sort_values(["grp", "store_id", "iso_week"])
    a.drop(columns="note").to_csv(OUT / "a_units_on_hand_weekly.csv", index=False)

    # steps within the saved periods (never across the gap)
    s = steps(o)
    uni = uniform_drops(s)
    uni.to_csv(OUT / "b_uniform_drops.csv", index=False)
    uni_keys = set(zip(uni["store_id"], uni["date"], uni["line"]))
    s["uniform"] = [(a_, b_, c_) in uni_keys for a_, b_, c_ in zip(s["store_id"], s["date"], s["grp"])]
    ok = s[s["days"].between(1, MAX_STEP_DAYS)]

    # b) restock events
    up = ok[ok["d"] > 0]
    ev = up.groupby(["store_id", "source", "grp", "date"]).agg(paints_restocked=("paint", "nunique"), units_added=("d", "sum"),
                                                                 paints=("paint", lambda x: "; ".join(sorted(x)[:12]) + (" …" if len(x) > 12 else ""))).reset_index()
    ev["units_added"] = ev["units_added"].astype(int)
    ev["when"] = "dated (previous read ≤8 days earlier)"
    same = up.groupby(["store_id", "grp", "date"])["d"].agg(lambda x: (x == x.mode().iloc[0]).mean() if len(x) >= 20 else 0)
    ev = ev.merge(same.rename("share_same_rise").reset_index(), on=["store_id", "grp", "date"], how="left")
    ev.loc[ev["share_same_rise"] >= 0.8, "when"] = "dated — same small rise on nearly every paint: likely a full-set order cancelled/returned, not a delivery"
    # net across the gap, 11 Nov → 8 Dec (dates of restocks inside it are unknown)
    g0 = o[o["date"] == GAP_LO].set_index(["store_id", "paint"])["pos"]
    g1 = o[o["date"] == GAP_HI].set_index(["store_id", "paint"])["pos"]
    both = pd.concat([g0.rename("before"), g1.rename("after")], axis=1, join="inner").reset_index()
    both = both.merge(o[["store_id", "paint", "grp", "source"]].drop_duplicates(["store_id", "paint"]), on=["store_id", "paint"])
    both["d"] = both["after"] - both["before"]
    gap_up = both[both["d"] > 0].groupby(["store_id", "source", "grp"]).agg(
        paints_restocked=("paint", "nunique"), units_added=("d", "sum"),
        paints=("paint", lambda x: "; ".join(sorted(x)[:12]) + (" …" if len(x) > 12 else ""))).reset_index()
    gap_up["date"], gap_up["when"] = f"{GAP_LO}→{GAP_HI}", "net rise across the 12 Nov–7 Dec gap: at least one restock, date unknown"
    gap_up["units_added"] = gap_up["units_added"].astype(int)
    pd.concat([ev, gap_up], ignore_index=True)[["store_id", "source", "grp", "date", "when", "paints_restocked", "units_added", "paints"]] \
        .rename(columns={"grp": "line"}).sort_values(["line", "store_id", "date"]).to_csv(OUT / "b_restock_events.csv", index=False)

    # b) sell-down between restocks: falls only, uniform-drop days and restock steps excluded
    fall = ok[~ok["uniform"]]
    rate = fall.groupby(["store_id", "source", "grp"]).agg(
        paints=("paint", "nunique"), first=("prev_date", "min"), last=("date", "max"),
        units_gone=("d", lambda x: int(-x[x < 0].sum())), paint_days=("days", "sum"),
        avg_stock_per_paint=("prev_pos", "mean")).reset_index()
    rate["units_gone_per_paint_per_week"] = (rate["units_gone"] / rate["paint_days"] * 7).round(3)
    rate["pct_of_stock_per_week"] = (rate["units_gone_per_paint_per_week"] / rate["avg_stock_per_paint"].replace(0, np.nan) * 100).round(1)
    rate["avg_stock_per_paint"] = rate["avg_stock_per_paint"].round(2)
    gap_fall = both.groupby(["store_id", "grp"]).agg(net_change_11nov_8dec=("d", "sum"), paints_both_days=("paint", "nunique")).reset_index()
    rate = rate.merge(gap_fall, on=["store_id", "grp"], how="left")
    # Totals use stores with ≥5 paints read (product-page stores read only 2 Base/Layer paints in the launch window)
    rate["small_sample"] = rate["paints"] < 5
    big = rate.loc[~rate["small_sample"], ["store_id", "grp"]]
    both_lines = set(big.groupby("store_id")["grp"].nunique().loc[lambda x: x == 2].index)
    def pooled(f, label):
        pl = f.groupby("grp").agg(stores=("store_id", "nunique"), units_gone=("d", lambda x: int(-x[x < 0].sum())),
                                  paint_days=("days", "sum"), avg_stock_per_paint=("prev_pos", "mean")).reset_index()
        pl["store_id"], pl["source"] = label, "all"
        pl["units_gone_per_paint_per_week"] = (pl["units_gone"] / pl["paint_days"] * 7).round(3)
        pl["pct_of_stock_per_week"] = (pl["units_gone_per_paint_per_week"] / pl["avg_stock_per_paint"] * 100).round(1)
        pl["avg_stock_per_paint"] = pl["avg_stock_per_paint"].round(2)
        return pl
    keyset = set(map(tuple, big.values))
    fbig = fall[[(a_, b_) in keyset for a_, b_ in zip(fall["store_id"], fall["grp"])]]
    pool = pooled(fbig, "ALL (pooled, stores with ≥5 paints)")
    matched = pooled(fbig[fbig["store_id"].isin(both_lines)], "MATCHED (same stores, both lines: " + ", ".join(sorted(both_lines)) + ")")
    med = rate[~rate["small_sample"]].groupby("grp").agg(units_gone_per_paint_per_week=("units_gone_per_paint_per_week", "median"),
                                  pct_of_stock_per_week=("pct_of_stock_per_week", "median"), stores=("store_id", "nunique")).reset_index()
    med["store_id"], med["source"] = "ALL (median store, ≥5 paints)", "all"
    rate = pd.concat([rate, pool, matched, med], ignore_index=True).rename(columns={"grp": "line"})
    rate.sort_values(["line", "store_id"]).to_csv(OUT / "b_selldown_rates.csv", index=False)

    # c) sold-out Tone Pro paints (delisted, or shown at 0 / sold out), every panel store
    p = pd.read_csv(D / "indie_paint_panel_daily.csv.gz", dtype=str, keep_default_na=False,
                    usecols=["date", "store_id", "country", "line", "paint", "status", "qty"])
    tp = p[p["line"] == "Tone Pro"]
    ran = p.groupby(["store_id", "date"]).size()                       # store answered that day (any line)
    rows = []
    for st, g in tp.groupby("store_id"):
        dates = sorted(ran.loc[st].index)
        listed = {d_: set(x["paint"]) for d_, x in g.groupby("date")}
        sold = {d_: set(x.loc[(x["status"] == "oos") | (x["qty"] == "0"), "paint"]) for d_, x in g.groupby("date")}
        instock = {d_: set(x.loc[(x["status"] != "oos") & (x["qty"] != "0"), "paint"]) for d_, x in g.groupby("date")}
        ever_in = set()                     # a paint only "sells out" after the store has shown it in stock
        peak = max((len(v) for v in listed.values()), default=0)
        state, prev = {}, None
        for d_ in dates:
            cur = listed.get(d_, set())
            if prev is not None and len(cur) < 0.5 * len(listed.get(prev, set())):   # whole collection missing that day: skip
                continue
            gone = (listed.get(prev, set()) - cur) if prev else set()
            for pt in gone & ever_in:
                if pt not in state:
                    state[pt] = {"how": "delisted", "date": d_, "prev": prev}
            for pt in sold.get(d_, set()) & ever_in:
                if pt not in state:
                    state[pt] = {"how": "shown sold out / 0", "date": d_, "prev": prev}
            for pt in list(state):
                if pt in cur and pt not in sold.get(d_, set()):
                    rows.append({"store_id": st, "paint": pt, **{k: state[pt][k] for k in ("how",)},
                                 "sold_out_date": state[pt]["date"], "previous_read": state[pt]["prev"], "back_on": d_})
                    del state[pt]
            ever_in |= instock.get(d_, set())
            prev = d_
        for pt, v in state.items():
            rows.append({"store_id": st, "paint": pt, "how": v["how"], "sold_out_date": v["date"],
                         "previous_read": v["prev"], "back_on": ""})
    c = pd.DataFrame(rows, columns=["store_id", "paint", "how", "sold_out_date", "previous_read", "back_on"])
    c["dated_within"] = np.where(c["previous_read"] == GAP_LO, f"between {GAP_LO} and {GAP_HI} (gap)", "1 day")
    c = c.merge(tp[["store_id", "country"]].drop_duplicates(), on="store_id", how="left")
    c = c[c["sold_out_date"] >= "2026-10-24"].sort_values(["store_id", "sold_out_date", "paint"])
    c.to_csv(OUT / "c_pro_sold_out_by_store.csv", index=False)
    peaks = tp.groupby(["store_id", "date"])["paint"].nunique().groupby("store_id").max().rename("tone_pro_listed_peak")
    now = tp[tp["date"] == tp["date"].max()].groupby("store_id")["paint"].nunique().rename("listed_latest")
    cs = pd.concat([peaks, now], axis=1).fillna(0).astype(int)
    never = tp.groupby(["store_id", "paint"]).apply(lambda x: ((x["status"] == "oos") | (x["qty"] == "0")).all(), include_groups=False)
    cs["never_in_stock"] = never[never].groupby(level=0).size().reindex(cs.index).fillna(0).astype(int)
    cs["sold_out_now"] = c[c["back_on"] == ""].groupby("store_id").size().reindex(cs.index).fillna(0).astype(int)
    cs["sold_out_since_launch_incl_restocked"] = c.groupby("store_id").size().reindex(cs.index).fillna(0).astype(int)
    cs["share_sold_out_now"] = (cs["sold_out_now"] / cs["tone_pro_listed_peak"].replace(0, np.nan)).round(3)
    cs = cs[cs["tone_pro_listed_peak"] > 0].reset_index().rename(columns={"index": "store_id"})
    cs.sort_values("share_sold_out_now", ascending=False).to_csv(OUT / "c_pro_sold_out_summary.csv", index=False)

    # d) GW webstore by region
    r = pd.read_csv(D / "gw_paint_stock_regions_daily.csv", dtype=str, keep_default_na=False)
    r = r[r["date"] >= "2026-10-14"]
    def cat(x):
        if x["in_stock"] == "true": return "in_stock"
        if x["status_code"] == "O": return "sold_out"
        if x["status_code"] in ("A", "P"): return "temporarily_out"
        return "unavailable_no_status"
    r["cat"] = r.apply(cat, axis=1)
    t = r[r["line"] == "Tone Pro"].pivot_table(index=["date", "warehouse"], columns="cat", values="sku", aggfunc="count", fill_value=0)
    for col in ("in_stock", "temporarily_out", "sold_out", "unavailable_no_status"):
        if col not in t: t[col] = 0
    t = t[["in_stock", "temporarily_out", "sold_out", "unavailable_no_status"]]
    t["tone_pro_products"] = t.sum(axis=1)
    bl = r[r["line"].isin(["Base", "Layer"])].groupby(["date", "warehouse"]).agg(
        base_layer_products=("sku", "size"), base_layer_oos=("in_stock", lambda x: int((x != "true").sum())))
    t = t.join(bl).reset_index()
    t["tone_pro_out_pct"] = ((t["tone_pro_products"] - t["in_stock"]) / t["tone_pro_products"] * 100).round(1)
    t["base_layer_out_pct"] = (t["base_layer_oos"] / t["base_layer_products"] * 100).round(1)
    t["source"] = "saved daily snapshot"
    # recovered days (log totals): Pro line = Tone Pro + 2 Tech Pro; status split only for en-US
    wh = pd.read_csv(OUT / "recovered_gw_pro_warehouse_daily.csv")
    ln = pd.read_csv(OUT / "recovered_gw_paint_lines_daily.csv")
    us_tp = ln[ln["line"] == "Tone Pro"].set_index("date")
    us_bl = ln[ln["line"].isin(["Base", "Layer"])].groupby("date")[["products", "out_of_stock"]].sum()
    rec = []
    for _, x in wh[~wh["date"].isin(t["date"])].iterrows():
        row = {"date": x["date"], "warehouse": x["warehouse"], "pro_line_out_of_stock_incl_tech_pro": x["out_of_stock"],
               "source": "recovered from run log (totals only)"}
        if x["warehouse"] == "memphis" and x["date"] in us_tp.index:
            u = us_tp.loc[x["date"]]
            row.update({"tone_pro_products": u["products"], "in_stock": u["products"] - u["out_of_stock"],
                        "tone_pro_out_pct": round(u["out_of_stock"] / u["products"] * 100, 1),
                        "base_layer_products": us_bl.loc[x["date"], "products"], "base_layer_oos": us_bl.loc[x["date"], "out_of_stock"],
                        "base_layer_out_pct": round(us_bl.loc[x["date"], "out_of_stock"] / us_bl.loc[x["date"], "products"] * 100, 1)})
        rec.append(row)
    region = {"memphis": "en-US (Memphis)", "lenton": "en-GB (Lenton)", "ingleburn": "en-AU (Ingleburn)"}
    dd = pd.concat([t, pd.DataFrame(rec)], ignore_index=True)
    dd["region"] = dd["warehouse"].map(region)
    dd = dd.sort_values(["warehouse", "date"])
    dd.to_csv(OUT / "d_gw_webstore_tone_pro_daily.csv", index=False)

    tpn = r[(r["line"] == "Tone Pro") & (r["date"] >= START) & (r["in_stock"] != "true")]
    first = []
    for w_, g in dd[dd["date"] >= START].groupby("warehouse"):
        outs = g["tone_pro_products"].fillna(0) - g["in_stock"].fillna(0)
        outs = outs.where(g["source"] == "saved daily snapshot", g["pro_line_out_of_stock_incl_tech_pro"])
        hit = g[outs > 0]
        names = tpn[(tpn["warehouse"] == w_)]
        first.append({"region": region[w_], "first_date_any_tone_pro_out": hit["date"].min() if len(hit) else "",
                      "first_paints_out": "; ".join(sorted(names[names["date"] == names["date"].min()]["name"]))[:300] if len(names) else "",
                      "tone_pro_paint_days_out_24oct_to_now": int(outs.sum()),
                      "days_with_any_out": int((outs > 0).sum()), "days_observed": len(g),
                      "base_layer_out_pct_avg": round(g["base_layer_out_pct"].mean(), 1),
                      "note": "paint-days include the gap days, read from the run logs (Pro line incl. 2 Tech Pro)"})
    pd.DataFrame(first).sort_values("first_date_any_tone_pro_out").to_csv(OUT / "d_gw_region_first_sellout.csv", index=False)

    # e) weekly store-finder counts, 2026 vs same ISO week 2025
    sm = pd.read_csv(D / "gw_storefinder_summary.csv")
    live = sm[sm["source"] == "live"].rename(columns={"indie_listed": "indie_stockists", "indie_pro_range": "full_pro_range"})
    live = live[["date", "gw_stores", "gw_coming_soon", "indie_stockists", "full_pro_range"]].assign(source="live daily read")
    rs = pd.read_csv(OUT / "recovered_storefinder_daily.csv").drop(columns="run").assign(source="recovered from run log")
    l26 = pd.concat([live, rs[~rs["date"].isin(live["date"])]], ignore_index=True)
    l26["iso_week"] = iso_week(l26["date"])
    l26 = l26.sort_values("date").groupby("iso_week").tail(1)              # last read of each week
    wb = pd.read_csv(OUT / "storefinder_wayback_weekly.csv")
    wb["week_no"] = wb["iso_week"].str[-3:]
    weeks = pd.date_range("2026-06-01", pd.Timestamp(GAP_HI), freq="W-MON")
    rows = []
    for wk in weeks:
        y, w_, _ = wk.isocalendar(); key = f"{y}-W{w_:02d}"; prior = f"{y-1}-W{w_:02d}"
        cur = l26[l26["iso_week"] == key]
        old = wb[wb["iso_week"] == prior]
        row = {"iso_week": key, "week_start": wk.date().isoformat()}
        if len(cur):
            c_ = cur.iloc[0]
            row.update({"read_date_2026": c_["date"], "source_2026": c_["source"], "indie_stockists_2026": c_["indie_stockists"],
                        "gw_stores_2026": c_["gw_stores"], "full_pro_range_2026": c_["full_pro_range"]})
        else:
            row["source_2026"] = "no capture (Wayback has none after 2026-04-05; live reads began 2026-10-13)"
        if len(old):
            o_ = old.iloc[0]
            row.update({"read_date_2025": o_["date"], "indie_stockists_2025": o_["indie_stockists"], "gw_stores_2025": o_["gw_stores"],
                        "full_pro_range_2025": 0})
        else:
            row["read_date_2025"] = "no Wayback capture that week"
        rows.append(row)
    e = pd.DataFrame(rows)
    if "indie_stockists_2025" in e:
        e["indie_yoy_pct"] = ((e["indie_stockists_2026"] / e["indie_stockists_2025"] - 1) * 100).round(1)
        e["gw_yoy_pct"] = ((e["gw_stores_2026"] / e["gw_stores_2025"] - 1) * 100).round(1)
    e.to_csv(OUT / "e_stockists_weekly.csv", index=False)
    print("✓ data/jan12/ written")


if __name__ == "__main__":
    main()
