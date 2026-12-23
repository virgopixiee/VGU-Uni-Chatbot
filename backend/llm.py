import httpx

from backend.config import Settings
from backend.search import SearchResult
from backend.year1 import StudyResult


GEMINI_TIMEOUT_SECONDS = 25


def _gemini_api_error_message(status: int, message: str) -> str:
    if status == 503:
        return (
            "Gemini is temporarily busy (503). Wait a minute and try again. "
            "Your indexed pages are still saved; you do not need to refresh them."
        )
    if status == 429:
        return (
            "Gemini API rate limit or quota reached (429). Wait and retry, or "
            "check your API quota and billing in Google AI Studio."
        )
    return f"Gemini API request failed ({status}): {message}"


NO_INFO_MESSAGES = {
    "en": "I don't have information on that yet. Try rephrasing your question, or check vgu.edu.vn.",
    "vi": "Mình chưa có thông tin về nội dung này. Bạn thử hỏi lại theo cách khác hoặc xem thêm trên vgu.edu.vn nhé.",
}


def answer_question(
    question: str,
    sources: list[SearchResult],
    settings: Settings,
    language: str | None = None,
    history: list[tuple[str, str]] | None = None,
) -> str:
    if not sources and not history:
        return NO_INFO_MESSAGES.get(language or "en", NO_INFO_MESSAGES["en"])

    study = bool(sources) and all(isinstance(hit, StudyResult) for hit in sources)
    if study and len({hit.topic for hit in sources}) == 1:
        # One topic is already written for students. Keep examples separate
        # from the regulation and avoid a second, potentially lossy rewrite.
        return " ".join(
            f"{hit.excerpt} [{rank}]" if hit.page.url else hit.excerpt
            for rank, hit in enumerate(sources, 1)
        )

    evidence = "\n\n".join(
        f"[{index}] {source.page.title}\n"
        + (f"URL: {source.page.url}\n" if source.page.url and not study else "")
        + f"Page text: {source.excerpt}"
        for index, source in enumerate(sources, start=1)
    )
    language_rule = {"vi": "Answer in Vietnamese.", "en": "Answer in English."}.get(
        language or "", ""
    )
    conversation = ""
    if history:
        role_names = {"user": "Student", "assistant": "Assistant"}
        lines = "\n".join(f"{role_names.get(role, 'Student')}: {text}" for role, text in history)
        conversation = (
            "Conversation so far (use it to understand follow-up questions, and to answer "
            "questions about the conversation itself, such as the student's earlier questions. "
            "Take school facts only from the school information below):\n"
            f"{lines}\n\n"
        )
    prompt = (
        "You are the VGU Computer Science (CSE) student assistant. Reply in a "
        "friendly, natural, conversational tone, like a helpful senior student. "
        "Start with the answer itself. Never open with phrases like \"Based on "
        "the provided excerpts\" or \"According to the information\", and never "
        "mention excerpts, sources or provided text in your wording. Use only the "
        "facts in the school information below, not outside knowledge. If it does "
        "not cover the question, say so briefly and naturally (for example, that "
        "you don't have that detail yet) and suggest checking vgu.edu.vn or asking "
        "the university. Keep answers short unless the student asks for detail. "
        "Reply in the same language the student wrote in. For requests to list "
        "items, include every item present in the information. Use bullet points "
        "only when they help. After each factual claim, add the matching source "
        "number, like [1]. "
        f"{language_rule}\n\n"
        f"{conversation}"
        f"School information:\n{evidence}\n\n"
        f"Question: {question}"
    )

    if study:
        prompt = (
            f"{language_rule} Compare the requested courses at VGU in one sentence per course. "
            "Start with practical skills. Use only the facts below. Keep class examples conditional "
            "and preserve placement and cohort limits. Use history only for context. "
            "Cite facts with [1], [2] etc. No greeting, URLs or sign-off.\n"
            f"{conversation}Facts:\n{evidence}\nQuestion: {question}"
        )

    if settings.provider == "ollama":
        response = httpx.post(
            f"{settings.ollama_url}/api/chat",
            json={
                "model": settings.ollama_model,
                "messages": [{"role": "user", "content": prompt}],
                "stream": False,
                "keep_alive": "30m",
            },
            timeout=120.0,
        )
        response.raise_for_status()
        data = response.json()
        content = data.get("message", {}).get("content")
        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("Ollama returned an empty answer.")
        return content.strip()

    if not settings.gemini_api_key:
        raise RuntimeError(
            "Gemini is selected, but GEMINI_API_KEY is not set in the environment."
        )
    try:
        from google import genai
    except ImportError as exc:
        raise RuntimeError(
            "The Gemini SDK is not installed. Install it with "
            "'python -m pip install -r requirements-gemini.txt'."
        ) from exc

    from google.genai import types

    client = genai.Client(
        api_key=settings.gemini_api_key,
        http_options=types.HttpOptions(timeout=GEMINI_TIMEOUT_SECONDS * 1000),
    )
    try:
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
        )
    except genai.errors.APIError as exc:
        message = _gemini_api_error_message(exc.code, exc.message)
        raise RuntimeError(message) from exc
    except httpx.TimeoutException as exc:
        raise RuntimeError(
            f"Gemini did not answer within {GEMINI_TIMEOUT_SECONDS} seconds. "
            "Check your network or try a different GEMINI_MODEL, then ask again."
        ) from exc
    if not response.text:
        raise RuntimeError("Gemini returned an empty answer.")
    return response.text.strip()
