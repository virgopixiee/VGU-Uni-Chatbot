"""Short bilingual evidence for Foundation Year learning questions."""
import json
import re
from dataclasses import dataclass
from pathlib import Path

from backend.pages import Page
from backend.search import SearchResult, _fold


@dataclass(frozen=True)
class StudyResult(SearchResult):
    """A topic-matched Year 1 explanation, optionally without a public URL."""
    topic: str


def normalized(text):
    return " ".join(re.findall(r"[^\W_]+", _fold(text)))


def load_guide(path: Path, pages: list[Page]):
    # Keep alternative indexes and projections without FY evidence isolated.
    if not path.is_file():
        return {}
    guide = json.loads(path.read_text(encoding="utf-8"))
    active = {page.lang for page in pages if page.url == guide["regulation"]
              and "60SCI025" in page.text and "60SCI026" in page.text}
    for topic in guide["topics"].values():
        topic["terms"] = {normalized(s) for s in [*topic["titles"].values(), *topic["aliases"]]}
    return {lang: guide for lang in active}


YEAR = r"\b(first year|year (?:one|1)|foundation year|fy|nam (?:nhat|1|dau|dai cuong|nen tang|du bi))\b"
VI = r"\b(hoc|mon|nam nhat|gi|the nao|noi dung|tieng|lap trinh|kham pha|toan ung dung|du an|quan tri|cong nghe)\b"
OTHER = (r"\b(official|document|documentation|public|moodle|policy|after|later|chinh thuc|"
         r"cong khai|sau khi|exams?|test|textbook|credits?|fees?|tuition|scholarships?|"
         r"cost|admission|exempt\w*|skip|"
         r"mandatory|required|compulsory|optional|prerequisites?|deadline|schedule|grade|waiver|"
         r"eligibility|ielts|gpa|ects|passed|retake|hours|names|list|second year|year [234]|"
         r"thi|mien|tin chi|hoc phi|hoc bong|chi phi|hoc lai|dau vao|bat buoc|tu chon|dieu kien|"
         r"lich|giao trinh|diem|ten mon|liet ke|nam (?:hai|ba|tu|[234]))\b")


def study_sources(question, guides):
    q = normalized(question)
    if not guides or re.search(OTHER, q) or "c++" in question.casefold():
        return None
    lang = "vi" if re.search(VI, q) or _fold(question) != question.casefold() else "en"
    guide = guides.get(lang)
    if not guide:
        return None
    matches = []
    for key, item in guide["topics"].items():
        terms = [term for term in item["terms"] if f" {term} " in f" {q} "]
        if terms:
            matches.append((key, max(terms, key=len)))
    learning = re.search(
        r"\b(learn|study|teach|taught|cover|covers|topics|content|skills|compare|difference|"
        r"hoc|day|noi dung|lam gi|la gi|khac nhau|so sanh)\b", q
    )
    if not matches:
        overview = re.search(
            r"\b(what (?:will|do|can|would) (?:i|we|students|you) (?:learn|study)|"
            r"what is the first year like|what (?:will be |is )?(?:taught|covered)|what (?:subjects|topics|skills)|"
            r"hoc (?:nhung |cac |mon |duoc |kien thuc )*gi|"
            r"nhung mon nao|noi dung nam (?:nhat|dai cuong))\b", q)
        if not re.search(YEAR, q) or not overview:
            return None
        keys = ["overview"]
    else:
        if not learning and q not in {term for _, term in matches}:
            return None
        keys = [key for key, _ in matches]
        if "languages" in keys and not (re.search(r"\b(learn in|topics|hoc gi|hoc nhung gi|noi dung)\b", q)
                                       or q in {"english german", "german 1"}):
            return None
    if len(keys) > 3:
        return None
    results = []
    for key in keys:
        topic = guide["topics"][key]
        title = topic["titles"][lang]
        if topic["pages"]:
            page = Page(guide["regulation"] + "#page=" + str(topic["pages"][0]),
                        title, topic[lang], lang)
            results.append(StudyResult(page, 1.0, page.text, key))
        example = topic.get("examples", topic if not topic["pages"] else None)
        if example:
            label = "Class examples" if lang == "en" else "Ví dụ từ lớp học"
            page = Page("", f"{title} — {label}", example[lang], lang)
            results.append(StudyResult(page, 1.0, page.text, key))
    return lang, results
