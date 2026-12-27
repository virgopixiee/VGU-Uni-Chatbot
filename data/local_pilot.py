"""Bounded local-only /chat diagnostics. Default invocation plans, never generates."""

import argparse
import fcntl
import hashlib
import json
import math
import os
import signal
import statistics
import subprocess
import sys
import time
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit

import httpx
from fastapi import HTTPException

DATA = Path(__file__).resolve().parent
ROOT = DATA.parent
sys.path.insert(0, str(ROOT))


def fingerprint(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def save(path, payload):
    tmp = path.with_suffix(".partial")
    with tmp.open("w", encoding="utf8") as out:
        json.dump(
            dict(payload=payload, sha256=fingerprint(payload)),
            out,
            ensure_ascii=False,
            indent=2,
        )
        out.flush()
        os.fsync(out.fileno())
    tmp.replace(path)


def read(path):
    obj = json.loads(path.read_text(encoding="utf8"))
    if fingerprint(obj["payload"]) != obj["sha256"]:
        raise ValueError("Damaged checkpoint")
    return obj["payload"]


def endpoint(url):
    loc = urlsplit(url)
    if (
        loc.scheme != "http"
        or loc.hostname not in {"127.0.0.1", "::1", "localhost"}
        or loc.username is not None
        or loc.password is not None
        or loc.query
        or loc.fragment
        or loc.path not in ("", "/")
        or not loc.port
    ):
        raise ValueError("Use an explicit local HTTP Ollama port")
    return url.rstrip("/")


def identity(opts, questions, model_hash):
    paths = [
        *sorted((ROOT / "backend").rglob("*.py")),
        ROOT / "main.py",
        Path(__file__),
        DATA / "pages.json",
        DATA / "year1.json",
        DATA / "curated/knowledge_base_v4.xlsx",
    ]
    files = {
        str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in paths
    }
    git = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True
    )
    return dict(
        revision=git.stdout.strip() or "export",
        files=files,
        model_digest=model_hash,
        cases=fingerprint(questions),
        config={
            k: v
            for k, v in vars(opts).items()
            if k not in {"out", "batch", "generate", "cases"}
        },
    )


def summary(state):
    rows = state["results"]
    latency = [r["seconds"] for r in rows if "seconds" in r]
    return dict(
        snapshot=fingerprint(state["identity"]),
        calls=state["calls"],
        elapsed_seconds=state["elapsed"],
        status=dict(Counter(r["status"] for r in rows)),
        median_seconds=statistics.median(latency) if latency else None,
        total_tokens=sum(r.get("tokens", 0) for r in rows),
        measured_calls=sum("tokens" in r for r in rows),
        flags=dict(Counter(f for r in rows for f in r.get("flags", []))),
        load_samples=[r["load"] for r in rows if "load" in r],
        stop=state.get("stop"),
    )


@contextmanager
def deadline(seconds):
    def expire(*_):
        raise TimeoutError("Wall time exceeded")

    prior = signal.signal(signal.SIGALRM, expire)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, prior)


def execute(opts, cases, signature, invoke, clock=time.monotonic):
    path = opts.out / "manifest.json"
    if not path.exists() and any(
        (opts.out / f).exists() for f in ("summary.json", "manifest.partial")
    ):
        raise ValueError("Manifest missing. Restore a checked backup before resuming.")
    state = (
        read(path)
        if path.exists()
        else dict(identity=signature, calls=0, elapsed=0, results=[])
    )
    if signature != state["identity"]:
        raise ValueError(
            "Incompatible snapshot, model or configuration. Use a new directory."
        )
    rows = state["results"]
    ids = {q["id"] for q in cases}
    if (
        not math.isfinite(state["elapsed"])
        or state["elapsed"] < 0
        or not 0 <= state["calls"] <= opts.limit
        or len({(r["id"], r["attempt"]) for r in rows}) != len(rows)
        or sum(r.get("sent", False) for r in rows) != state["calls"]
        or any(
            r["id"] not in ids
            or r["status"] not in {"pending", "ok", "error", "uncertain"}
            or (r["status"] == "ok" and not r.get("answer"))
            for r in rows
        )
    ):
        raise ValueError("Incomplete or inconsistent results")
    # A pending attempt might have reached Ollama. Retain its full time reservation.
    for r in rows:
        if r["status"] == "pending":
            r["status"] = "uncertain"
    state["stop"] = "complete"
    save(path, state)
    start, spent = clock(), state["elapsed"]
    batch = 0
    for q in cases:
        prior = [r for r in rows if r["id"] == q["id"]]
        if any(r["status"] in ("ok", "uncertain") for r in prior):
            continue
        history = []
        if q.get("after"):
            parent = next(
                (r for r in rows if r["id"] == q["after"] and r["status"] == "ok"), None
            )
            if not parent:
                state["stop"] = "missing history"
                break
            history = parent["history"] + [
                dict(role="user", content=parent["question"]),
                dict(role="assistant", content=parent["answer"]),
            ]
        for attempt in range(len(prior), opts.retries + 1):
            remain = opts.seconds - spent - (clock() - start)
            if state["calls"] >= opts.limit or remain < 1 or batch >= opts.batch:
                state["stop"] = (
                    "call cap"
                    if state["calls"] >= opts.limit
                    else ("time cap" if remain < 1 else "batch")
                )
                break
            if len(rows) >= 3 and all(r["status"] != "ok" for r in rows[-3:]):
                state["stop"] = "consecutive errors"
                break
            timeout = min(remain, opts.timeout)
            before = clock()
            row = dict(
                id=q["id"],
                attempt=attempt,
                question=q["question"],
                history=history,
                status="pending",
                sent=False,
            )
            rows.append(row)
            batch += 1
            state["elapsed"] = spent + before - start + timeout
            save(path, state)

            def reserve():
                if row["sent"] or state["calls"] >= opts.limit:
                    raise RuntimeError("Unexpected additional generation")
                row["sent"] = True
                state["calls"] += 1
                save(path, state)

            try:
                with deadline(max(0.001, timeout - (clock() - before))):
                    reply = invoke(q, history, reserve, row, timeout)
                answer = reply["answer"]
                if not isinstance(answer, str) or not answer.strip():
                    raise ValueError("Empty reply")
                flags = []
                if reply["language"] != q["lang"]:
                    flags.append("language")
                if reply["sources"] and "https://" not in answer:
                    flags.append("check_citations")
                if row.get("done_reason") == "length":
                    flags.append("truncated")
                row.update(reply, status="ok", flags=flags)
            except (TimeoutError, httpx.TimeoutException):
                row.update(status="uncertain", failure="timeout")
            except (
                ValueError,
                RuntimeError,
                httpx.HTTPError,
                KeyError,
                TypeError,
                HTTPException,
            ) as exc:
                row.update(status="error", failure=type(exc).__name__)
                if isinstance(exc, HTTPException):
                    row["http_status"] = exc.status_code
                    if isinstance(exc.__cause__, httpx.TimeoutException):
                        row["status"] = "uncertain"
            row["seconds"] = clock() - before
            row["load"] = os.getloadavg()[0]
            state["elapsed"] = spent + clock() - start
            save(path, state)
            if row["status"] != "error":
                break
        if state["stop"] != "complete":
            break
    if state["stop"] == "complete" and any(
        r["id"] not in {x["id"] for x in rows if x["status"] == "ok"} for r in cases
    ):
        state["stop"] = "completed with gaps"
    save(path, state)
    result = summary(state)
    save(opts.out / "summary.json", result)
    return result


def run(o, questions):
    os.environ.update(
        LLM_PROVIDER="ollama",
        OLLAMA_URL=o.endpoint,
        OLLAMA_MODEL=o.model,
        PYTHON_DOTENV_DISABLED="1",
        PAGES_DATA_FILE=str(DATA / "pages.json"),
    )
    from run_live_eval import check_pages_parity

    if not check_pages_parity(DATA / "pages.json")["parity_ok"]:
        raise ValueError("Rebuild pages first")
    import main

    # Explicit index loading avoids startup warm-up calls.
    main.load_index()
    with httpx.Client(trust_env=False, timeout=5) as client:
        tags = client.get(o.endpoint + "/api/tags").raise_for_status().json()["models"]
        model = next((m for m in tags if m["name"] == o.model), None)
        if (
            not model
            or not model.get("digest")
            or "cloud" in o.model.lower()
            or model.get("remote_host")
        ):
            raise ValueError("Install an explicitly tagged, local model")
        info = (
            client.post(o.endpoint + "/api/show", json={"model": o.model})
            .raise_for_status()
            .json()
        )
        if info.get("remote_model") or info.get("remote_host"):
            raise ValueError("Remote model disabled")
        sig = identity(o, questions, model["digest"])

        def invoke(q, history, reserve, row, timeout):
            def post(url, json, **kwargs):
                if url != o.endpoint + "/api/chat" or json["model"] != o.model:
                    raise ValueError("Unexpected inference target")
                json.setdefault("options", {}).update(num_predict=o.tokens, seed=o.seed)
                row["request_hash"] = fingerprint(json)
                reserve()
                response = client.post(url, json=json, timeout=timeout)
                body = response.raise_for_status().json()
                if not body.get("done"):
                    raise ValueError("Incomplete model response")
                if "eval_count" in body:
                    row["tokens"] = body["eval_count"] + body.get(
                        "prompt_eval_count", 0
                    )
                for k in (
                    "prompt_eval_count",
                    "eval_count",
                    "total_duration",
                    "load_duration",
                    "done_reason",
                ):
                    row[k] = body.get(k)
                return response

            with patch("backend.llm.httpx.post", post):
                return main.chat(
                    main.ChatRequest(message=q["question"], history=history)
                )

        return execute(o, questions, sig, invoke)


def main_cli():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generate", action="store_true")
    parser.add_argument("--cases", type=Path, default=DATA / "pilot.jsonl")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--endpoint", type=endpoint, default="http://127.0.0.1:11434")
    parser.add_argument("--model", default="gemma3:4b")
    bounds = [
        ("questions", 20, 300),
        ("limit", 20, 300),
        ("seconds", 1800, 10800),
        ("tokens", 320, 2048),
        ("batch", 20, 300),
        ("timeout", 100, 600),
        ("retries", 0, 2),
        ("seed", 42, 2147483647),
    ]
    for name, default, _ in bounds:
        parser.add_argument("--" + name, type=int, default=default)
    o = parser.parse_args()
    if any(
        not (0 if name in ("seed", "retries") else 1) <= getattr(o, name) <= maximum
        for name, _, maximum in bounds
    ):
        parser.error("Invalid limits")
    qs = list(map(json.loads, o.cases.read_text(encoding="utf8").splitlines()))[
        : o.questions
    ]
    if not qs:
        parser.error("Empty input")
    seen = set()
    for q in qs:
        if (
            q["id"] in seen
            or q.get("after")
            and q["after"] not in seen
            or q["lang"] not in {"en", "vi"}
            or not 2 <= len(q["question"]) <= 1000
        ):
            parser.error("Invalid case order, ID, question or language")
        seen.add(q["id"])
    if not o.generate:
        print(
            json.dumps(
                dict(
                    questions=len(qs),
                    max_calls=min(o.limit, len(qs) * (o.retries + 1)),
                    seconds=o.seconds,
                    model=o.model,
                    mode="plan",
                )
            )
        )
        return
    if not o.out or o.out.resolve().is_relative_to(ROOT):
        parser.error("Set --out outside this checkout")
    os.umask(0o077)
    if any(
        (parent / ".git").exists()
        for parent in [o.out.resolve(), *o.out.resolve().parents]
    ):
        parser.error("Choose an output directory outside Git")
    o.out.mkdir(parents=True, exist_ok=True)
    with (o.out / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        print(json.dumps(run(o, qs)))


if __name__ == "__main__":
    main_cli()
