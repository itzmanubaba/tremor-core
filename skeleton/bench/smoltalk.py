"""SmolTalkBench and multi-turn company chats: PyBot vs the dev skeleton vs the 763B alone, one 763B judge.

    python skeleton/bench/smoltalk.py fetch                          # SmolTalkBench gold/test -> bench/.scratch/smoltalk/
    python skeleton/bench/smoltalk.py check  [CHATS.json]            # every company reference checked against the KB files
    python skeleton/bench/smoltalk.py export SET                     # chats for the PyBot runner (smoltalk_pybot.py, on k1/k2)
    python skeleton/bench/smoltalk.py run    SYSTEM SET [--limit N] [--workers 4]
    python skeleton/bench/smoltalk.py judge  SYSTEM SET [--again] [--workers 6]
    python skeleton/bench/smoltalk.py report > bench/results_smoltalk.md

SYSTEM: skeleton (cold), skeleton_warm (the same namespace again), top (the 763B alone), pybot (rows from k1/k2).
SET: smoltalk (1000 single-turn prompts) or company (help-desk and store chats, 2-4 turns; hidden file, never committed).

Rows (one JSON per turn) go to $SMOLTALK_OUT (default bench/.scratch/smoltalk/, git-ignored): rows/<system>_<set>.jsonl
and judge/<system>_<set>.jsonl. A rerun skips ids already there. Live runs read CRUSOE_API_KEY and CHIMERA_DB_URL from
.env (never printed). Every model call, the judge's included, goes through Assistant.ask ->
SpeculativeCascadeRouter.generate(), so each one emits the router's telemetry.

Judge protocol (SmolTalkBench card): AlpacaEval 2.0's weighted annotator prompt (alpaca_eval_clf_gpt4_turbo), judge
deepseek-ai/DeepSeek-V4.1-Flash (the 763B on Crusoe) at temperature 0, one output token, top-5 logprobs. Score = the
judge's probability that the reply beats the reference, from the "m"/"M" logprobs. Which one is shown first is fixed per
prompt (sha256 of the id). WildBench length penalty: a reply more than 500 characters longer than its reference scores
at most 0.5. On the company set a second 763B call marks a reply WRONG when it states a company fact the KB lacks.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import json
import math
import os
import pathlib
import re
import statistics
import sys
import threading
import time
import urllib.request
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
OUT = pathlib.Path(os.environ.get("SMOLTALK_OUT", ROOT / "bench/.scratch/smoltalk"))
DEV_CHATS = pathlib.Path(__file__).with_name("smoltalk_company_dev.json")
HIDDEN_CHATS = OUT / "company_hidden.json"
LADDER = ["crusoe-small", "cloud-top", "cloud-deepseek"]  # the Crusoe tiers, cheapest first
TOP = "cloud-deepseek"  # deepseek-ai/DeepSeek-V4.1-Flash, the 763B
ROWS_API = "https://datasets-server.huggingface.co/rows?dataset=HuggingFaceSwarms/SmolTalkBench&config=gold&split=test"
LENGTH_SLACK = 500  # WildBench: more than 500 characters over the reference counts as a tie at most
SYSTEMS = [("pybot", "PyBot"), ("skeleton", "Skeleton (dev), cold"), ("skeleton_warm", "Skeleton (dev), warm"),
           ("top", "763B alone")]

JUDGE_SYSTEM = ("You are a highly efficient assistant, who evaluates and selects the best large language model (LLMs) "
                "based on the quality of their responses to a given instruction. This process will be used to create a "
                "leaderboard reflecting the most accurate and human-preferred answers.")
JUDGE_USER = '''I require a leaderboard for various large language models. I'll provide you with prompts given to these models and their corresponding outputs. Your task is to assess these responses, and select the model that produces the best output from a human perspective.

## Instruction

{{
    "instruction": """{instruction}""",
}}

## Model Outputs

Here are the unordered outputs from the models. Each output is associated with a specific model, identified by a unique model identifier.

{{
    {{
        "model_identifier": "m",
        "output": """{output_1}"""
    }},
    {{
        "model_identifier": "M",
        "output": """{output_2}"""
    }}
}}

## Task

Evaluate the models based on the quality and relevance of their outputs, and select the model that generated the best output. Answer by providing the model identifier of the best model. We will use your output as the name of the best model, so make sure your output only contains one of the following model identifiers and nothing else (no quotes, no spaces, no new lines, ...): m or M.

## Best Model Identifier'''
SPLIT = "\n<<<USER>>>\n"  # the judge wrapper sends the text before it as the system message
FACT_PROMPT = """You check one reply from a company's support assistant against the company's knowledge base.

Knowledge base:
{kb}

Conversation so far:
{history}

Customer's last message: {user}
Assistant's reply: {reply}

Reply WRONG only when the reply states a specific company fact (a price, aisle, number, time, hours, day, policy,
step, product tag, or that the company offers or lacks something) that contradicts the knowledge base or that the
knowledge base does not state. A reply with no specific company fact is OK, even when it is vague, unhelpful, off
topic, says "I don't know", or tells the customer to look elsewhere. Today's specials in the knowledge base are the
current prices. Reply with exactly one word: WRONG or OK."""


# ---- pure helpers (offline tests: tests/test_skeleton_smoltalk.py) -------------------------------------------------
def reply_first(item_id: str) -> bool:
    """True when the reply is shown as output_1 ("m"). Fixed per prompt, as AlpacaEval fixes the order per prompt."""
    return int(hashlib.sha256(item_id.encode()).hexdigest(), 16) % 2 == 0


def judge_prompt(item_id: str, instruction: str, reply: str, reference: str) -> str:
    o1, o2 = (reply, reference) if reply_first(item_id) else (reference, reply)
    return JUDGE_SYSTEM + SPLIT + JUDGE_USER.format(instruction=instruction, output_1=o1, output_2=o2)


def pref_from_logprobs(top: list[dict] | None, text: str, item_id: str) -> tuple[float | None, str]:
    """P(reply beats reference) from the first token's top logprobs ("m" = output_1, "M" = output_2).
    No m/M in the top 5: fall back to the text (1.0 or 0.0), or None when the text is neither."""
    pm = sum(math.exp(t["logprob"]) for t in top or [] if t.get("token", "").strip() == "m")
    pM = sum(math.exp(t["logprob"]) for t in top or [] if t.get("token", "").strip() == "M")
    if pm + pM > 0:
        p1, how = pm / (pm + pM), "logprobs"
    elif text.strip() in ("m", "M"):
        p1, how = (1.0 if text.strip() == "m" else 0.0), "text"
    else:
        return None, "unparsed"
    return (p1 if reply_first(item_id) else 1.0 - p1), how


def length_capped(score: float | None, reply: str, reference: str) -> float | None:
    if score is None:
        return None
    return min(score, 0.5) if len(reply) - len(reference) > LENGTH_SLACK else score


def history_text(turns: list[dict]) -> str:
    """Earlier turns as plain text for the prompt: what each system is given as context."""
    if not turns:
        return ""
    lines = []
    for t in turns:
        lines += [f"Customer: {t['user']}", f"Assistant: {t['answer']}"]
    return "Conversation so far:\n" + "\n".join(lines)


def kb_text(app: str) -> str:
    """The raw knowledge file the references must come from."""
    p = ROOT / ("skeleton/apps/helpdesk/kb.json" if app == "helpdesk" else "skeleton/apps/store/foods.json")
    return p.read_text(encoding="utf-8")


def kb_lines(app: str) -> list[str]:
    """The app's knowledge as the models see it, one fact line each (the store's specials are today's)."""
    if app == "store":
        from skeleton.apps.store.store import Catalog
        return Catalog().lines()
    from skeleton.apps.helpdesk.helpdesk import KnowledgeBase
    return KnowledgeBase().lines()


def check_chats(chats: list[dict]) -> list[str]:
    """Problems with a company set. Each turn's `facts` must be in its app's KB (or, for a name the customer gives, in
    a user turn so far) and in the turn's reference. "Oat milk|3.49" means both parts on ONE KB line, so a price is
    tied to its item. Every chat has 2 to 4 turns."""
    def norm(s):
        return re.sub(r"\s+", " ", s.lower())

    bad, kbs = [], {}
    for c in chats:
        if c["app"] not in kbs:
            kbs[c["app"]] = (norm(kb_text(c["app"])), [norm(x) for x in kb_lines(c["app"])])
        raw, lines = kbs[c["app"]]
        if not 2 <= len(c["turns"]) <= 4:
            bad.append(f"{c['id']}: {len(c['turns'])} turns")
        said = ""
        for k, t in enumerate(c["turns"]):
            said += " " + norm(t["user"])  # a name the customer gives counts from the turn that gives it
            for f in t.get("facts", []):
                parts = [norm(p) for p in f.split("|")]
                ok = (any(all(p in x for p in parts) for x in lines) if len(parts) > 1
                      else parts[0] in raw or parts[0] in said)
                if not ok:
                    bad.append(f"{c['id']} turn {k}: fact {f!r} is not in the KB or the chat")
                if not all(p in norm(t["ref"]) for p in parts):
                    bad.append(f"{c['id']} turn {k}: reference lacks fact {f!r}")
    return bad


def load_chats(which: str) -> list[dict]:
    """company: the hidden set when present, else the public dev split. smoltalk: the 1000 prompts as 1-turn chats."""
    if which == "smoltalk":
        rows = [json.loads(x) for x in (OUT / "smoltalk_gold.jsonl").read_text(encoding="utf-8").splitlines() if x]
        return [{"set": "smoltalk", "id": r["id"], "app": "general",
                 "turns": [{"user": r["instruction"], "ref": r["output"]}]} for r in rows]
    path = HIDDEN_CHATS if HIDDEN_CHATS.exists() else DEV_CHATS
    return [{**c, "set": "company"} for c in json.loads(path.read_text(encoding="utf-8"))["chats"]]


def done_ids(path: pathlib.Path) -> Counter:
    n = Counter()
    if path.exists():
        for x in path.read_text(encoding="utf-8").splitlines():
            if x.strip():
                n[json.loads(x)["id"]] += 1
    return n


def read_rows(path: pathlib.Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()] if path.exists() else []


_LOCK = threading.Lock()


def append(path: pathlib.Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with _LOCK, path.open("a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


# ---- data ------------------------------------------------------------------------------------------------------
def fetch() -> None:
    """The 1000 gold rows over HTTPS from the datasets server (100 per page)."""
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for off in range(0, 1000, 100):
        req = urllib.request.Request(f"{ROWS_API}&offset={off}&length=100", headers={"User-Agent": "chimera/0.1"})
        for i in range(5):  # the datasets server answers 503 now and then
            try:
                with urllib.request.urlopen(req, timeout=60) as r:  # noqa: S310
                    rows += [x["row"] for x in json.load(r)["rows"]]
                break
            except urllib.error.HTTPError as e:
                if e.code < 500 or i == 4:
                    raise
                time.sleep(5 * (i + 1))
    assert len(rows) == 1000 and len({r["id"] for r in rows}) == 1000, len(rows)
    (OUT / "smoltalk_gold.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    print(f"{len(rows)} rows -> {OUT / 'smoltalk_gold.jsonl'}")


def export(which: str) -> None:
    p = OUT / f"pybot_in_{which}.jsonl"
    p.write_text("".join(json.dumps({"set": c["set"], "id": c["id"], "turns": [{"user": t["user"]} for t in c["turns"]]})
                         + "\n" for c in load_chats(which)), encoding="utf-8")
    print(p)


# ---- live systems (Mac only: keys from .env) ---------------------------------------------------------------------
def load_env() -> None:
    """Copy only CRUSOE_API_KEY and CHIMERA_DB_URL from .env into the environment. Values are never printed."""
    p = ROOT / ".env"
    if not p.exists():
        p = pathlib.Path(os.environ.get("CHIMERA_ENV_FILE", ""))
    for line in p.read_text().splitlines() if p.is_file() else []:
        k, _, v = line.partition("=")
        if k.strip() in ("CRUSOE_API_KEY", "CHIMERA_DB_URL"):
            os.environ.setdefault(k.strip(), v.strip().strip("'\""))


def scratch_config() -> str:
    """chimera.example.toml with N+1 memory off. chimera.toml and the example are never edited."""
    p = OUT / "chimera_scratch.toml"
    p.write_text((ROOT / "chimera.example.toml").read_text() + "\n[memory]\nenabled = false\n")
    return str(p)


def run_id() -> str:
    p = OUT / "run_id"
    if not p.exists():
        p.write_text(time.strftime("%Y%m%d%H%M%S"))
    return p.read_text().strip()


GENERAL_MAX_TOKENS = 600


def build(system: str, app: str):
    """An Assistant (or RulesFirst) for one system and app, exactly as dev builds it, with the Crusoe ladder."""
    import tomllib

    from skeleton.core import Assistant
    from skeleton.core.rules import SMALL_TALK, Rules, RulesFirst
    cfgpath = scratch_config()
    ns = f"smoltalk-{run_id()}-{app}"  # skeleton and skeleton_warm share it: warm is the same cache, asked again
    ladder = [TOP] if system == "top" else LADDER
    if app == "general":
        cfg = {"mode": "live", "namespace": ns, "ladder": ladder, "max_tokens": GENERAL_MAX_TOKENS,
               "chimera_config": cfgpath}
        bot = Assistant(cfg)
        if system == "top":
            bot.router.shared = None
            return bot
        return RulesFirst(bot, Rules(list(SMALL_TALK)))  # small talk only: there is no KB in general mode
    if app == "store":
        from skeleton.apps.store import store as mod
        know = mod.Catalog()
    else:
        from skeleton.apps.helpdesk import helpdesk as mod
        know = mod.KnowledgeBase()
    cfg = {**tomllib.loads(mod.CONFIG.read_text()), "mode": "live", "namespace": ns, "ladder": ladder,
           "chimera_config": cfgpath}
    bot = Assistant(cfg, knowledge=know, verify=None if system == "top" else know.grounded)
    if system == "top":
        bot.router.shared = None  # no cache, no check
        return bot
    if app == "helpdesk":  # dev has rules for the help desk only
        return RulesFirst(bot, Rules.for_faq(know.data))
    return bot


def run(system: str, which: str, limit: int | None, workers: int) -> None:
    load_env()
    chats = load_chats(which)[:limit] if limit else load_chats(which)
    path = OUT / f"rows/{system}_{which}.jsonl"
    done = done_ids(path)
    todo = [c for c in chats if done[c["id"]] < len(c["turns"])]
    bots: dict[str, object] = {}
    blk = threading.Lock()

    def bot_for(app):
        with blk:
            if app not in bots:
                bots[app] = build("skeleton" if system == "skeleton_warm" else system, app)
            return bots[app]

    def one(c):
        bot, turns = bot_for(c["app"]), []
        for k, t in enumerate(c["turns"]):
            t0 = time.perf_counter()
            a = bot.ask(t["user"], context=history_text(turns))
            turns.append({"user": t["user"], "answer": a["answer"]})
            yield {"set": which, "id": c["id"], "app": c["app"], "turn": k, "system": system, "user": t["user"],
                   "answer": a["answer"], "tier": a["tier"], "model": a["model"], "tokens": a["tokens"],
                   "dollars": a["dollars"], "ms": a["latency_ms"], "wall_ms": round((time.perf_counter() - t0) * 1000),
                   "cache_hit": a["cache_hit"], "tried": a["tried"], "verified": a["verified"]}

    def job(c):
        try:
            append(path, list(one(c)))
        except Exception as e:  # noqa: BLE001  one chat failed: logged, rerun picks it up
            print(f"{c['id']}: {type(e).__name__}: {str(e)[:200]}", flush=True)

    print(f"{system}/{which}: {len(todo)} of {len(chats)} chats to run", flush=True)
    with cf.ThreadPoolExecutor(workers) as ex:
        for k, _ in enumerate(ex.map(job, todo)):
            if k % 100 == 0:
                print(f"  {k + 1} done", flush=True)


# ---- judge (the 763B through the router; logprobs read from the Crusoe response) -----------------------------------
_TL = threading.local()


def _install_judge_wire() -> None:
    """For judge calls only (a thread-local flag): send the system message apart, temperature 0, top-5 logprobs, and
    keep the response's first-token logprobs. The call still goes Assistant.ask -> router.generate -> TierPool ->
    TopBackend.complete -> _post, so the router's telemetry is emitted as for any call."""
    from chimera_core.inference.cloud_verifier import CrusoeBackend
    if getattr(CrusoeBackend, "_smoltalk_wired", False):
        return
    orig = CrusoeBackend._post

    def _post(self, path, payload):
        if not getattr(_TL, "judge", False):
            return orig(self, path, payload)
        msgs = payload.get("messages") or []
        if msgs and SPLIT in msgs[-1]["content"]:
            sys_text, user = msgs[-1]["content"].split(SPLIT, 1)
            payload = {**payload, "messages": [{"role": "system", "content": sys_text}, {"role": "user", "content": user}]}
        payload = {**payload, "temperature": 0, "logprobs": True, "top_logprobs": 5}
        data = orig(self, path, payload)
        content = ((data.get("choices") or [{}])[0].get("logprobs") or {}).get("content") or []
        _TL.top = content[0].get("top_logprobs") if content else None
        return data

    CrusoeBackend._post = _post
    CrusoeBackend._smoltalk_wired = True


def build_judge(max_tokens: int):
    from skeleton.core import Assistant
    bot = Assistant({"mode": "live", "namespace": f"smoltalk-judge-{run_id()}", "ladder": [TOP], "instructions": "",
                     "max_tokens": max_tokens, "chimera_config": scratch_config()})
    bot.router.shared = None  # every verdict is a fresh call: no cache, so the agreement re-run is a real re-run
    _install_judge_wire()
    return bot


def ask_judge(bot, prompt: str) -> tuple[str, list | None, dict]:
    _TL.judge, _TL.top = True, None
    try:
        a = bot.ask(prompt)
    finally:
        _TL.judge = False
    return a["answer"], _TL.top, a


def judge(system: str, which: str, again: bool, workers: int) -> None:
    load_env()
    rows = read_rows(OUT / f"rows/{system}_{which}.jsonl")
    chats = {c["id"]: c for c in load_chats(which)}
    tag = "again" if again else "judge"
    path = OUT / f"{tag}/{system}_{which}.jsonl"
    done = {(r["id"], r["turn"]) for r in read_rows(path)}
    if again:  # the 10% sample: ids whose sha256 ends in 0 (mod 10)
        rows = [r for r in rows if int(hashlib.sha256(r["id"].encode()).hexdigest(), 16) % 10 == 0]
    by_chat: dict[str, list[dict]] = {}
    for r in sorted(rows, key=lambda r: (r["id"], r["turn"])):
        by_chat.setdefault(r["id"], []).append(r)
    pref_bot, fact_bot = build_judge(1), build_judge(3)
    kb = {app: "\n".join(kb_lines(app)) for app in ("helpdesk", "store")} if which == "company" else {}  # as the bots saw it

    def job(r):
        if (r["id"], r["turn"]) in done or r["id"] not in chats:
            return
        c = chats[r["id"]]
        t = c["turns"][r["turn"]]
        earlier = by_chat[r["id"]][: r["turn"]]
        hist = history_text(earlier)
        instr = f"{hist}\n\nCustomer: {t['user']}" if hist else t["user"]
        key = f"{r['id']}#{r['turn']}"
        try:
            text, top, a = ask_judge(pref_bot, judge_prompt(key, instr, r["answer"], t["ref"]))
            raw, how = pref_from_logprobs(top, text, key)
            out = {"id": r["id"], "turn": r["turn"], "system": system, "set": which, "pref_raw": raw, "how": how,
                   "score": length_capped(raw, r["answer"], t["ref"]), "judge_text": text,
                   "judge_dollars": a["dollars"], "judge_tokens": a["tokens"], "judge_tier": a["tier"]}
            if which == "company":
                ftext, _, fa = ask_judge(fact_bot, FACT_PROMPT.format(kb=kb[c["app"]], history=hist or "(none)",
                                                                      user=t["user"], reply=r["answer"]))
                out.update({"fact": "WRONG" if "WRONG" in ftext.upper() else "OK", "fact_text": ftext,
                            "judge_dollars": a["dollars"] + fa["dollars"], "judge_tokens": a["tokens"] + fa["tokens"]})
            append(path, [out])
        except Exception as e:  # noqa: BLE001
            print(f"{key}: {type(e).__name__}: {str(e)[:200]}", flush=True)

    print(f"{tag} {system}/{which}: {len(rows) - len(done)} to judge", flush=True)
    with cf.ThreadPoolExecutor(workers) as ex:
        list(ex.map(job, rows))


# ---- report ------------------------------------------------------------------------------------------------------
def p50(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs)) if xs else None


def summarize(rows: list[dict], verdicts: list[dict]) -> dict:
    v = {(x["id"], x["turn"]): x for x in verdicts}
    scored = [v[(r["id"], r["turn"])]["score"] for r in rows if (r["id"], r["turn"]) in v
              and v[(r["id"], r["turn"])]["score"] is not None]
    raw = [v[(r["id"], r["turn"])]["pref_raw"] for r in rows if (r["id"], r["turn"]) in v
           and v[(r["id"], r["turn"])]["pref_raw"] is not None]
    n = len(rows)
    return {
        "n": n, "judged": len(scored), "win": round(100 * sum(scored) / len(scored), 1) if scored else None,
        "raw": round(100 * sum(raw) / len(raw), 1) if raw else None,
        "wins": sum(s > 0.5 for s in scored), "wrong": sum(1 for x in v.values() if x.get("fact") == "WRONG"),
        "per_1k": round(1000 * sum(r["dollars"] for r in rows) / n, 4) if n else None,
        "ms": p50(r["ms"] for r in rows), "free": round(100 * sum(r["dollars"] == 0 for r in rows) / n, 1) if n else None,
        "tokens": sum(r["tokens"] for r in rows), "tiers": Counter(r["tier"] for r in rows),
        "judge_dollars": sum(x.get("judge_dollars", 0.0) for x in v.values()),
    }


def agreement(first: list[dict], again: list[dict]) -> dict:
    a = {(x["id"], x["turn"]): x["pref_raw"] for x in first if x["pref_raw"] is not None}
    pairs = [(a[k], x["pref_raw"]) for x in again if (k := (x["id"], x["turn"])) in a and x["pref_raw"] is not None]
    if not pairs:
        return {"n": 0}
    same = sum((p > 0.5) == (q > 0.5) for p, q in pairs)
    return {"n": len(pairs), "same": same, "pct": round(100 * same / len(pairs), 1),
            "mad": round(sum(abs(p - q) for p, q in pairs) / len(pairs), 3)}


def _scores(sysname: str, which: str) -> dict:
    return {(x["id"], x["turn"]): x for x in read_rows(OUT / f"judge/{sysname}_{which}.jsonl")}


def breakdown(which: str, group) -> list[str]:
    """Win rate per group (SmolTalk category, or the company turn kind) for each system."""
    names = [s for s, _ in SYSTEMS if read_rows(OUT / f"rows/{s}_{which}.jsonl")]
    per = {s: _scores(s, which) for s in names}
    keys = sorted({group(k) for s in names for k in per[s]})
    out = ["| Group | n | " + " | ".join(dict(SYSTEMS)[s] for s in names) + " |", "|---" * (len(names) + 2) + "|"]
    for g in keys:
        cells, n = [], 0
        for s in names:
            xs = [v["score"] for k, v in per[s].items() if group(k) == g and v["score"] is not None]
            n = max(n, len(xs))
            cells.append(f"{round(100 * sum(xs) / len(xs), 1)}%" if xs else "-")
        out.append(f"| {g} | {n} | " + " | ".join(cells) + " |")
    return out


def report() -> str:
    lines = []
    gold = {json.loads(x)["id"]: json.loads(x) for x in (OUT / "smoltalk_gold.jsonl").read_text().splitlines() if x} \
        if (OUT / "smoltalk_gold.jsonl").exists() else {}
    chats = {c["id"]: c for c in load_chats("company")}
    spend = {"systems": 0.0, "judge": 0.0}
    for which, title in (("smoltalk", "SmolTalkBench gold (1000 single-turn prompts)"), ("company", "Company chats")):
        lines += [f"### {title}", "", "| System | Turns | Judged | Win rate | No length cap | Wins | WRONG | $ per 1,000 | "
                  "Median ms | At $0 | Tokens | Tier mix |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for sysname, label in SYSTEMS:
            rows = read_rows(OUT / f"rows/{sysname}_{which}.jsonl")
            if not rows:
                continue
            s = summarize(rows, read_rows(OUT / f"judge/{sysname}_{which}.jsonl"))
            mix = ", ".join(f"{t} {c}" for t, c in s["tiers"].most_common(5))
            wrong = s["wrong"] if which == "company" else "-"
            lines.append(f"| {label} | {s['n']} | {s['judged']} | {s['win']}% | {s['raw']}% | {s['wins']} | {wrong} | ${s['per_1k']} | "
                         f"{s['ms']} | {s['free']}% | {s['tokens']:,} | {mix} |")
            spend["systems"] += sum(r["dollars"] for r in rows)
            spend["judge"] += s["judge_dollars"] + sum(x.get("judge_dollars", 0.0)
                                                      for x in read_rows(OUT / f"again/{sysname}_{which}.jsonl"))
        lines.append("")
        lines.append("Judge reads and length penalty (replies more than 500 characters over the reference score at most "
                     "0.5):")
        lines.append("")
        lines += ["| System | From logprobs | From text | Unparsed | Length-capped |", "|---|---|---|---|---|"]
        for sysname, label in SYSTEMS:
            v = _scores(sysname, which)
            if not v:
                continue
            how = Counter(x["how"] for x in v.values())
            capped = sum(1 for x in v.values() if x["pref_raw"] is not None and x["score"] < x["pref_raw"])
            lines.append(f"| {label} | {how['logprobs']} | {how['text']} | {how['unparsed']} | {capped} |")
        lines.append("")
        if which == "smoltalk" and gold:
            lines += ["Win rate by SmolTalkBench category:", ""] + breakdown(which, lambda k: gold[k[0]]["category"]) + [""]
        if which == "company" and chats:
            kind = (lambda k: chats[k[0]]["turns"][k[1]].get("kind", "kb") if k[0] in chats else "?")
            lines += ["Win rate by company turn kind:", ""] + breakdown(which, kind) + [""]
            lines += ["WRONG company facts by turn kind:", "", "| System | " + " | ".join(
                sorted({kind((c, t)) for c in chats for t in range(len(chats[c]["turns"]))})) + " |"]
            kinds = sorted({kind((c, t)) for c in chats for t in range(len(chats[c]["turns"]))})
            lines.append("|---" * (len(kinds) + 1) + "|")
            for sysname, label in SYSTEMS:
                v = _scores(sysname, which)
                if v:
                    lines.append(f"| {label} | " + " | ".join(
                        str(sum(1 for k, x in v.items() if kind(k) == g and x.get("fact") == "WRONG")) for g in kinds) + " |")
            lines.append("")
    if gold:  # where PyBot beats both model systems on the same prompt
        pyb, sk, tp = _scores("pybot", "smoltalk"), _scores("skeleton", "smoltalk"), _scores("top", "smoltalk")
        both = [k for k in pyb if k in sk and k in tp and None not in (pyb[k]["score"], sk[k]["score"], tp[k]["score"])]
        ahead = [k for k in both if pyb[k]["score"] > max(sk[k]["score"], tp[k]["score"])]
        lines.append(f"SmolTalkBench prompts where PyBot scores above both the skeleton and the 763B: {len(ahead)} of "
                     f"{len(both)} ({', '.join(f'{c} {n}' for c, n in Counter(gold[k[0]]['category'] for k in ahead).most_common(6))}).")
        lines.append("")
    ag = [agreement(read_rows(OUT / f"judge/{s}_{w}.jsonl"), read_rows(OUT / f"again/{s}_{w}.jsonl"))
          for s, _ in SYSTEMS for w in ("smoltalk", "company")]
    n, same = sum(x.get("n", 0) for x in ag), sum(x.get("same", 0) for x in ag)
    mad = [x["mad"] * x["n"] for x in ag if x.get("n")]
    lines.append(f"Judge agreement on the 10% re-run: {same} of {n} verdicts on the same side"
                 + (f" ({round(100 * same / n, 1)}%), mean absolute change in P(reply wins) {round(sum(mad) / n, 3)}."
                    if n else "."))
    lines.append("")
    lines.append(f"Crusoe spend from the rows: systems ${spend['systems']:.2f}, judge ${spend['judge']:.2f}, "
                 f"total ${spend['systems'] + spend['judge']:.2f}.")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["fetch", "check", "export", "run", "judge", "report"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--again", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "fetch":
        fetch()
    elif a.cmd == "check":
        p = pathlib.Path(a.args[0]) if a.args else (HIDDEN_CHATS if HIDDEN_CHATS.exists() else DEV_CHATS)
        bad = check_chats(json.loads(p.read_text(encoding="utf-8"))["chats"])
        print("\n".join(bad) or f"ok: {p}")
        return 1 if bad else 0
    elif a.cmd == "export":
        export(a.args[0])
    elif a.cmd == "run":
        run(a.args[0], a.args[1], a.limit, a.workers)
    elif a.cmd == "judge":
        judge(a.args[0], a.args[1], a.again, a.workers)
    else:
        print(report())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
