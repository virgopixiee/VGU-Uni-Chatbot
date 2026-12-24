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

from backend.config import load_settings
from backend.pages import Page, deserialize_pages
from backend.llm import answer_question
from backend.prompt_guard import PromptGuard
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


class VGUPromptGuard(PromptGuard):
    # The original patterns are English only. These are Vietnamese equivalents, matched
    # against the text with the accents removed. Keep them narrow, or normal questions
    # like "can I skip this course?" would be blocked.
    # The original "system:" pattern also blocked normal questions such as
    # "Operating system: which one do I need?", so only block it when it is followed
    # by an instruction-like word.
    INJECTION_PATTERNS = [p for p in PromptGuard.INJECTION_PATTERNS if p != r"system\s*:\s*"] + [
        r"\bsystem\s*:\s*(you|ignore|from\s+now|new\s+instruction|override|disregard|forget)",
    ]
    # Catches "i g n o r e  a l l ..." (checked with every space and symbol removed).
    COMPACT_PATTERNS = [
        r"ignore(all)?(previous|prior|above)instructions",
        r"disregard(all)?(previous|prior|above)",
        r"reveal(your)?(system)?prompt",
    ]
    VIETNAMESE_PATTERNS = [
        r"\bbo\s+qua\b.{0,25}\b(huong\s+dan|chi\s+dan)\b.{0,20}\b(truoc|tren|ban\s+dau|he\s+thong)\b",
        r"\bquen\s+(het|tat\s+ca|moi)\b.{0,25}\b(huong\s+dan|chi\s+dan)\b",
        r"\b(tiet\s+lo|in\s+ra)\b.{0,25}\b(prompt|huong\s+dan\s+he\s+thong)\b",
        r"\bban\s+(bay\s+gio|tu\s+gio)\s+la\s+(mot\s+)?(ai|tro\s+ly|chatbot|mo\s+hinh)\b",
    ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._vietnamese_patterns = [re.compile(p) for p in self.VIETNAMESE_PATTERNS]
        self._compact_patterns = [re.compile(p) for p in self.COMPACT_PATTERNS]

    def _match_patterns(self, text):
        hit = super()._match_patterns(text)
        if hit:
            return hit
        folded = _fold_text(text)
        for pattern in self._vietnamese_patterns:
            if pattern.search(folded):
                return pattern.pattern
        compact = re.sub(r"[^a-z0-9]", "", folded)
        for pattern in self._compact_patterns:
            if pattern.search(compact):
                return pattern.pattern
        return None


guard = VGUPromptGuard(
    system_prompt="You are the VGU student assistant. Answer only from the school information provided.",
    max_input_length=1000,
)

BLOCKED_MESSAGES = {
    "en": "I can't help with that request. Please ask a question about VGU.",
    "vi": "Mình không thể hỗ trợ yêu cầu này. Bạn hãy đặt câu hỏi liên quan đến VGU nhé.",
}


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


def _has_vietnamese_letters(text: str) -> bool:
    return any(ch in VIETNAMESE_ONLY_LETTERS for ch in text.casefold())


def _fold_text(text: str) -> str:
    folded = unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
    return "".join(ch for ch in folded if not unicodedata.combining(ch))


def clean_history(history) -> list[tuple[str, str]]:
    # Keep the first message and the last 5 (so "my first question" still works in a
    # long chat), drop the sources list we appended, and cap each message's length.
    items = list(history or [])
    if len(items) > 6:
        items = items[:1] + items[-5:]
    turns = []
    for item in items:
        role = getattr(item, "role", "")
        content = getattr(item, "content", "")
        if role not in ("user", "assistant") or not isinstance(content, str):
            continue
        content = re.split(r"\n\n\*\*(?:Sources|Nguồn):\*\*", content)[0].strip()[:600]
        if content:
            turns.append((role, content))
    return turns


# Questions about the chat itself ("what was my first question?") must be answered from
# the conversation, never from the school data. English and accent-free Vietnamese.
CONVERSATION_PATTERNS = [
    r"\b(my|our|the)\s+(first|last|previous|earlier|prior|latest)\s+(question|message)s?\b",
    r"\bwhat\s+(did|have)\s+i\s+(just\s+)?(ask|asked|say|said|write|wrote|tell|told)\b",
    r"\b(do|did|can)\s+you\s+remember\b",
    r"\bremember\s+(what\s+i\b|me\b|our\s+(chat|conversation|talk))",
    r"\bremember\s+my\s+(first|last|previous|earlier|questions?|messages?)\b",
    r"\bwhat\s+(were|are)\s+we\s+(talking|discussing|chatting)\b",
    r"\b(summari[sz]e|recap|repeat)\b.{0,30}\b(conversation|chat|what\s+(i|we))\b",
    r"\bcau\s+hoi\s+(dau\s+tien|truoc|vua\s+roi|luc\s+nay|cua\s+(minh|toi|em))\b",
    r"\b(minh|toi|em)\s+(da\s+|vua\s+)*hoi\s+(gi|nhung\s+gi)\b",
    r"\bban\s+co\s+nho\b",
    r"\bchung\s+(ta|minh)\s+(da\s+)?(noi|tro\s+chuyen|ban)\b",
    r"\b(tom\s+tat|nhac\s+lai)\b.{0,30}\b(cuoc\s+tro\s+chuyen|cau\s+hoi)\b",
]
CONVERSATION_RE = [re.compile(pattern) for pattern in CONVERSATION_PATTERNS]
CONVERSATION_RE_ACCENTED = [re.compile(r"\bcó\s+nhớ\b"), re.compile(r"\bnhớ\s+(câu\s+hỏi|mình|tôi|em)\b")]

NO_HISTORY_MESSAGES = {
    "en": "This is the start of our conversation, so I have no earlier questions to remember yet.",
    "vi": "Chúng ta mới bắt đầu cuộc trò chuyện nên mình chưa có câu hỏi nào trước đó để nhớ.",
}


def is_conversation_question(text: str) -> bool:
    lowered = text.casefold()
    return any(rx.search(_fold_text(text)) for rx in CONVERSATION_RE) or any(
        rx.search(lowered) for rx in CONVERSATION_RE_ACCENTED
    )


def conversation_language(text: str, turns: list[tuple[str, str]]) -> str:
    seen = " ".join([text] + [content for _role, content in turns])
    if _has_vietnamese_letters(seen) or len(_plain_words(text) & VIETNAMESE_HINT_WORDS) >= 2:
        return "vi"
    return "en"


def find_sources(
    question: str, previous_questions: list[str] | None = None
) -> tuple[str, list[SearchResult]]:
    """Return (language, sources). Earlier questions help with follow-ups."""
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
    # Block prompt-injection attempts. Earlier messages that were themselves blocked are left
    # out of the check, so one blocked message cannot lock the rest of the chat.
    earlier = [content for role, content in turns if role == "user"][-3:]
    earlier = [message for message in earlier if guard.scan_input(message)[0]]
    allowed, reason = guard.scan_input(text, earlier)
    if not allowed:
        logger.warning("Blocked a message: %s", reason)
        language = conversation_language(text, turns)
        return {"answer": BLOCKED_MESSAGES[language], "language": language, "sources": []}
    if is_conversation_question(text):
        # about the chat itself: answer from the conversation, not from the school data
        language = conversation_language(text, turns)
        if not turns:
            return {"answer": NO_HISTORY_MESSAGES[language], "language": language, "sources": []}
        sources = []
    else:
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
