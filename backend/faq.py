"""Conservative direct answers from the versioned workbook."""
import re
from collections import Counter
from functools import lru_cache
from math import log
from difflib import SequenceMatcher

from backend.search import SearchResult, _fold

# Short forms used by visitors and the bilingual starter cards.
GUIDES = {
    "cse_148_module_directory": ("ngành cse thì học gì", "cse học những môn gì", "what will i study in cse", "what subjects does cse cover"),
    "cse_142_entry_requirements": ("điều kiện đầu vào ngành cse", "what are the cse entry requirements"),
    "cse_145_tuition_and_fees": ("học phí ngành cse", "how much is cse tuition"),
    "cse_143_career_prospects": ("học cse ra làm gì", "what careers can cse graduates pursue"),
}


def normalized(text):
    return " ".join(re.findall(r"[^\W_]+", _fold(text)))


def direct_answer(question, pages):
    query = normalized(question)
    for page in pages:
        if not page.group:
            continue  # Legacy indexes do not carry verified answer text.
        titles = (page.title, *GUIDES.get(page.group, ()))
        if any(query == normalized(title) for title in titles):
            return SearchResult(page, 1.0, page.text)
    return None


def confident_match(question, sources):
    if not sources or not sources[0].page.group:
        return False
    query = normalized(question)
    title = normalized(sources[0].page.title)
    words = set(query.split())
    title_words = set(title.split())
    # Preserve numbers and qualifiers such as year, route or nationality.
    return (len(words) >= 4 and words <= title_words
            and len(words) / len(title_words) >= .75
            and SequenceMatcher(None, query, title).ratio() >= .8)


# Ignore university and conversational words when measuring topic-specific evidence.
FILLER = set("""
a an the of at on for with in by and i me my you how what which does do is are
can could tell about please cse vgu computer science program programme student
nganh khoa hoc may tinh vgu cse cho minh em toi toi muon biet la gi ve thi co
khong o tai cua va duoc de cac nhung bao nhieu vay nhu the nao truong dai ad
""".split())


def topics(text):
    words = [w for w in normalized(text).split() if w not in FILLER]
    return set(words) | {" ".join(pair) for pair in zip(words, words[1:])}


@lru_cache(maxsize=4)
def topic_index(pages):
    documents = [(p, topics(p.title), topics(p.text)) for p in pages if p.group]
    frequency = Counter(term for _, title, _ in documents for term in title)
    weights = {term: 1 + log((1 + len(documents)) / (1 + count))
               for term, count in frequency.items()}
    return documents, weights


def paraphrase_answer(question, pages):
    """Require distinctive title terms, supported qualifiers and a clear lead."""
    query = topics(question)
    words = {term for term in query if " " not in term}
    if len(words) < 2:
        return None
    documents, weights = topic_index(tuple(pages))
    ranked = []
    total = sum(weights.get(term, 3) for term in query)
    for page, title, body in documents:
        matches = title & query
        if len(matches & words) < 2 or not words <= (title | body):
            continue
        score = sum(weights.get(term, 3) for term in matches) / total
        if score >= .52:
            ranked.append((score, page))
    ranked.sort(key=lambda pair: -pair[0])
    if not ranked or ranked[0][0] < .65:
        return None
    if len(ranked) > 1 and ranked[0][0] - ranked[1][0] < .1:
        return None
    page = ranked[0][1]
    return SearchResult(page, ranked[0][0], page.text)


def related_choices(question, sources):
    """Only offer refinements when a candidate supports the question's vocabulary."""
    words = set(normalized(question).split()) - FILLER
    titles = []
    for source in sources:
        page = source.page
        if not page.group or not words:
            continue
        evidence = set(normalized(page.title + " " + page.text).split())
        if len(words & evidence) / len(words) >= .8:
            titles.append(page.title)
    return titles[:2]
