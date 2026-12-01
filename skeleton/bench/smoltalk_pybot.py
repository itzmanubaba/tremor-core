"""Run PyBot (huggingface/pybot) over SmolTalkBench prompts or multi-turn chats. Standard library only.

    python smoltalk_pybot.py --pybot /root/pybot --chats chats.jsonl --out pybot_rows.jsonl [--workers 3] [--shard 0/2]

chats.jsonl: one {"set", "id", "turns": [{"user": ...}, ...]} per line. One PyBot process per chat (piped input gives
one reply per line; a "/reset" line is not honoured when piped, so chats never share a process). Fixed seed -s 0,
empty environment (no keys), stdin closed after the last turn. One row per turn is appended to --out; a rerun skips
chats whose every turn is already there.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import re
import subprocess
import sys
import threading
import time

MARK = re.compile(r"^\[module: (?P<module>[^|\]]+?)(?: \| (?P<ms>\d+) ms)?\]$")


def parse_verbose(out: str) -> list[dict]:
    """PyBot -v output -> [{"answer", "module", "ms"}], one per reply. A reply is every line before its [module] line."""
    replies, buf = [], []
    for line in out.splitlines():
        m = MARK.match(line.strip())
        if m:
            replies.append({"answer": "\n".join(buf).strip(), "module": m["module"].strip(),
                            "ms": int(m["ms"]) if m["ms"] else None})
            buf = []
        else:
            buf.append(line)
    return replies


def run_chat(pybot: str, python: str, turns: list[str], timeout: float = 600) -> tuple[list[dict], float]:
    t0 = time.perf_counter()
    # PyBot prints a reply on stdout and its [module | ms] line on stderr: one unbuffered pipe keeps them in order
    env = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/root"), "PYTHONHASHSEED": "0",
           "PYTHONUNBUFFERED": "1"}
    text = "".join(t.replace("\n", " ") + "\n" for t in turns)
    p = subprocess.run([python, "-m", "pybot", "-s", "0", "-v"], cwd=pybot, env=env, input=text,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=timeout)
    return parse_verbose(p.stdout), (time.perf_counter() - t0) * 1000


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pybot", required=True)
    ap.add_argument("--chats", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--shard", default="0/1", help="i[,j...]/n: this process takes chats whose index %% n is listed")
    a = ap.parse_args(argv)
    mine, n = a.shard.split("/")
    keep, n = {int(x) for x in mine.split(",")}, int(n)
    chats = [json.loads(x) for x in open(a.chats, encoding="utf-8") if x.strip()]
    chats = [c for k, c in enumerate(chats) if k % n in keep]
    done: dict[str, int] = {}
    if os.path.exists(a.out):
        for x in open(a.out, encoding="utf-8"):
            if x.strip():
                r = json.loads(x)
                done[r["id"]] = done.get(r["id"], 0) + 1
    todo = [c for c in chats if done.get(c["id"], 0) < len(c["turns"])]
    lock = threading.Lock()
    print(f"{len(todo)} of {len(chats)} chats to run", flush=True)

    def one(c):
        replies, wall = run_chat(a.pybot, a.python, [t["user"] for t in c["turns"]])
        rows = []
        for k, t in enumerate(c["turns"]):
            r = replies[k] if k < len(replies) else {"answer": "", "module": "none", "ms": None}
            rows.append({"set": c["set"], "id": c["id"], "turn": k, "system": "pybot", "user": t["user"],
                         "answer": r["answer"], "tier": f"pybot:{r['module']}", "model": "pybot", "tokens": 0,
                         "dollars": 0.0, "ms": r["ms"], "wall_ms": round(wall), "cache_hit": False, "tried": []})
        with lock, open(a.out, "a", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")

    with cf.ThreadPoolExecutor(a.workers) as ex:
        for k, _ in enumerate(ex.map(one, todo)):
            if k % 50 == 0:
                print(f"done {k + 1}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
