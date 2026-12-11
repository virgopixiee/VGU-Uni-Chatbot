import json
import logging
import re
import threading
import unicodedata
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from backend.config import load_settings
from backend.pages import Page, deserialize_pages
from backend.faq import direct_answer, confident_match, normalized, paraphrase_answer
from backend.llm import answer_question, NO_INFO_MESSAGES
from backend.search import SearchResult, search_pages
from dotenv import load_dotenv
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
settings = load_settings()
app = FastAPI(title="School Website Information Chatbot")
pages: list[Page] = []
pages_by_lang: dict[str, list[Page]] = {"en": [], "vi": []}
data_path = Path(settings.data_file)
web_root = Path(__file__).parent / "static"


app.mount("/static", StaticFiles(directory=web_root), name="static")


class ChatRequest(BaseModel):
    message: str | None = Field(default=None, min_length=2, max_length=1000)
    question: str | None = Field(default=None, min_length=2, max_length=1000)  # old name
    session_id: str | None = Field(default=None, max_length=64)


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
    global pages, pages_by_lang
    pages = load_saved_pages()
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


def find_sources(question: str) -> tuple[str, list[SearchResult]]:
    """Return (language, sources), searching only the question's language."""
    forced = "vi" if any(ch in VIETNAMESE_ONLY_LETTERS for ch in question.casefold()) else None
    best_lang, best = None, []
    for lang in [forced] if forced else ["en", "vi"]:
        hits = search_pages(question, pages_by_lang[lang], limit=6)
        if hits and (not best or hits[0].score > best[0].score):
            best_lang, best = lang, hits
    if forced is None and len(_plain_words(question) & VIETNAMESE_HINT_WORDS) >= 2:
        return "vi", search_pages(question, pages_by_lang["vi"], limit=6)
    if best_lang is None:  # nothing matched: only guess the language of the reply
        vietnamese = forced or len(_plain_words(question) & VIETNAMESE_HINT_WORDS) >= 2
        best_lang = "vi" if vietnamese else "en"
    return best_lang, best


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
    language, sources = find_sources(text)
    choices = []
    vi = language == "vi"
    query = normalized(text)
    direct = direct_answer(text, pages_by_lang[language])
    if direct:
        answer, sources = direct.page.text, [direct]
    elif re.fullmatch(r"(diem chuan( nganh)? cse|cse (admission )?cutoff)( score)?", query):
        answer = ("Bạn muốn xem điểm chuẩn CSE năm nào và theo phương thức nào (THPT hay TestAS)?"
                  if vi else "Which admission year and route do you mean (THPT or TestAS)?")
        sources = []
    elif match := paraphrase_answer(text, pages_by_lang[language]):
        answer, sources = match.page.text, [match]
    elif confident_match(text, sources):
        sources = sources[:1]
        answer = sources[0].page.text
    else:
        # Generic question words alone are insufficient evidence of a VGU topic.
        meaningful = _plain_words(text) - set("ai la thi gi cua co toi minh cho o va the a is what who are in of do does how much can i me at to my about for on".split())
        sources = [s for s in sources if meaningful & _plain_words(s.page.title)]
        if not sources:
            answer = NO_INFO_MESSAGES[language]
        else:
            answer = ""
            if settings.provider != "faq":
                try:
                    answer = answer_question(text, sources, settings, language)
                except (httpx.HTTPError, RuntimeError, ValueError):
                    logger.warning("Model unavailable; offering related workbook questions.")
            if not answer:
                choices = [s.page.title for s in sources[:2] if s.page.group]
                prompt = ("Bạn muốn hỏi về nội dung nào?" if vi else "Which of these topics did you mean?")
                answer = prompt if choices else NO_INFO_MESSAGES[language]
                if choices:
                    answer += "\n\n" + "\n".join("• " + title for title in choices)
                sources = []
    return {
        "answer": answer,
        "suggestions": choices,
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
