import json
import logging
import re
import threading
import unicodedata
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from backend.year1 import load_guide, study_sources
from backend.config import load_settings
from backend.pages import Page, deserialize_pages
from backend.llm import answer_question
from backend.search import SearchResult, search_pages
from dotenv import load_dotenv
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
settings = load_settings()
app = FastAPI(title="School Website Information Chatbot")
year1_guides = {}
pages: list[Page] = []
pages_by_lang: dict[str, list[Page]] = {"en": [], "vi": []}
data_path = Path(settings.data_file)
web_root = Path(__file__).parent / "static"


class ChatTurn(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str | None = Field(default=None, min_length=2, max_length=1000)
    question: str | None = Field(default=None, min_length=2, max_length=1000)  # old name
    session_id: str | None = Field(default=None, max_length=64)
    history: list[ChatTurn] | None = None


def load_saved_pages() -> list[Page]:
    if not data_path.exists():
        return []
    try:
        raw = json.loads(data_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        logger.exception("Could not read the saved page index.")
        raise RuntimeError(f"Could not read saved page index: {exc}") from exc
    if not isinstance(raw, list):
        raise RuntimeError("Saved page index must contain a JSON list.")
    return deserialize_pages(raw)


@app.on_event("startup")
def load_index() -> None:
    global pages, pages_by_lang, year1_guides
    pages = load_saved_pages()
    year1_guides = load_guide(data_path.with_name("year1.json"), pages)
    # rows without a language tag (curated text files) are searched in both
    pages_by_lang = {
        lang: [page for page in pages if page.lang in (lang, "")] for lang in ("en", "vi")
    }


def _warm_up_model() -> None:
    """Load the model into memory once at startup so the first question is fast."""
    try:
        httpx.post(
            f"{settings.ollama_url}/api/chat",
            json={
                "model": settings.ollama_model,
                "messages": [{"role": "user", "content": "hi"}],
                "stream": False,
                "keep_alive": "30m",
                "options": {"num_predict": 1},
            },
            timeout=300.0,
        )
        logger.info("Model warmed up.")
    except httpx.HTTPError as exc:
        logger.warning("Could not warm up the model: %s", exc)


@app.on_event("startup")
def start_warm_up() -> None:
    if settings.provider == "ollama":
        threading.Thread(target=_warm_up_model, daemon=True).start()


@app.get("/")
def home() -> FileResponse:
    return FileResponse(web_root / "index.html")


@app.get("/api/status")
def status() -> dict[str, str | int]:
    return {
        "provider": settings.provider,
        "indexed_pages": len(pages),
    }


VIETNAMESE_ONLY_LETTERS = set(
    "ăâđêôơưĩũạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ"
)
VIETNAMESE_HINT_WORDS = {
    "la", "bao", "nhieu", "khong", "cua", "toi", "minh", "gio",
    "hoc", "phi", "nao", "sao", "dang", "ky", "may",
}


def _plain_words(text: str) -> set[str]:
    folded = unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
    folded = "".join(ch for ch in folded if not unicodedata.combining(ch))
    return set(re.findall(r"[^\W_]+", folded))


def _has_vietnamese_letters(text: str) -> bool:
    return any(ch in VIETNAMESE_ONLY_LETTERS for ch in text.casefold())


def clean_history(history) -> list[tuple[str, str]]:
    # Keep the last 6 messages, drop the sources list we appended, cap their length.
    turns = []
    for item in (history or [])[-6:]:
        role = getattr(item, "role", "")
        content = getattr(item, "content", "")
        if role not in ("user", "assistant") or not isinstance(content, str):
            continue
        content = re.split(r"\n\n\*\*(?:Sources|Nguồn):\*\*", content)[0].strip()[:600]
        if content:
            turns.append((role, content))
    return turns


def find_sources(
    question: str, previous_questions: list[str] | None = None
) -> tuple[str, list[SearchResult]]:
    """Return (language, sources). Earlier questions help with follow-ups."""
    study = study_sources(question, year1_guides, previous_questions)
    if study:
        return study
    context = " ".join(previous_questions or [])
    forced = "vi" if _has_vietnamese_letters(question) else None
    best_lang, best = None, []
    for lang in [forced] if forced else ["en", "vi"]:
        hits = search_pages(question, pages_by_lang[lang], limit=6)
        if hits and (not best or hits[0].score > best[0].score):
            best_lang, best = lang, hits
    if best_lang is None:  # nothing matched on its own: use the conversation to guess the language
        vietnamese = (
            forced
            or _has_vietnamese_letters(context)
            or len(_plain_words(question) & VIETNAMESE_HINT_WORDS) >= 2
        )
        best_lang = "vi" if vietnamese else "en"
    if context:  # a follow-up like "and how do I apply?" needs the earlier topic
        with_context = search_pages(context + " " + question, pages_by_lang[best_lang], limit=6)
        merged = list(best[:4])
        seen = {result.page for result in merged}
        for result in with_context:
            if len(merged) >= 6:
                break
            if result.page not in seen:
                merged.append(result)
                seen.add(result.page)
        best = merged
    return best_lang, best


def attach_sources(answer: str, sources: list[SearchResult], language: str) -> str:
    # Remove [1]-style markers and add a short list of the sources that were cited.
    marker = r"\[\d+(?:\s*,\s*\d+)*\]"
    cited = {
        int(number)
        for group in re.findall(marker, answer)
        for number in re.findall(r"\d+", group)
    }
    clean = re.sub(r"\s*" + marker, "", answer).strip()
    urls = []
    for number in sorted(cited):
        if 1 <= number <= len(sources):
            url = sources[number - 1].page.url
            if url and url not in urls:
                urls.append(url)
    if not urls:
        return clean
    label = "Nguồn" if language == "vi" else "Sources"
    return clean + f"\n\n**{label}:**\n" + "\n".join(f"- {url}" for url in urls)


@app.post("/chat")
def chat(request: ChatRequest) -> dict[str, object]:
    text = request.message or request.question
    if not text:
        raise HTTPException(status_code=422, detail="Send your question in the 'message' field.")
    if not pages:
        raise HTTPException(
            status_code=409,
            detail="No knowledge base is loaded yet. Run scripts/build_pages.py first.",
        )
    turns = clean_history(request.history)
    previous_questions = [content for role, content in turns if role == "user"][-2:]
    language, sources = find_sources(text, previous_questions)
    try:
        answer = answer_question(text, sources, settings, language, turns)
    except (httpx.HTTPError, RuntimeError, ValueError) as exc:
        logger.exception("The configured language model could not answer.")
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {
        "answer": attach_sources(answer, sources, language),
        "language": language,
        "sources": [
            {
                "title": source.page.title,
                "url": source.page.url,
                "excerpt": source.excerpt,
            }
            for source in sources
        ],
    }
