"""launch_sentiment_classify.py — tone + topic tags + one-line reason per item (Claude, Message Batches API).

Rubric: docs/launch_sentiment_rubric.md (sent word for word, prompt-cached). 20 items per request. Batch API = 50% of the
standard token price. Each item's text is capped at MAX_CHARS characters (most comments are far shorter); every capped
item is counted in the run report.
Inputs  (private): data/private/launch_sentiment/{reddit,youtube}_items.csv.gz
Outputs (private): data/private/launch_sentiment/labels.csv  (launch_id, id, tone, tags, reason, rubric, model, run)
                   data/private/launch_sentiment/classify_runs.csv  (tokens and measured cost per run)
  venv/bin/python scripts/launch_sentiment_classify.py --pilot 500     # stratified random sample, then STOP for approval
  venv/bin/python scripts/launch_sentiment_classify.py --all           # everything not yet labelled (needs approval)
  venv/bin/python scripts/launch_sentiment_classify.py --collect BATCH_ID   # resume waiting on a submitted batch
"""
import json, re, sys, time, datetime as dt
from pathlib import Path
import pandas as pd
import anthropic
from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
from anthropic.types.messages.batch_create_params import Request

ROOT = Path(__file__).parent.parent
PRIV = ROOT / "data" / "private" / "launch_sentiment"
RUBRIC = (ROOT / "docs" / "launch_sentiment_rubric.md").read_text()
RUBRIC_V = re.search(r"Rubric version: (\S+)", RUBRIC).group(1)
LABELS, RUNS = PRIV / "labels.csv", PRIV / "classify_runs.csv"
LAUNCHES = pd.read_csv(ROOT / "config" / "launch_sentiment_launches.csv", dtype=str).set_index("launch_id")["launch"]
MODEL = "claude-opus-5-5"
PRICE = {"in": 4.00, "out": 20.00, "cache_write": 5.00, "cache_read": 0.20}   # $ per 1M tokens, standard
BATCH_DISCOUNT = 0.5
PER_REQ, MAX_CHARS = 20, 2500
TONES = ["positive", "negative", "neutral"]
TAGS = ["price_value", "model_quality", "rules_game", "availability", "intent_to_buy", "already_bought",
        "regret_quitting", "edition_comparison", "resale_scalpers"]
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["items"], "properties": {"items": {
    "type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["key", "tone", "tags", "reason"],
                               "properties": {"key": {"type": "string"}, "tone": {"type": "string", "enum": TONES},
                                              "tags": {"type": "array", "items": {"type": "string", "enum": TAGS}},
                                              "reason": {"type": "string"}}}}}}
SYSTEM = [{"type": "text", "text": "You label community comments about Games Workshop product launches for a research "
           "project. Follow this rubric exactly and return one entry per item, using each item's key.\n\n" + RUBRIC,
           "cache_control": {"type": "ephemeral"}}]


def load_items():
    fs = [PRIV / f for f in ("reddit_items.csv.gz", "youtube_items.csv.gz") if (PRIV / f).exists()]
    d = pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False).assign(source=f.name.split("_")[0]) for f in fs])
    return d.drop_duplicates(["launch_id", "id"])


def build(chunk, n):
    lines = [f"Launch: {LAUNCHES[chunk['launch_id'].iloc[0]]}\n"]
    for _, r in chunk.iterrows():
        lines.append(f"<item key=\"{r['launch_id']}|{r['id']}\">\n{r['text'][:MAX_CHARS]}\n</item>")
    return Request(custom_id=f"r{n}", params=MessageCreateParamsNonStreaming(
        model=MODEL, max_tokens=8000, system=SYSTEM, output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
        messages=[{"role": "user", "content": "\n".join(lines)}]))


def submit(items, run):
    reqs, n = [], 0
    for _, g in items.groupby("launch_id"):          # one launch per request so the launch name is unambiguous
        for i in range(0, len(g), PER_REQ):
            reqs.append(build(g.iloc[i:i + PER_REQ], n)); n += 1
    b = anthropic.Anthropic().messages.batches.create(requests=reqs)
    pd.DataFrame([{"run": run, "batch_id": b.id, "items": len(items), "requests": len(reqs),
                   "capped_items": int((items["text"].str.len() > MAX_CHARS).sum()), "submitted": dt.datetime.now().isoformat(timespec="seconds")}]
                 ).to_csv(PRIV / "classify_batches.csv", mode="a", header=not (PRIV / "classify_batches.csv").exists(), index=False)
    print(f"submitted batch {b.id}: {len(items)} items in {len(reqs)} requests", flush=True)
    return b.id


def collect(batch_id, run):
    c = anthropic.Anthropic()
    while (b := c.messages.batches.retrieve(batch_id)).processing_status != "ended":
        print(f"  {b.processing_status}: {b.request_counts.processing} requests still processing", flush=True); time.sleep(60)
    tok = {"in": 0, "out": 0, "cache_write": 0, "cache_read": 0}
    rows, problems = [], []
    for r in c.messages.batches.results(batch_id):
        if r.result.type != "succeeded":
            problems.append(f"{r.custom_id}: {r.result.type}"); continue
        m = r.result.message
        u = m.usage
        tok["in"] += u.input_tokens; tok["out"] += u.output_tokens
        tok["cache_write"] += u.cache_creation_input_tokens or 0; tok["cache_read"] += u.cache_read_input_tokens or 0
        if m.stop_reason != "end_turn":
            problems.append(f"{r.custom_id}: stop_reason {m.stop_reason}"); continue
        for x in json.loads(next(b.text for b in m.content if b.type == "text"))["items"]:
            lid, _, iid = x["key"].partition("|")
            rows.append({"launch_id": lid, "id": iid, "tone": x["tone"], "tags": "|".join(sorted(set(x["tags"]))),
                         "reason": x["reason"].replace("\n", " "), "rubric": RUBRIC_V, "model": MODEL, "run": run})
    if rows:
        pd.DataFrame(rows).to_csv(LABELS, mode="a", header=not LABELS.exists(), index=False)
    cost = sum(tok[k] * PRICE[k] for k in tok) / 1e6 * BATCH_DISCOUNT
    rep = {"run": run, "batch_id": batch_id, "labelled": len(rows), **{f"tok_{k}": v for k, v in tok.items()},
           "cost_usd": round(cost, 4), "cost_per_item_usd": round(cost / max(1, len(rows)), 6), "problems": "; ".join(problems)}
    pd.DataFrame([rep]).to_csv(RUNS, mode="a", header=not RUNS.exists(), index=False)
    print(json.dumps(rep, indent=1))
    return rep


if __name__ == "__main__":
    a = sys.argv[1:]
    run = dt.datetime.now().strftime("%Y%m%d%H%M")
    if "--collect" in a:
        collect(a[a.index("--collect") + 1], run); sys.exit()
    items = load_items()
    done = set(zip(*[pd.read_csv(LABELS, dtype=str)[k] for k in ("launch_id", "id")])) if LABELS.exists() else set()
    items = items[[k not in done for k in zip(items["launch_id"], items["id"])]]
    if "--pilot" in a:
        n = int(a[a.index("--pilot") + 1])
        strata = items.groupby(["launch_id", "window"])           # spread the pilot across every launch and window
        per = max(1, n // max(1, strata.ngroups))
        items = strata.sample(frac=1, random_state=42).groupby(["launch_id", "window"]).head(per)
        items = items.sample(n=min(n, len(items)), random_state=42)
        run = "pilot_" + run
    elif "--all" not in a:
        sys.exit(__doc__)
    collect(submit(items, run), run)
