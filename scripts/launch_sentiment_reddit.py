"""launch_sentiment_reddit.py — Reddit posts + comments about each GW launch, before / during / after (Arctic Shift only).

Windows (from config/launch_sentiment_launches.csv; capped at today):
  before  = 8 weeks before pre-order          during = pre-order → release + 14 days       after = release + 15 → + 84 days
Collection: one subreddit-WEEK at a time, EVERY post paged (100 per page, up to MAX_PAGES), kept if it matches the
launch's match_regex (Arctic Shift's text search found 2 of 190 Leviathan posts in a test, so it is not used). Comments:
every comment in the TOP_THREADS matched posts with most comments per launch x window (comments elsewhere are not covered). Exponential backoff on Arctic Shift's
"Timeout. Maybe slow down a bit" (5 s → 320 s); a week that still fails is logged and the run moves on. Every finished
week is recorded, so a re-run resumes where it stopped and retries only logged gaps (--retry-gaps).
Baseline: average weekly posts per subreddit over the 26 weeks before each 'before' window (all posts counted in 6
sample weeks; the aggregate endpoint returns false zeros) → volume index = launch posts ÷ average weekly subreddit posts.

Private (never committed): data/private/launch_sentiment/reddit_items.csv.gz (full text), reddit_done.csv (resume state)
Committed: data/launch_sentiment/reddit_baseline_weekly.csv, data/launch_sentiment/gaps.csv (source=reddit rows)
  python scripts/launch_sentiment_reddit.py [launch_id ...]      # collect (all launches if none given)
  python scripts/launch_sentiment_reddit.py --baseline            # subreddit weekly totals only
"""
import re, sys, time, datetime as dt
from pathlib import Path
import requests, pandas as pd

ROOT = Path(__file__).parent.parent
CFG = ROOT / "config" / "launch_sentiment_launches.csv"
PRIV = ROOT / "data" / "private" / "launch_sentiment"
OUT = ROOT / "data" / "launch_sentiment"
ITEMS, DONE = PRIV / "reddit_items.csv.gz", PRIV / "reddit_done.csv"
GAPS, BASE, WEEKLY = OUT / "gaps.csv", OUT / "reddit_baseline_weekly.csv", OUT / "reddit_sub_weekly.csv"
API = "https://arctic-shift.photon-reddit.com/api/"
H = {"User-Agent": "research-dashboard/1.0 (launch sentiment research; light use)"}
WAIT, MAX_PAGES, BASE_PAGES, COMMENT_PAGES, TOP_THREADS = 3.0, 80, 80, 10, 25
BACKOFF = (0, 5, 10, 20, 40, 80, 160, 320)
FIELDS = {"posts": "id,created_utc,score,num_comments,subreddit,title,selftext,author",
          "comments": "id,created_utc,score,subreddit,body,link_id,author"}
TODAY = dt.date.today()
_last = [0.0]


def call(path, params):
    """Returns (data, None) or (None, reason). Never works around a block: only waits, longer each time."""
    reason = ""
    for b in BACKOFF:
        time.sleep(max(0, WAIT - (time.time() - _last[0])) + b)
        _last[0] = time.time()
        try:
            r = requests.get(API + path, params=params, headers=H, timeout=180)
        except requests.RequestException as e:
            reason = f"network: {type(e).__name__}"; continue
        if r.status_code == 200:
            return (r.json().get("data") or []), None
        reason = f"HTTP {r.status_code}: {r.text[:80]}"
        if r.status_code not in (422, 429) and r.status_code < 500:
            return None, reason                      # a real refusal: don't retry
    return None, "throttled after backoff: " + reason


def windows(l):
    pre, rel = pd.Timestamp(l["preorder_date"]).date(), pd.Timestamp(l["release_date"]).date()
    w = {"before": (pre - dt.timedelta(days=56), pre), "during": (pre, rel + dt.timedelta(days=15)),
         "after": (rel + dt.timedelta(days=15), rel + dt.timedelta(days=85))}
    return {k: (a, min(b, TODAY)) for k, (a, b) in w.items() if a < TODAY}


def weeks(a, b):
    while a < b:
        yield a, min(a + dt.timedelta(days=7), b)
        a += dt.timedelta(days=7)


def load(p, **kw):
    return pd.read_csv(p, dtype=str, keep_default_na=False, **kw) if p.exists() else pd.DataFrame()


def log_gap(rows):
    if rows:
        g = pd.concat([load(GAPS), pd.DataFrame(rows)], ignore_index=True)
        g.drop_duplicates(["source", "launch_id", "detail", "start"], keep="last").to_csv(GAPS, index=False)


def page_posts(sub, a, b):
    """Every post in r/sub in [a, b) (Arctic Shift, no text query). Returns (posts, gap_reason or None)."""
    out, cur, end = [], int(pd.Timestamp(a, tz="UTC").timestamp()), int(pd.Timestamp(b, tz="UTC").timestamp())
    for _ in range(MAX_PAGES):
        data, err = call("posts/search", {"subreddit": sub, "after": cur, "before": end, "sort": "asc",
                                          "limit": 100, "fields": FIELDS["posts"]})
        if err:
            return out, err
        out += data
        if len(data) < 100:
            return out, None
        cur = int(data[-1]["created_utc"])
    return out, f"page cap ({MAX_PAGES * 100} posts) — week incomplete"


def thread_comments(link):
    out, cur = [], 0
    for _ in range(COMMENT_PAGES):
        data, err = call("comments/search", {"link_id": link, "after": cur, "sort": "asc", "limit": 100, "fields": FIELDS["comments"]})
        if err:
            return out, err
        out += data
        if len(data) < 100:
            return out, None
        cur = int(data[-1]["created_utc"])
    return out, f"page cap ({COMMENT_PAGES * 100} comments)"


def matcher(l, sub):
    rx = re.compile(l["match_regex"], re.I)
    if l["launch_id"].startswith("kt_") and sub.lower() != "killteam":    # 'armageddon' alone = the 40k edition outside r/killteam
        kt = re.compile(r"kill ?team|\bkt\b", re.I)
        return lambda t: bool(rx.search(t) and kt.search(t))
    return lambda t: bool(rx.search(t))


def save(rows):
    if rows:
        pd.DataFrame(rows).to_csv(ITEMS, mode="a", header=not ITEMS.exists(), index=False, compression="gzip")


def mark(key, status, n):
    pd.DataFrame([dict(zip(["launch_id", "sub", "kind", "week"], key), status=status, items=n)]).to_csv(
        DONE, mode="a", header=not DONE.exists(), index=False)


def which_window(l, ts):
    d = dt.datetime.fromtimestamp(ts, dt.timezone.utc).date()
    return next((w for w, (a, b) in windows(l).items() if a <= d < b), None)


def collect(launch_ids, retry_gaps=False):
    """Posts: every post in each subreddit for each calendar week (Mon-Mon) that any launch window touches, fetched once
    and kept for every launch whose window holds the post's date and whose regex matches (Arctic Shift's own text search
    missed ~99% of mentions in a test). Comments: all comments in the TOP_THREADS matched posts with the most comments per
    launch x window. Weekly subreddit post totals are saved as the volume denominator."""
    PRIV.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    L = load(CFG)
    if launch_ids:
        L = L[L["launch_id"].isin(launch_ids)]
    done = load(DONE)
    if retry_gaps and len(done):
        done = done[done["status"] == "ok"]
    seen = set(map(tuple, done[["launch_id", "sub", "kind", "week"]].values)) if len(done) else set()
    plan = {}                                           # (sub, monday) -> launches
    for _, l in L.iterrows():
        for wa, wb in windows(l).values():
            m = wa - dt.timedelta(days=wa.weekday())
            while m < wb:
                for sub in l["subreddits"].split("|"):
                    plan.setdefault((sub, m), []).append(l)
                m += dt.timedelta(days=7)
    print(f"{len(plan)} subreddit-weeks to read", flush=True)
    for (sub, m), ls in sorted(plan.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        key = ("*", sub, "posts", str(m))
        if key in seen:
            continue
        b = min(m + dt.timedelta(days=7), TODAY)
        posts, err = page_posts(sub, m, b)
        rows, per = [], {}
        for l in {x["launch_id"]: x for x in ls}.values():
            hit = matcher(l, sub)
            for x in posts:
                win = which_window(l, int(x["created_utc"]))
                t = ((x.get("title") or "") + "\n" + (x.get("selftext") or "")).replace("\r", " ")
                if win and hit(t):
                    per[l["launch_id"]] = per.get(l["launch_id"], 0) + 1
                    rows.append({"launch_id": l["launch_id"], "window": win, "kind": "post", "id": x["id"], "parent": "",
                                 "subreddit": sub, "created_utc": int(x["created_utc"]), "score": x.get("score") or 0,
                                 "num_comments": x.get("num_comments") or 0, "author": x.get("author", ""),
                                 "link": f"https://www.reddit.com/r/{sub}/comments/{x['id']}/", "text": t})
        save(rows)
        pd.DataFrame([{"subreddit": sub, "week": str(m), "days": (b - m).days, "total_posts": len(posts), "complete": not err,
                       "launch_posts": "|".join(f"{k}:{v}" for k, v in per.items())}]).to_csv(WEEKLY, mode="a", header=not WEEKLY.exists(), index=False)
        if err:
            log_gap([{"source": "reddit", "launch_id": "|".join(sorted({x["launch_id"] for x in ls})), "window": "", "detail": f"r/{sub} posts",
                      "start": str(m), "end": str(b), "reason": err, "items_got": len(posts), "logged": str(TODAY)}])
        mark(key, "ok" if not err else ("partial" if posts else "failed"), len(rows)); seen.add(key)
        print(f"  r/{sub:13} {m}  {len(posts):5} posts  {per} {'' if not err else err[:40]}", flush=True)
    # comments: the biggest launch threads per launch x window
    it = pd.read_csv(ITEMS, dtype=str, keep_default_na=False, usecols=["launch_id", "window", "kind", "id", "subreddit", "num_comments"]) if ITEMS.exists() else pd.DataFrame()
    for _, l in L.iterrows():
        for win in windows(l):
            if not len(it):
                break
            top = it[(it.launch_id == l["launch_id"]) & (it.window == win) & (it.kind == "post")].drop_duplicates("id")
            top = top.assign(n=pd.to_numeric(top.num_comments, errors="coerce").fillna(0)).nlargest(TOP_THREADS, "n")
            for _, t in top[top.n > 0].iterrows():
                key = (l["launch_id"], t.subreddit, "comments", t.id)
                if key in seen:
                    continue
                cs, err = thread_comments(t.id)
                save([{"launch_id": l["launch_id"], "window": win, "kind": "comment", "id": c["id"], "parent": t.id,
                       "subreddit": t.subreddit, "created_utc": int(c["created_utc"]), "score": c.get("score") or 0, "num_comments": "",
                       "author": c.get("author", ""), "link": f"https://www.reddit.com/r/{t.subreddit}/comments/{t.id}/_/{c['id']}/",
                       "text": (c.get("body") or "").replace("\r", " ")} for c in cs])
                if err:
                    log_gap([{"source": "reddit", "launch_id": l["launch_id"], "window": win, "detail": f"comments on {t.id}",
                              "start": "", "end": "", "reason": err, "items_got": len(cs), "logged": str(TODAY)}])
                mark(key, "ok" if not err else ("partial" if cs else "failed"), len(cs)); seen.add(key)
                print(f"  {l['launch_id']:20} {win:6} comments on {t.id}: {len(cs)} {'' if not err else err[:40]}", flush=True)


def count_week(sub, a, b):
    """Count every post in r/sub in [a, b) by paging (ids only). Returns (count, gap_reason or None)."""
    n, cur, end = 0, int(pd.Timestamp(a, tz="UTC").timestamp()), int(pd.Timestamp(b, tz="UTC").timestamp())
    for _ in range(BASE_PAGES):
        data, err = call("posts/search", {"subreddit": sub, "after": cur, "before": end, "sort": "asc",
                                          "limit": 100, "fields": "id,created_utc"})
        if err:
            return n, err
        n += len(data)
        if len(data) < 100:
            return n, None
        cur = int(data[-1]["created_utc"])
    return n, f"page cap ({BASE_PAGES * 100}) — count is a floor"


def baseline():
    """Average weekly POSTS per subreddit over the 26 weeks before each launch's 'before' window.
    Arctic Shift's aggregate endpoint returned 0 for weeks that plainly have posts (e.g. r/killteam Nov 2026), so it is
    not used. Instead every post is counted (ids only) in 6 sample weeks spread evenly over those 26 weeks."""
    OUT.mkdir(parents=True, exist_ok=True)
    have = load(BASE)
    keys = set(zip(have["subreddit"], have["launch_id"])) if len(have) else set()
    for _, l in load(CFG).iterrows():
        pre = pd.Timestamp(l["preorder_date"]).date()
        a0 = pre - dt.timedelta(days=56 + 182)
        for sub in l["subreddits"].split("|"):
            if (sub, l["launch_id"]) in keys:
                continue
            counts, gaps = [], []
            for k in range(0, 26, 5)[:6]:
                wa = a0 + dt.timedelta(weeks=k)
                n, err = count_week(sub, wa, wa + dt.timedelta(days=7))
                if err:
                    gaps.append({"source": "reddit baseline", "launch_id": l["launch_id"], "window": "baseline",
                                 "detail": f"r/{sub} posts", "start": str(wa), "end": str(wa + dt.timedelta(days=7)),
                                 "reason": err, "items_got": n, "logged": str(TODAY)})
                    if not n:
                        continue
                counts.append(n)
            log_gap(gaps)
            if not counts:
                continue
            row = {"launch_id": l["launch_id"], "subreddit": sub, "kind": "posts", "start": str(a0), "end": str(a0 + dt.timedelta(weeks=26)),
                   "sample_weeks": len(counts), "weekly_counts": "|".join(map(str, counts)),
                   "avg_weekly": round(sum(counts) / len(counts), 1), "partial_weeks": len(gaps)}
            pd.concat([load(BASE), pd.DataFrame([row]).astype(str)], ignore_index=True).to_csv(BASE, index=False)
            print(f"  baseline {l['launch_id']:22} r/{sub:13} avg {row['avg_weekly']} posts/week from {counts}", flush=True)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--baseline" in sys.argv:
        baseline()
    else:
        collect(args, retry_gaps="--retry-gaps" in sys.argv)
