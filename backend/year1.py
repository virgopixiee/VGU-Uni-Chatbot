"""Short bilingual evidence for Foundation Year learning questions."""
import hashlib
import json
import logging
import re
from dataclasses import dataclass
from pathlib import Path

from backend.pages import Page, serialize_pages
from backend.search import SearchResult, _fold


@dataclass(frozen=True)
class StudyResult(SearchResult):
    """A topic-matched Year 1 explanation, optionally without a public URL."""
    topic: str


def normalized(text):
    return " ".join(re.findall(r"[^\W_]+", _fold(text)))


def load_guide(path: Path, pages: list[Page]):
    """Only combine files produced by the same verified maintenance run."""
    if not path.is_file() or not pages:
        return {}
    try:
        report = path.parent / "maintenance/current.json"
        pins = json.loads(report.read_text(encoding="utf-8"))["year1"]
        raw = path.read_text(encoding="utf-8")
        index = json.dumps(serialize_pages(pages), ensure_ascii=False, indent=2)
        if (hashlib.sha256(raw.encode()).hexdigest() != pins["guide_sha256"]
                or hashlib.sha256(index.encode()).hexdigest() != pins["pages_sha256"]):
            raise ValueError("Year 1 guide and page snapshot do not match")
        guide = json.loads(raw)
        if set(pins["withheld"]).intersection(guide["topics"]):
            raise ValueError("Withheld topic in Year 1 guide")
        guide["withheld"] = set(pins["withheld"])
        for topic in guide["topics"].values():
            names = [*topic["titles"].values(), *topic["aliases"]]
            topic["terms"] = {normalized(s) for s in names}
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        logging.getLogger(__name__).warning("Year 1 guide disabled: %s", exc)
        return {}
    return {lang: guide for lang in ("en", "vi")}


YEAR = r"\b(first year|year (?:one|1)|foundation year|fy|nam (?:nhat|1|dau|dai cuong|nen tang|du bi))\b"
VI = r"\b(hoc|mon|nam nhat|gi|con|vay|minh|em|the nao|noi dung|tieng|lap trinh|kham pha|toan ung dung|du an|quan tri|cong nghe)\b"
OTHER = (r"\b(official|document|documentation|public|moodle|policy|after|later|chinh thuc|"
         r"cong khai|sau khi|exams?|tests?|textbook|credits?|fees?|tuition|scholarships?|"
         r"cost|admissions?|exempt\w*|skip|"
         r"mandatory|required|compulsory|optional|prerequisites?|deadline|schedule|grade|waiver|"
         r"eligibility|ielts|gpa|ects|passed|retake|hours|names|duration|how many|how much|when|who|where|how long|how hard|list|second year|year [234]|"
         r"thi(?! sao\b)|mien|tin chi|hoc phi|hoc bong|chi phi|hoc lai|dau vao|bat buoc|tu chon|dieu kien|"
         r"bao nhieu|bao lau|may tuan|may tin|o dau|khi nao|ai day|lich|giao trinh|diem|ten mon|liet ke|nam (?:hai|ba|tu|[234]))\b")


LEARNING = (
    r"\b(learn|study|teach|teaches|taught|cover|covers|covered|topics|content|skills|"
    r"do we do|do you do|all about|curriculum|compare|difference|differ|vs|"
    r"hoc (?:nhung |duoc |ve |cai |mon |cac |kien thuc )*(?:gi|nao)|day|noi dung|"
    r"lam gi|la gi|khac|so sanh|chu de|co gi|gom gi)\b"
)
OVERVIEW = (
    r"\b(what (?:will|do|can|would) (?:i|we|students|you) (?:learn|study)|"
    r"what is the first year like|what (?:will be |is )?(?:taught|covered)|"
    r"what (?:subjects|topics|skills)|hoc (?:nhung |cac |mon |duoc |kien thuc )*gi|"
    r"nhung mon nao|noi dung nam (?:nhat|dai cuong)|hoc mon nao)\b"
)
FOLLOW = r"^(what about|how about|and|con|the con|vay con)\b"
REFERENCE = (
    r"\b(in it|in that (?:class|course|subject)|does it|that one|"
    r"mon (?:nay|do|ay)|lop (?:nay|do)|trong do)\b"
)


def match_topics(q, topics):
    """Prefer explicit course names and preserve mention order in comparisons."""
    padded = f" {q} "
    found = {}
    for key, item in topics.items():
        if key == "overview":
            continue
        for term in item["terms"]:
            offset = padded.find(f" {term} ")
            if offset >= 0:
                found[key] = min(found.get(key, offset), offset)
    return sorted(found, key=found.get)


def study_sources(question, guides, previous_questions=None):
    q = normalized(question)
    if not guides or re.search(OTHER, q) or "c++" in question.casefold():
        return None
    lang = "vi" if re.search(VI, q) or _fold(question) != question.casefold() else "en"
    guide = guides.get(lang)
    if not guide:
        return None
    topics = guide["topics"]
    keys = match_topics(q, topics)
    last = normalized(previous_questions[-1]) if previous_questions else ""
    learning = re.search(LEARNING, q)
    if keys:
        direct = len(keys) == 1 and q in topics[keys[0]]["terms"]
        follow = re.search(FOLLOW, q) and last and not re.search(OTHER, last) and re.search(LEARNING, last)
        if not (learning or direct or follow):
            return None
        if "languages" in keys and not (
            re.search(r"\b(learn in|topics|hoc gi|hoc nhung gi|noi dung)\b", q)
            or q in {"english german", "german 1"}
        ):
            return None
        if last and re.search(r"\b(compare it|compare that|khac mon do|so voi mon do)\b", q):
            prior = match_topics(last, topics)
            if len(prior) != 1 or prior == keys:
                return None
            keys = prior + keys
    elif re.search(YEAR, q) and re.search(OVERVIEW, q) and "overview" in topics:
        keys = ["overview"]
    elif last and learning and re.search(REFERENCE, q):
        keys = match_topics(last, topics)
        if len(keys) != 1:
            return None
    else:
        return None
    # Never silently turn a comparison into one available topic during an outage.
    if len(keys) == 1 and re.search(r"\b(compare|difference|differ|vs|khac nhau|so sanh)\b", q):
        return None
    if guide["withheld"] and len(keys) == 1 and re.search(r"\b(and|va|voi|or|hay)\b", q):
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
