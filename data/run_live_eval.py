"""Single-command Gate F live answer capture runner (strictly under data/)."""

import argparse
from contextlib import contextmanager, redirect_stdout
from datetime import datetime, timezone
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from typing import Any
from unittest.mock import patch

import httpx

DATA_DIR = Path(__file__).resolve().parent
REPO_ROOT = DATA_DIR.parent
for _path in (str(REPO_ROOT), str(DATA_DIR)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from backend.config import load_settings
import evaluate_answers
from scripts import build_pages
from validate import WORKBOOK, read_cases, read_corpus

CROSS_YEAR_AUDIT_PATH = DATA_DIR / "eval" / "cross_year_live_audit.jsonl"
REPORTS_DIR = DATA_DIR / "eval" / "reports"
MIN_CHAT_QUESTION_LEN = 2
MAX_CHAT_QUESTION_LEN = 1000
SERVING_LANGUAGES = {"en", "vi"}
VIETNAMESE_ONLY_LETTERS = set(
    "ăâđêôơưĩũạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ"
)
LIVE_SUITES = ("acceptance", "cross_year_live_audit", "holdout")


def _launch_instructions(ollama_model: str = "gemma3:4b", gemini_model: str = "gemini-3.5-flash") -> list[str]:
    return [
        f"Ollama (PowerShell): ollama serve; ollama pull {ollama_model}; python data/run_live_eval.py --suite all --capture-output",
        f'Gemini (PowerShell): $env:LLM_PROVIDER="gemini"; $env:GEMINI_API_KEY="<your-key>"; $env:GEMINI_MODEL="{gemini_model}"; python data/run_live_eval.py --suite all --capture-output',
        "Existing server:     python data/run_live_eval.py --url http://localhost:8000 --suite all --capture-output",
    ]


def _extract_ollama_model_names(payload: Any) -> list[str]:
    if not isinstance(payload, dict):
        return []
    models = payload.get("models")
    if not isinstance(models, list):
        return []
    names: list[str] = []
    for entry in models:
        if not isinstance(entry, dict):
            continue
        for key in ("name", "model"):
            value = entry.get(key)
            if isinstance(value, str) and value.strip() and value not in names:
                names.append(value.strip())
    return names


def _ollama_model_matches(target: str, available_models: list[str]) -> bool:
    if not target:
        return False
    if target in available_models:
        return True
    if ":" not in target and f"{target}:latest" in available_models:
        return True
    return False


def probe_ollama(
    ollama_url: str,
    model: str,
    client: httpx.Client | None = None,
    timeout: float = 3.0,
) -> tuple[bool, bool, list[str], str]:
    """Probe Ollama /api/tags and verify the target model is listed.

    Returns (server_reachable, model_present, listed_models, reason).
    """
    url = f"{ollama_url.rstrip('/')}/api/tags"
    owns_client = client is None
    http = client or httpx.Client(timeout=timeout, trust_env=False)
    try:
        response = http.get(url)
        response.raise_for_status()
        payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        return False, False, [], f"Ollama unreachable at {url}: {exc}"
    finally:
        if owns_client:
            http.close()

    models = _extract_ollama_model_names(payload)
    if _ollama_model_matches(model, models):
        return True, True, models, f"Ollama model '{model}' is available at {ollama_url}."
    return (
        True,
        False,
        models,
        f"Ollama responded at {ollama_url}, but model '{model}' is not listed in /api/tags (found: {models or 'none'}).",
    )


def detect_llm(
    env: dict[str, str] | None = None,
    client: httpx.Client | None = None,
    ollama_timeout: float = 3.0,
) -> dict[str, Any]:
    """Auto-detect reachable LLM provider and exact resolved model/env."""
    target_env = dict(os.environ if env is None else env)
    raw_provider = (target_env.get("LLM_PROVIDER") or "").strip().lower()

    with patch.dict(os.environ, target_env, clear=True):
        try:
            settings = load_settings()
        except ValueError as exc:
            return {
                "available": False,
                "provider": None,
                "model": None,
                "explicit_llm_provider": bool(raw_provider),
                "ollama_url": target_env.get("OLLAMA_URL", "http://localhost:11434").rstrip("/"),
                "ollama_model": target_env.get("OLLAMA_MODEL", "gemma3:4b"),
                "ollama_reachable": False,
                "ollama_models": [],
                "gemini_configured": bool((target_env.get("GEMINI_API_KEY") or "").strip()),
                "gemini_model": target_env.get("GEMINI_MODEL", "gemini-3.5-flash"),
                "subprocess_env": dict(target_env),
                "reason": str(exc),
                "launch_instructions": _launch_instructions(),
            }

    gemini_key = (settings.gemini_api_key or "").strip()
    gemini_configured = bool(gemini_key)
    instructions = _launch_instructions(settings.ollama_model, settings.gemini_model)

    def _result(
        available: bool,
        provider: str | None,
        model: str | None,
        ollama_reachable: bool,
        ollama_models: list[str],
        reason: str,
    ) -> dict[str, Any]:
        sub_env = dict(target_env)
        if available and provider:
            # Explicit override ensures backend/config.py (which defaults to ollama) uses the selected provider.
            sub_env["LLM_PROVIDER"] = provider
        return {
            "available": available,
            "provider": provider,
            "model": model,
            "explicit_llm_provider": bool(raw_provider),
            "ollama_url": settings.ollama_url,
            "ollama_model": settings.ollama_model,
            "ollama_reachable": ollama_reachable,
            "ollama_models": ollama_models,
            "gemini_configured": gemini_configured,
            "gemini_model": settings.gemini_model,
            "subprocess_env": sub_env,
            "reason": reason,
            "launch_instructions": instructions,
        }

    if raw_provider == "gemini":
        if gemini_configured:
            return _result(
                True,
                "gemini",
                settings.gemini_model,
                False,
                [],
                f"Gemini configured via LLM_PROVIDER=gemini with model '{settings.gemini_model}'.",
            )
        return _result(
            False,
            None,
            None,
            False,
            [],
            "LLM_PROVIDER=gemini is set, but GEMINI_API_KEY is missing or empty.",
        )

    ollama_reachable, ollama_has_model, ollama_models, ollama_reason = probe_ollama(
        settings.ollama_url,
        settings.ollama_model,
        client=client,
        timeout=ollama_timeout,
    )

    if raw_provider == "ollama":
        if ollama_has_model:
            return _result(
                True,
                "ollama",
                settings.ollama_model,
                ollama_reachable,
                ollama_models,
                ollama_reason,
            )
        return _result(False, None, None, ollama_reachable, ollama_models, ollama_reason)

    # LLM_PROVIDER unset: prefer active Ollama if model is present; otherwise fall back to Gemini if configured.
    if ollama_has_model:
        return _result(
            True,
            "ollama",
            settings.ollama_model,
            ollama_reachable,
            ollama_models,
            ollama_reason,
        )

    if gemini_configured:
        return _result(
            True,
            "gemini",
            settings.gemini_model,
            ollama_reachable,
            ollama_models,
            (
                f"LLM_PROVIDER is unset and Ollama is inactive ({ollama_reason}); "
                f"auto-selected Gemini ('{settings.gemini_model}') and setting LLM_PROVIDER=gemini."
            ),
        )

    return _result(
        False,
        None,
        None,
        ollama_reachable,
        ollama_models,
        f"No live LLM reachable. {ollama_reason} Also GEMINI_API_KEY is not set.",
    )


def _expected_pages_from_workbook() -> tuple[list[dict[str, Any]], int]:
    corpus, _ = read_corpus()
    en_vi_count = sum(1 for row in corpus.values() if row["language"] in SERVING_LANGUAGES)

    orig_curated = build_pages.CURATED_DIR
    orig_langs = build_pages.LANGS
    build_pages.CURATED_DIR = DATA_DIR / "curated"
    build_pages.LANGS = ("en", "vi")
    try:
        with redirect_stdout(io.StringIO()):
            expected = build_pages.sheet_pages() or []
            expected = list(expected) + build_pages.curated_pages()
    finally:
        build_pages.CURATED_DIR = orig_curated
        build_pages.LANGS = orig_langs
    return expected, en_vi_count


def check_pages_parity(pages_path: Path | None = None, rebuild: bool = False) -> dict[str, Any]:
    """Verify data/pages.json matches scripts/build_pages.py output and workbook EN+VI count."""
    if pages_path is None:
        configured = Path(load_settings().data_file)
        pages_path = configured if configured.is_absolute() else (REPO_ROOT / configured)

    expected_pages, en_vi_count = _expected_pages_from_workbook()
    if rebuild:
        pages_path.parent.mkdir(parents=True, exist_ok=True)
        pages_path.write_text(json.dumps(expected_pages, ensure_ascii=False, indent=2), encoding="utf-8")

    exists = pages_path.exists()
    actual_pages: list[dict[str, Any]] = []
    parse_error: str | None = None
    if exists:
        try:
            loaded = json.loads(pages_path.read_text(encoding="utf-8"))
            if isinstance(loaded, list):
                actual_pages = loaded
            else:
                parse_error = "pages.json does not contain a JSON list."
        except (OSError, ValueError) as exc:
            parse_error = str(exc)

    exact_match = exists and parse_error is None and actual_pages == expected_pages
    parity_ok = exact_match and len(actual_pages) == len(expected_pages) == en_vi_count
    return {
        "pages_path": str(pages_path),
        "exists": exists,
        "actual_count": len(actual_pages),
        "expected_count": len(expected_pages),
        "workbook_en_vi_count": en_vi_count,
        "exact_match": exact_match,
        "parity_ok": parity_ok,
        "parse_error": parse_error,
    }


def read_jsonl_cases(fixture_path: Path) -> list[dict[str, Any]]:
    with fixture_path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def validate_live_cases(cases: list[dict[str, Any]], suite_name: str) -> list[dict[str, Any]]:
    """Validate serving-language cases against evaluate_answers and ChatRequest constraints."""
    serving = [case for case in cases if case.get("language") in SERVING_LANGUAGES]
    if not serving:
        raise ValueError(f"No serving-language cases in suite '{suite_name}'")
    seen_ids: set[str] = set()
    for case in serving:
        qid = case.get("query_id")
        if not isinstance(qid, str) or not qid or qid in seen_ids:
            raise ValueError(f"Missing or duplicate query_id '{qid}' in suite '{suite_name}'")
        seen_ids.add(qid)
        question = case.get("question")
        if not isinstance(question, str) or not (
            MIN_CHAT_QUESTION_LEN <= len(question) <= MAX_CHAT_QUESTION_LEN
        ):
            raise ValueError(
                f"Question length out of ChatRequest bounds [{MIN_CHAT_QUESTION_LEN}, {MAX_CHAT_QUESTION_LEN}] "
                f"for {qid} in '{suite_name}'"
            )
        if case.get("expected_behavior") not in {"answer", "abstain", "clarify"}:
            raise ValueError(f"Invalid expected_behavior for {qid} in '{suite_name}'")
    return serving


def capture_jsonl_suite(
    url: str,
    model: str,
    suite_name: str,
    fixture_path: Path,
    client: httpx.Client | None = None,
) -> dict[str, Any]:
    """Capture answers for a JSONL suite without mutating validate.SUITES."""
    cases = validate_live_cases(read_jsonl_cases(fixture_path), suite_name)
    records: list[dict[str, Any]] = []
    owns_client = client is None
    http = client or httpx.Client(base_url=url, timeout=130, trust_env=False)
    try:
        status = http.get("/api/status")
        status.raise_for_status()
        server_status = status.json()
        for case in cases:
            for attempt in range(1, 4 if case.get("critical") else 2):
                record: dict[str, Any] = {
                    "case_id": case["query_id"],
                    "attempt": attempt,
                    "language": case["language"],
                    "critical": bool(case.get("critical")),
                    "expected_behavior": case["expected_behavior"],
                    "rubric": {
                        key: case.get(key)
                        for key in ("must_include", "must_avoid", "reference_answer")
                    },
                }
                start = time.monotonic()
                try:
                    response = http.post("/chat", json={"message": case["question"]})
                    response.raise_for_status()
                    body = response.json()
                    record.update(
                        answer=body["answer"],
                        sources=body["sources"],
                        actual_language=body["language"],
                        invalid_citations=evaluate_answers.extract_invalid_citations(
                            body["answer"], body["sources"]
                        ),
                    )
                except (httpx.HTTPError, ValueError, KeyError, TypeError) as error:
                    record["error"] = type(error).__name__
                record["duration_ms"] = round(1000 * (time.monotonic() - start))
                records.append(record)
    finally:
        if owns_client:
            http.close()

    return {
        "suite": suite_name,
        "model": model,
        "server_status": server_status,
        "corpus_sha256": sha256(WORKBOOK.read_bytes()).hexdigest(),
        "fixture_sha256": sha256(fixture_path.read_bytes()).hexdigest(),
        "records": records,
    }


def capture_suite(
    url: str,
    model: str,
    suite: str,
    cross_year_path: Path | None = None,
) -> dict[str, Any]:
    """Capture live responses for acceptance, holdout, or cross_year_live_audit."""
    if suite in {"acceptance", "holdout"}:
        cases = read_cases(suite)
        validate_live_cases(cases, suite)
        return evaluate_answers.capture(url, model, suite)
    if suite == "cross_year_live_audit":
        fixture_path = cross_year_path or CROSS_YEAR_AUDIT_PATH
        if not fixture_path.exists():
            raise FileNotFoundError(
                f"Audit fixture not found: {fixture_path}. Finalize Phase F cross_year_live_audit.jsonl first."
            )
        return capture_jsonl_suite(url, model, "cross_year_live_audit", fixture_path)
    raise ValueError(f"Unsupported suite: {suite}")


def resolve_suites(suite_arg: str, cross_year_path: Path | None = None) -> list[str]:
    audit_path = cross_year_path or CROSS_YEAR_AUDIT_PATH
    if suite_arg == "all":
        suites = ["acceptance"]
        if audit_path.exists():
            suites.append("cross_year_live_audit")
        return suites
    return [suite_arg]


def build_mock_transport(indexed_pages: int, provider: str = "mock") -> httpx.MockTransport:
    """Create a deterministic in-memory HTTP transport mimicking main.py endpoints."""

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET" and request.url.path == "/api/status":
            return httpx.Response(
                200,
                json={"provider": provider, "indexed_pages": indexed_pages},
            )
        if request.method == "POST" and request.url.path == "/chat":
            try:
                payload = json.loads(request.content.decode("utf-8"))
            except ValueError:
                return httpx.Response(422, json={"detail": "Invalid JSON body."})
            question = payload.get("message") or payload.get("question") or ""
            if not (MIN_CHAT_QUESTION_LEN <= len(question) <= MAX_CHAT_QUESTION_LEN):
                return httpx.Response(422, json={"detail": "Message length out of bounds."})
            lang = (
                "vi"
                if any(ch in VIETNAMESE_ONLY_LETTERS for ch in question.casefold())
                else "en"
            )
            return httpx.Response(
                200,
                json={
                    "answer": "Mocked dry-run response grounded in the VGU CSE knowledge base [1].",
                    "language": lang,
                    "sources": [
                        {
                            "title": "Mock VGU CSE Page",
                            "url": "https://vgu.edu.vn/en/study-programs/bachelor/cs",
                            "excerpt": "Mocked excerpt for offline Gate F self-test.",
                        }
                    ],
                },
            )
        return httpx.Response(404, json={"detail": "Not found"})

    return httpx.MockTransport(handler)


def run_dry_run_capture(
    suite: str,
    model: str = "dry-run-mock",
    provider: str = "mock",
    cross_year_path: Path | None = None,
    indexed_pages: int = 0,
) -> dict[str, Any]:
    """Execute capture_suite end-to-end against an in-memory httpx.MockTransport."""
    transport = build_mock_transport(indexed_pages=indexed_pages, provider=provider)
    real_client = httpx.Client

    def mock_client_factory(*args: Any, **kwargs: Any) -> httpx.Client:
        kwargs["transport"] = transport
        kwargs.setdefault("trust_env", False)
        return real_client(*args, **kwargs)

    with patch("httpx.Client", side_effect=mock_client_factory):
        return capture_suite("http://dry-run.local", model, suite, cross_year_path=cross_year_path)


def _find_free_port(host: str = "127.0.0.1") -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind((host, 0))
        return int(sock.getsockname()[1])


@contextmanager
def spawn_local_server(
    env: dict[str, str],
    host: str = "127.0.0.1",
    startup_timeout: float = 30.0,
):
    """Launch uvicorn main:app on an ephemeral local port and terminate cleanly on exit."""
    port = _find_free_port(host)
    url = f"http://{host}:{port}"
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "main:app", "--host", host, "--port", str(port)],
        cwd=str(REPO_ROOT),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        deadline = time.monotonic() + startup_timeout
        with httpx.Client(base_url=url, timeout=2.0, trust_env=False) as client:
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    stdout, stderr = proc.communicate(timeout=2)
                    raise RuntimeError(
                        f"uvicorn main:app exited early with code {proc.returncode}: {stderr or stdout}"
                    )
                try:
                    resp = client.get("/api/status")
                    if resp.status_code == 200:
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(0.25)
            else:
                raise TimeoutError(f"uvicorn main:app did not respond on {url}/api/status within {startup_timeout}s")
        yield url
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)
        if proc.stdout:
            proc.stdout.close()
        if proc.stderr:
            proc.stderr.close()


def resolve_capture_output_path(
    capture_output: str | None,
    suite: str,
    multi_suite: bool,
    timestamp: str,
) -> Path:
    default_name = f"live_eval_{suite}_{timestamp}.json"
    if not capture_output or capture_output == "AUTO":
        return REPORTS_DIR / default_name
    target = Path(capture_output)
    if target.exists() and target.is_dir():
        return target / default_name
    if str(capture_output).endswith(("/", "\\")):
        return target / default_name
    if multi_suite:
        return target.with_name(f"{target.stem}_{suite}{target.suffix or '.json'}")
    return target


def _summarize_capture_counts(report: dict[str, Any]) -> dict[str, Any]:
    records = report.get("records", [])
    return {
        "suite": report.get("suite"),
        "model": report.get("model"),
        "records": len(records),
        "errors": sum("error" in r for r in records),
        "invalid_citations": sum(len(r.get("invalid_citations", [])) for r in records),
        "corpus_sha256": report.get("corpus_sha256"),
        "fixture_sha256": report.get("fixture_sha256"),
        "grades_fabricated": False,
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Probe LLM reachability and pages.json parity, print launch instructions if offline, and exit 0.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Verify pages.json parity & suite loading and run offline capture against mocked HTTP transport.",
    )
    parser.add_argument(
        "--url",
        help="Use an already-running chatbot server URL instead of spawning uvicorn main:app.",
    )
    parser.add_argument(
        "--suite",
        choices=("acceptance", "cross_year_live_audit", "all", "holdout"),
        default="all",
        help="Evaluation suite to capture (default: all available live suites).",
    )
    parser.add_argument(
        "--model",
        help="Override the exact model label recorded in the capture JSON.",
    )
    parser.add_argument(
        "--capture-output",
        nargs="?",
        const="AUTO",
        default=None,
        help="Save capture JSON under data/eval/reports/live_eval_<suite>_<timestamp>.json or a custom path.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    detection = detect_llm()
    parity = check_pages_parity(rebuild=False)

    if args.check_only:
        payload = {
            "mode": "check_only",
            "llm": {
                k: v for k, v in detection.items() if k != "subprocess_env"
            },
            "pages_parity": parity,
            "cross_year_live_audit_exists": CROSS_YEAR_AUDIT_PATH.exists(),
            "gate_f_note": (
                "Gate F captures (acceptance / cross_year_live_audit) do not satisfy check_release.py answer_gate(), "
                "which requires suite=='holdout' and independent human grades."
            ),
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    suites = resolve_suites(args.suite)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    if args.dry_run:
        summaries = []
        saved_paths: list[str] = []
        for suite in suites:
            report = run_dry_run_capture(
                suite=suite,
                model=args.model or detection["model"] or "dry-run-mock",
                provider=detection["provider"] or "mock",
                indexed_pages=parity["actual_count"] or parity["expected_count"],
            )
            summaries.append(_summarize_capture_counts(report))
            if args.capture_output is not None:
                out_path = resolve_capture_output_path(
                    args.capture_output, suite, len(suites) > 1, timestamp
                )
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_text(
                    json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
                saved_paths.append(str(out_path))
        output = {
            "mode": "dry_run",
            "llm_available": detection["available"],
            "llm_reason": detection["reason"],
            "pages_parity": parity,
            "captures": summaries,
            "saved_paths": saved_paths,
            "cross_year_live_audit_exists": CROSS_YEAR_AUDIT_PATH.exists(),
            "gate_f_note": (
                "Dry-run used mocked HTTP transport without fabricating LLM grades. "
                "Gate G release requires suite=='holdout' and independent human grades."
            ),
        }
        print(json.dumps(output, ensure_ascii=False, indent=2))
        return 0 if parity["parity_ok"] else 1

    if not args.url and not detection["available"]:
        print(f"Gate F live capture blocked: {detection['reason']}", file=sys.stderr)
        print("Launch instructions:", file=sys.stderr)
        for cmd in detection["launch_instructions"]:
            print(f"  {cmd}", file=sys.stderr)
        return 1

    if not args.url:
        parity = check_pages_parity(rebuild=True)
    if not parity["parity_ok"]:
        print(
            f"data/pages.json parity check failed: {json.dumps(parity, ensure_ascii=False)}",
            file=sys.stderr,
        )
        return 1

    resolved_model = args.model or detection["model"] or "unknown-configured-model"
    capture_target = args.capture_output if args.capture_output is not None else "AUTO"
    saved_summaries: list[dict[str, Any]] = []

    if args.url:
        for suite in suites:
            report = capture_suite(args.url, resolved_model, suite)
            out_path = resolve_capture_output_path(capture_target, suite, len(suites) > 1, timestamp)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            summary = _summarize_capture_counts(report)
            summary["output_path"] = str(out_path)
            saved_summaries.append(summary)
    else:
        with spawn_local_server(detection["subprocess_env"]) as local_url:
            for suite in suites:
                report = capture_suite(local_url, resolved_model, suite)
                out_path = resolve_capture_output_path(capture_target, suite, len(suites) > 1, timestamp)
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                summary = _summarize_capture_counts(report)
                summary["output_path"] = str(out_path)
                saved_summaries.append(summary)

    print(
        json.dumps(
            {
                "mode": "live",
                "provider": detection["provider"],
                "model": resolved_model,
                "pages_parity": parity,
                "captures": saved_summaries,
                "gate_f_note": (
                    "Capture complete without grades. Have an independent reviewer grade outputs and run "
                    "evaluate_answers.py --capture <file> --grades <grades>. Gate G release requires suite=='holdout'."
                ),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
