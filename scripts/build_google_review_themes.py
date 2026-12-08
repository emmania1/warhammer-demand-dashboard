"""
build_google_review_themes.py — themes in Google review text for GW-owned stores (Task 7 add-on, no new scraping).

Input:  data/private/google_reviews_text_raw.csv.gz  (review text re-read 8 Dec from the 4 baseline Apify datasets;
        git-ignored because the repo is public — only counts and a few short quotes are committed)
        data/jan12/google_reviews_raw.csv.gz          (store match: review_id → store_uid, GW place flag)
        data/jan12/google_reviews_store_flags.csv     (the 508 same-store stores)
Outputs (committed):
        data/jan12/google_reviews_themes_monthly.csv   month × country: reviews, avg stars, reviews mentioning each theme
        data/jan12/google_reviews_themes_yoy.csv       Jun-Nov 2026 vs Jun-Nov 2025, same 508 stores, per theme
        data/jan12/google_reviews_theme_examples.csv   up to 8 short quotes per theme (2026, no names)
        data/private/google_reviews_text.csv.gz        place_id, store, country, date, stars, text (local only)
Matching: English patterns on the English text (original, or Google's translation); native-language patterns on the
original text. Case-insensitive, whole words. A review can match several themes. Counts are facts, not sentiment.
"""
import re
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).parent.parent
J, P = ROOT / "data" / "jan12", ROOT / "data" / "private"
THEMES = {
    "tone_pro": (r"tone ?pro", r"tone ?pro|トーンプロ"),
    "tone_pro_paint": (r"tone ?pro|paints?|painting supplies|contrast paint",
                       r"tone ?pro|farben?|peintures?|pinturas?|vernici|verf|塗料|ペイント|絵の具"),
    "kill_team_armageddon": (r"kill ?team|armageddon", r"kill ?team|armageddon|キルチーム"),
    "out_of_stock": (r"out of stock|sold out|no stock|not in stock|none left|restock(ed|ing)?|didn'?t have (it|them)",
                     r"nicht (auf lager|vorrätig)|ausverkauft|rupture|épuisé|agotad[oa]|sin stock|esaurit[oa]|uitverkocht|在庫(切れ|なし)|品切れ|売り切れ"),
    "price_expensive": (r"prices?|expensive|pricey|overpriced|costly|cheap(er)?|value for money",
                        r"teuer|preise?|trop cher|très cher|coûteu[xs]e?|prix|precios?|prezz[oi]|costos[oa]|duur|高い|値段|価格"),
    "staff_helpful": (r"staff|helpful|friendly|employees?|manager|knowledgeable|welcoming|rude",
                      r"personal|mitarbeiter|freundlich|hilfsbereit|personnel|vendeur|accueil|amables?|atent[oa]|gentil[ei]?|personale|cordial[ei]|vriendelijk|店員|スタッフ|親切"),
    "event_painting_tournament": (r"events?|painting night|paint night|hobby night|tournaments?|leagues?|game night|campaign day",
                                  r"veranstaltung|turnier|tournoi|soirée|torneos?|tornei|toernooi|イベント|大会"),
    "new_player_beginner_kid": (r"new players?|beginners?|first time|newcomers?|new to (the hobby|warhammer)|kids?|child(ren)?|my son|my daughter|grandson",
                                r"anfänger|einsteiger|kinder?|sohn|tochter|débutants?|enfants?|fils|fille|principiantes?|niñ[oa]s?|hij[oa]s?|bambin[oi]|figli[oa]?|初心者|子供|子ども|息子|娘"),
}
EN = {k: re.compile(rf"(?i)\b(?:{v[0]})\b") for k, v in THEMES.items()}
CJKRE = re.compile("[\u3040-\u9fff]")


def native(alts):   # whole-word match for Latin-script terms; CJK terms have no word boundaries
    parts = alts.split("|")
    lat, cjk = [a for a in parts if not CJKRE.search(a)], [a for a in parts if CJKRE.search(a)]
    pat = r"\b(?:" + "|".join(lat) + r")\b"
    if cjk:
        pat += "|(?:" + "|".join(cjk) + ")"
    return re.compile("(?i)" + pat)


NATIVE = {k: native(v[1]) for k, v in THEMES.items()}
OK_CAPS = set("""I I'm I've I'd Warhammer Games Workshop GW Kill Team Armageddon Ork Orks Space Marine Marines Citadel
Bloodbowl Blood Bowl Facebook Age Sigmar Tone Pro Contrast Black Library Christmas Saturday Sunday Monday Friday
Thursday Tuesday Wednesday Highly Great Amazing Best Very Always Lovely Friendly Nice Really Good Thanks Thank The A An
It It's This They We Our My He She You Store Shop Staff Love Awesome Fantastic Excellent Super Brilliant Definitely
Would Will Can Came Went Got Been Had Has Have Not Only Even Just So And But If When What Top Cool Recommended
Warhammer40k Warhammer+ Old World Horus Heresy Necromunda Middle Earth English Japanese German French""".split())


_DICT = Path("/usr/share/dict/words")
_W = [w.strip() for w in open(_DICT)] if _DICT.exists() else []
COMMON = {w for w in _W if w.islower()}                 # ordinary words
PROPER = {w for w in _W if w[:1].isupper()} - OK_CAPS     # names and places in the system word list


_PN = Path("/usr/share/dict/propernames")
FIRST_NAMES = ({w.strip() for w in open(_PN)} if _PN.exists() else set()) - OK_CAPS


def has_name(s):
    for m in re.finditer(r"\b(?:from|to|with|by|ask for|asked for|thanks to)\s+([A-Z][a-z]+)\b", s):
        if m.group(1) not in OK_CAPS:
            return True
    if any(w in FIRST_NAMES for w in re.findall(r"\b[A-Z][a-z]+\b", s)) or re.search(r"\b[A-Z][a-z]*[À-ÿ]", s):
        return True     # any capitalised word that is a known name, or not an ordinary word → likely a person or place
    for m in re.finditer(r"\b([A-Z][a-z]+)\b", s):
        w = m.group(1)
        if w in OK_CAPS:
            continue
        if w in PROPER or w.lower() not in COMMON:
            return True
    for m in re.finditer(r"\b([A-Za-z][a-z]+) (?:is|was|has|helped|knows|knew|showed|taught|gave|made|explained)\b", s):
        if m.group(1).capitalize() not in OK_CAPS | {"Everyone", "Everybody", "Service", "Owner", "Guy", "Manager", "Team",
                                                     "Lad", "Seller", "Salesperson", "Shopkeeper", "Employee", "Store", "Place"}:
            return True                               # "<Name> was great" / "<name> helped me"
    for m in re.finditer(r"\b([a-z]{3,})\b", s):   # names typed in lower case ("adam knows his stuff")
        w = m.group(1)
        if w not in COMMON and w.capitalize() in PROPER:
            return True
    return False


def main():
    t = pd.read_csv(P / "google_reviews_text_raw.csv.gz", dtype=str, keep_default_na=False)
    m = pd.read_csv(J / "google_reviews_raw.csv.gz", dtype=str, keep_default_na=False)[["review_id", "store_uid", "is_gw_place"]]
    st = pd.read_csv(J / "google_reviews_store_flags.csv", dtype=str, keep_default_na=False)
    d = t.merge(m, on="review_id").merge(st[["store_uid", "name", "country", "same_store"]], on="store_uid")
    d = d[(d["is_gw_place"] == "True") & (d["published"] >= "2025-01-01")].copy()
    d["stars"] = pd.to_numeric(d["stars"], errors="coerce")
    d["month"] = d["published"].str[:7]
    d["english"] = d.apply(lambda r: r["text"] if r["language"] in ("en", "") else (r["text_translated"] or ""), axis=1)
    d["has_text"] = (d["text"].str.len() > 0)
    for k in THEMES:
        d[k] = d["english"].apply(lambda s: bool(EN[k].search(s))) | ((d["language"] != "en") & d["text"].apply(lambda s: bool(NATIVE[k].search(s))))
    d[["place_id", "name", "country", "published", "stars", "language", "text", "text_translated"]].rename(
        columns={"name": "store", "published": "date"}).to_csv(P / "google_reviews_text.csv.gz", index=False,
                                                               compression={"method": "gzip", "mtime": 0})
    agg = {"reviews": ("review_id", "size"), "reviews_with_text": ("has_text", "sum"), "avg_stars": ("stars", "mean"),
           **{k: (k, "sum") for k in THEMES}}
    mo = d.groupby(["month", "country"]).agg(**agg).reset_index()
    allc = d.groupby("month").agg(**agg).reset_index().assign(country="ALL")
    mo = pd.concat([allc, mo], ignore_index=True)
    mo["avg_stars"] = mo["avg_stars"].round(2)
    mo.to_csv(J / "google_reviews_themes_monthly.csv", index=False)
    s = d[d["same_store"] == "True"]
    rows = []
    for y in (2025, 2026):
        w = s[s["month"].between(f"{y}-06", f"{y}-11")]
        rows.append({"period": f"Jun-Nov {y}", "stores": s["store_uid"].nunique(), "reviews": len(w),
                     "reviews_with_text": int(w["has_text"].sum()), "avg_stars": round(w["stars"].mean(), 2),
                     **{k: int(w[k].sum()) for k in THEMES},
                     **{f"{k}_share_of_text_reviews_pct": round(100 * w[k].sum() / max(1, w["has_text"].sum()), 1) for k in THEMES}})
    y = pd.DataFrame(rows)
    y.to_csv(J / "google_reviews_themes_yoy.csv", index=False)
    ex = []
    for k in THEMES:
        c = d[d[k] & (d["published"] >= "2026-01-01") & d["english"].str.len().between(25, 220)]
        c = c[~c["english"].apply(has_name)]   # skip quotes that may name staff, customers or places
        for _, r in c.sample(min(8, len(c)), random_state=1).iterrows():
            ex.append({"theme": k, "date": r["published"], "country": r["country"], "stars": r["stars"],
                       "quote": " ".join(r["english"].split()), "translated": r["language"] != "en"})
    pd.DataFrame(ex).to_csv(J / "google_reviews_theme_examples.csv", index=False)
    pd.set_option("display.width", 200)
    print(f"{len(d)} GW-store reviews since Jan 2025 ({int(d['has_text'].sum())} with text); same-store {s['store_uid'].nunique()} stores")
    print(y.drop(columns=[c for c in y.columns if c.endswith("_pct")]).T.to_string())
    print(y[[c for c in y.columns if c.endswith("_pct")]].T.to_string())


if __name__ == "__main__":
    main()
