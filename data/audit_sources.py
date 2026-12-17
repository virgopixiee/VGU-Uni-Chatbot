"""Inspect official source availability. Content matches require human review."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from hashlib import sha256
from html.parser import HTMLParser
from io import BytesIO
import json
import subprocess
import shutil
from collections import defaultdict
from pathlib import Path
from time import sleep
from urllib.parse import urlsplit

import httpx

from validate import DATA, WORKBOOK, normalized, read_corpus
from quality import claim_source_allowed


class Document(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.text = []
        self.hidden = None

    def handle_starttag(self, tag, attrs):
        if self.hidden is None and tag in {"script", "style"}:
            self.hidden = tag

    def handle_endtag(self, tag):
        if tag == self.hidden:
            self.hidden = None

    def handle_data(self, data):
        if self.hidden is None:
            self.text.append(data)


def official(url):
    host = urlsplit(url).hostname or ""
    return urlsplit(url).scheme == "https" and (
        host == "vgu.edu.vn" or host.endswith(".vgu.edu.vn")
        or host == "frankfurt-university.de" or host.endswith(".frankfurt-university.de")
    )


def classify(body, content_type, status, destination, expected=()):
    if status in {404, 410}:
        return "missing", None
    if status != 200:
        return "unavailable", None
    if not official(destination):
        return "unexpected_destination", None
    if body.startswith(b"%PDF-"):
        tool = shutil.which("pdftotext")
        if expected and tool:
            try:
                result = subprocess.run([tool, "-layout", "-", "-"], input=body,
                                        capture_output=True, timeout=12, check=True)
                return fingerprint(result.stdout.decode("utf-8", "replace"), expected)
            except (OSError, subprocess.SubprocessError):
                pass
        if expected:
            try:
                from pypdf import PdfReader
                from pypdf.errors import PyPdfError
            except ImportError:
                return "manual_pdf", sha256(body).hexdigest()
            try:
                pages = PdfReader(BytesIO(body)).pages
                text = "\n".join((page.extract_text() or "") for page in pages)
                if normalized(text):
                    return fingerprint(text, expected)
            except (PyPdfError, OSError, ValueError, RuntimeError):
                pass
        return "manual_pdf", sha256(body).hexdigest()
    if "html" not in content_type:
        return "manual_format", None
    doc = Document()
    doc.feed(body.decode("utf-8", "replace"))
    visible = " ".join(doc.text)
    if len(normalized(visible)) < 300 or "{txtnoidung|decodeHtml}" in visible:
        return "manual_render", sha256(normalized(visible).encode()).hexdigest()
    return fingerprint(visible, expected)


def fingerprint(content, anchors):
    content = normalized(content)
    passages = []
    for anchor in anchors:
        needle = normalized(anchor)
        if not needle:
            continue
        position = content.find(needle)
        if position == -1:
            return "locator_unmatched", sha256(content.encode()).hexdigest()
        passages.append(content[max(0, position - 100):position + len(needle) + 100])
    return "accessible", sha256(("\n".join(passages) if passages else content).encode()).hexdigest()


def fetch(url, client, expected=()):
    current = url
    for _ in range(8):
        if not official(current):
            return {"url": url, "destination": current, "state": "unexpected_destination"}
        with client.stream("GET", current) as response:
            if response.is_redirect and "location" in response.headers:
                current = str(response.url.join(response.headers["location"]))
                continue
            body = bytearray()
            for chunk in response.iter_bytes():
                body.extend(chunk)
                if len(body) > 12_000_000:
                    return {"url": url, "destination": current, "state": "manual_size"}
            state, digest = classify(bytes(body), response.headers.get("content-type", ""),
                                     response.status_code, current, expected)
            if (urlsplit(url).path.strip("/") and not urlsplit(current).path.strip("/")
                    and state == "accessible"):
                state = "unexpected_destination"
            return {"url": url, "state": state, "destination": current,
                    "http_status": response.status_code, "sha256": digest}
    return {"url": url, "state": "redirect_limit"}


def inspect(url, client, expected=()):
    for attempt in range(2):
        try:
            result = fetch(url, client, expected)
            if result.get("http_status") not in {429, 500, 502, 503, 504}:
                return result
        except httpx.HTTPError as error:
            result = {"url": url, "state": "unavailable", "error": type(error).__name__}
        if attempt == 0:
            sleep(1)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--previous", type=Path, help="Compare with a previous audit report")
    args = parser.parse_args()
    corpus, _ = read_corpus()
    groups_by_url, anchors_by_url = defaultdict(set), defaultdict(set)
    for row in corpus.values():
        for field in ("source", "secondary_source"):
            if row.get(field):
                groups_by_url[row[field]].add(row["group_id"])
        for claim in json.loads(row.get("claim_evidence") or "[]"):
            url = claim.get("url")
            if url and claim_source_allowed(row, url):
                groups_by_url[url].add(row["group_id"])
                if claim.get("source_anchor"):
                    anchors_by_url[url].add(claim["source_anchor"])
    source_anchors_path = DATA / "eval" / "source_anchors.json"
    if source_anchors_path.exists():
        for url, anchors in json.loads(source_anchors_path.read_text()).items():
            if url not in groups_by_url or not isinstance(anchors, list) or any(
                    not isinstance(anchor, str) or not normalized(anchor) for anchor in anchors):
                raise ValueError(f"Invalid source anchors for {url}")
            anchors_by_url[url].update(anchors)
    urls = sorted(groups_by_url)

    previous = {}
    if args.previous:
        previous = {item["url"]: item for item in
                    json.loads(args.previous.read_text())["sources"] if item.get("sha256")}
    with httpx.Client(timeout=12, headers={"User-Agent": "Mozilla/5.0"}) as client:
        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(lambda url: inspect(url, client, sorted(anchors_by_url[url])), urls))
    for item in results:
        item["groups"] = sorted(groups_by_url[item["url"]])
        item["checked_anchors"] = sorted(anchors_by_url[item["url"]])
        prior = previous.get(item["url"])
        if prior and item.get("sha256"):
            if prior.get("checked_anchors", []) == item["checked_anchors"]:
                item["changed"] = prior["sha256"] != item["sha256"]
            else:
                item["anchor_set_changed"] = True
    anchor_hash = sha256(source_anchors_path.read_bytes()).hexdigest() if source_anchors_path.exists() else None
    report = json.dumps({"checked_at": date.today().isoformat(),
                         "workbook_sha256": sha256(WORKBOOK.read_bytes()).hexdigest(),
                         "source_anchors_sha256": anchor_hash, "sources": results},
                        ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(report, encoding="utf-8")
    else:
        print(report, end="")


if __name__ == "__main__":
    main()
