"""Bounded public source extraction. Never send questions or workbook text."""

import json
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
from time import sleep
from urllib.parse import urlsplit

import httpx

from audit_sources import Document, official
from validate import normalized


def digest(text):
    return sha256(text.encode()).hexdigest()


def pdf_text(body):
    from pypdf import PdfReader

    pages = []
    for n, page in enumerate(PdfReader(BytesIO(body)).pages, 1):
        if n > 250:
            raise ValueError("PDF too long")
        value = page.extract_text() or ""
        if len(normalized(value)) < 60:
            try:
                image = subprocess.run(
                    [
                        "pdftoppm",
                        "-f",
                        str(n),
                        "-l",
                        str(n),
                        "-scale-to",
                        "2000",
                        "-singlefile",
                        "-png",
                        "-",
                    ],
                    input=body,
                    capture_output=True,
                    timeout=25,
                    check=True,
                )
                value = subprocess.run(
                    ["tesseract", "stdin", "stdout", "-l", "vie+eng"],
                    input=image.stdout,
                    capture_output=True,
                    timeout=45,
                    check=True,
                ).stdout.decode()
            except (OSError, subprocess.SubprocessError):
                value = ""
        pages.append(value)
    return "\n".join(pages)


def allowed(url):
    u = urlsplit(url)
    return official(url) and u.port in (443, None) and not u.username and not u.password


def fetch_text(url):
    with httpx.Client(timeout=18, headers={"User-Agent": "Mozilla/5.0"}) as client:
        for _ in range(8):
            if not allowed(url):
                raise ValueError("off domain")
            with client.stream("GET", url) as r:
                if r.is_redirect:
                    url = str(r.url.join(r.headers["location"]))
                    continue
                r.raise_for_status()
                if r.status_code != 200:
                    raise ValueError("incomplete response")
                data = bytearray()
                for part in r.iter_bytes():
                    data.extend(part)
                    if len(data) > 12000000:
                        raise ValueError("source too large")
                if data.startswith(b"%PDF-"):
                    return "pdf", pdf_text(bytes(data))
                if "html" not in r.headers.get("content-type", ""):
                    raise ValueError("unknown format")
                doc = Document()
                html = data.decode("utf-8", "replace")
                doc.feed(html)
                text = " ".join(doc.text)
                if len(normalized(text)) < 300 or "{txtnoidung|decodeHtml}" in text:
                    return "render", ""
                if urlsplit(url).hostname == "library.vgu.edu.vn" and re.search(
                    r"""title=["']library@vgu\.edu\.vn["']""", html, re.IGNORECASE
                ):
                    text += " Library contact library@vgu.edu.vn"
                return "html", text
    raise ValueError("redirect loop")


def extract(url):
    for attempt in range(3):
        try:
            kind, body = fetch_text(url)
            return {"kind": kind, "text": normalized(body)}
        except Exception as exc:
            error = type(exc).__name__
            if not isinstance(exc, httpx.HTTPError) or (
                isinstance(exc, httpx.HTTPStatusError)
                and exc.response.status_code < 500
                and exc.response.status_code not in (408, 429)
            ):
                break
            if attempt < 2:
                sleep(2**attempt)
    return {"kind": error, "text": ""}


def collect(urls):
    urls = sorted(set(urls))
    with ThreadPoolExecutor(max_workers=5) as pool:
        result = dict(zip(urls, pool.map(extract, urls)))
    pending = [url for url in urls if result[url]["kind"] == "render"]
    if pending:
        try:
            from playwright.sync_api import sync_playwright

            with sync_playwright() as pw:
                browser = pw.chromium.launch()
                for url in pending:
                    page = browser.new_page(service_workers="block")
                    try:
                        page.route(
                            "**/*",
                            lambda route: (
                                route.continue_()
                                if (
                                    allowed(route.request.url)
                                    and route.request.method == "GET"
                                    and route.request.resource_type
                                    in ("document", "script", "xhr", "fetch")
                                )
                                else route.abort()
                            ),
                        )
                        response = page.goto(url, wait_until="domcontentloaded", timeout=20000)
                        if response and response.status == 200 and allowed(page.url):
                            page.wait_for_timeout(2500)
                            text = page.locator("body").inner_text(timeout=5000)
                            if len(text) > 300 and "{txtnoidung|decodeHtml}" not in text:
                                result[url] = {"kind": "rendered", "text": normalized(text)}
                    except Exception as exc:
                        result[url]["kind"] = type(exc).__name__
                    finally:
                        page.close()
                browser.close()
        except Exception as exc:
            for url in pending:
                if not result[url]["text"]:
                    result[url]["kind"] = type(exc).__name__
    for url, record in result.items():
        if (
            "điểm sàn xét tuyển" in record["text"]
            and "17 đến 22" in record["text"]
            and urlsplit(url).hostname == "tuyensinh.vgu.edu.vn"
        ):
            try:
                table = article_table(url)
                if table:
                    record["text"] += " " + table
            except Exception:
                # Keep usable prose. Absence of a table blocks the specific claim.
                pass
    return result


def has_value(text, value):
    if value is None:
        return True
    if isinstance(value, str):
        return normalized(value) in text
    if isinstance(value, float) and not value.is_integer():
        whole, part = str(value).split(".")
        return bool(re.search(rf"\b{whole} {part}0*\b", text))
    digits = str(int(value))
    options = {digits, f"{int(value):,}".replace(",", " ")}
    return any(f" {x} " in f" {text} " for x in options)


# Indicators must occur on the same official document as the pinned evidence.
# Row and intake checks below prevent other programmes with identical fees matching.
SPECIAL = {
    "library_contact_email": ["library contact library vgu edu vn"],
    "cse_three_german_partners": [
        "frankfurt university of applied sciences",
        "cologne university of applied sciences",
        "bonn rhine sieg university of applied sciences",
    ],
    "cse_2025_fixed_semester_rate": ["students entering 2025", "per semester remains the same"],
    "cse_partner_training_fee": ["khoa học máy tính cse sinh viên đóng phí bằng 560 eur vnd"],
    "full_merit_vn_gpa": ["at least 8 70 vietnamese grading system"],
    "full_merit_german_gpa": ["better than 1 70 german grading system"],
    "cse_2026_intake_quota": ["khoa học máy tính cse 7480101 250"],
    "main_2026_diem_san_floors": ["7480101", "7 85", "19", "1150"],
}


def tuition(text):
    """Return both amounts only when the programme, columns, period and units agree."""
    rules = [
        ("2026", "khoa học máy tính", "học phí một học kỳ", "sinh viên việt nam quốc tế"),
        (
            "students of intake 2026",
            "computer science",
            "tuition fee per semester",
            "vietnamese students vnd tuition fee for international students vnd",
        ),
    ]
    for year, label, period, units in rules:
        if not all(part in text for part in (year, period, units, "vnd")):
            continue
        if label == "computer science":
            text = text.split(year, 1)[1]
        # A different cohort between the marker and row invalidates this binding.
        match = re.findall(
            year
            + r"(?:(?!\b20\d\d\b).){0,950}?"
            + label
            + r" cse (\d{1,3} \d{3} \d{3}) (\d{1,3} \d{3} \d{3})\b",
            text if label != "computer science" else year + text,
        )
        if len(set(match)) == 1:
            return tuple(int(n.replace(" ", "")) for n in match[0])
    return None


def passages(text, claim, anchors):
    """Locate the same previously cited passage. Never infer a new rule from similarity."""
    terms = set(normalized(claim["claim"] + " " + claim["locator"]).split())
    terms -= set(["the", "for", "and", "this", "that", "students", "from", "with", "are", "student", "university", "vgu"])
    terms = {w for w in terms if len(w) >= 4 or w.isdigit()}
    direct = normalized(claim.get("source_anchor") or claim["answer_anchor"])
    if len(direct) >= 12 and direct in text:
        pos = text.index(direct)
        return text[max(0, pos - 100) : pos + len(direct) + 100]
    words = text.split()
    # A locator for detecting changes, not evidence that a new claim is true.
    candidates = [i for i, word in enumerate(words) if word in terms]
    if not candidates:
        candidates = [words.index(a.split()[0]) for a in anchors if a and a in text]
    if not candidates:
        return ""

    def section(i):
        return words[max(0, i - 32) : i + 48]

    pos = max(candidates, key=lambda i: len(terms.intersection(section(i))))
    return " ".join(section(pos))


def observe(corpus, documents, anchors):
    """Build repeatable observations of existing claims without saving source bodies."""
    results = {}
    for row in corpus.values():
        if row["language"] != "en":
            continue
        for claim in json.loads(row["claim_evidence"]):
            key = claim["claim_id"]
            url = claim["url"]
            text = documents.get(url, {}).get("text", "")
            expected = [normalized(a) for a in anchors.get(url, [])]
            span = passages(text, claim, expected) if text else ""
            reason = None
            if not text:
                reason = "unreadable"
            elif not span:
                reason = "missing_locator"
            elif not has_value(text, claim.get("value")) and not row.get("calculation"):
                reason = "missing_value"
            elif any(s not in text for s in SPECIAL.get(key, [])):
                reason = "missing_context"
            elif claim.get("source_anchor") and normalized(claim["source_anchor"]) not in text:
                reason = "missing_source_anchor"
            if key == "main_2026_diem_san_floors":
                marker = "cse 7480101 pt1 75 pt2 7 85 pt5 19 pt4 sat 1150"
                if marker not in text or "năm 2026" not in text:
                    reason = "missing_programme_row"
                span = marker if not reason else ""
            results.setdefault(key, {})[row["group_id"]] = {
                "url": url,
                "passage": digest(span) if span else None,
                "reason": reason,
            }
    return results


def notice_table(png):
    """Read only the known two-table layout. Reject layout changes and unclear cells."""
    from PIL import Image

    image = Image.open(BytesIO(png))
    if image.width != image.height or not 1400 <= image.width <= 4000:
        return ""
    image = image.resize((2220, 2220))

    def recognize(im, mode, ext=()):
        stream = BytesIO()
        im.save(stream, format="PNG")
        return subprocess.run(
            ["tesseract", "stdin", "stdout", "-l", "eng", "--psm", mode, *ext],
            input=stream.getvalue(),
            capture_output=True,
            check=True,
            timeout=25,
        ).stdout.decode()

    words = []
    for line in recognize(image, "11", ["tsv"]).splitlines()[1:]:
        fields = line.split("\t")
        if len(fields) == 12 and fields[11]:
            words.append((int(fields[6]), int(fields[7]), fields[11].casefold()))

    def at(x, y, word):
        return any(abs(a - x) < 25 and abs(b - y) < 14 and t == word for a, b, t in words)

    if not all(
        at(*arg)
        for arg in [
            (835, 1210, "testas"),
            (837, 1232, "(pt1)"),
            (979, 1233, "thpt"),
            (1170, 1233, "thpt"),
            (1446, 1288, "sat"),
            (2028, 1289, "1150"),
            (550, 1532, "7480101"),
            (784, 1529, "75"),
            (1002, 1529, "7.85"),
        ]
    ):
        return ""
    region = image.crop((1160, 1510, 1280, 1570)).convert("L")
    for cutoff in (105, 185):
        if recognize(region.point(lambda x: 255 if x > cutoff else 0), "7").strip() != "19":
            return ""
    return "cse 7480101 pt1 75 pt2 7 85 pt5 19 pt4 sat 1150"


def article_table(url):
    from playwright.sync_api import sync_playwright

    def route_public(route):
        request = route.request
        u = urlsplit(request.url)
        cdn = u.scheme == "https" and u.hostname in {
            "static.wixstatic.com",
            "static.parastorage.com",
            "siteassets.parastorage.com",
            "static.wix.com",
            "static.wix-code.com",
            "www.wixstatic.com",
        }
        if request.method == "GET" and (
            allowed(request.url) or (cdn and request.resource_type != "document")
        ):
            route.continue_()
        else:
            route.abort()

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(
            viewport={"width": 1550, "height": 1600}, device_scale_factor=3, service_workers="block"
        )
        page.route("**/*", route_public)
        page.goto(url, wait_until="domcontentloaded", timeout=45000)
        page.wait_for_timeout(4000)
        if page.url != url and not allowed(page.url):
            return ""
        for img in page.locator("article img").all()[:8]:
            box = img.bounding_box()
            if box and box["width"] > 500:
                value = notice_table(img.screenshot(timeout=8000))
                if value:
                    return value
    return ""
