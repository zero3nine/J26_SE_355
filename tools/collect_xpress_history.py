"""Shortlist XpressJobs IDs from saved Wayback sitemaps and optionally fetch public details."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import defaultdict
from datetime import datetime
from http.client import HTTPException
from itertools import zip_longest
from pathlib import Path
from time import sleep as pause
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener
from xml.etree import ElementTree

from tools.stage_xpress_history import DETAIL_BASE, MAX_RESPONSE_BYTES, SITEMAP_REPLAY, VACANCY_ID


MAX_SITEMAP_BYTES = 8_000_000
MAX_REQUESTS = 50
DELAY_SECONDS = 2.5
VACANCY_URL = re.compile(
    r"https?://(?:www\.)?xpress\.jobs/jobs/view/([1-9][0-9]{0,11})(?:/([a-z0-9-]+))?/?",
    re.IGNORECASE,
)
TECHNICAL_SLUG = re.compile(
    r"(?:^|-)(?:software|developer|programmer|devops|qa|cyber|network|"
    r"data-engineer|cloud|it-support|system-administrator|systems-analyst)(?:-|$)",
    re.IGNORECASE,
)
SITEMAP_NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"


def read_manifest(path):
    with path.open(encoding="utf-8") as source:
        for line in source:
            if line.strip():
                yield json.loads(line)


def sitemap_captures(path):
    captures = []
    for entry in read_manifest(path):
        if entry["status"] != 200:
            continue
        name = Path(entry["file"])
        if name.name != entry["file"] or name.suffix != ".xml":
            raise ValueError("Expected a local XML file beside the sitemap manifest")
        source = path.parent / name
        if source.is_symlink():
            raise ValueError("Sitemap file must be local to the manifest directory")
        captures.append((entry["archive_url"], source, entry["sha256"]))
    return captures


def shortlist(captures, excluded, limit):
    if not 1 <= limit <= MAX_REQUESTS:
        raise ValueError(f"Limit must be between 1 and {MAX_REQUESTS}")
    seen = set(excluded)
    by_month = defaultdict(list)
    for replay, path, expected_digest in sorted(captures):
        match = SITEMAP_REPLAY.fullmatch(replay)
        if not match:
            raise ValueError("Expected an exact XpressJobs sitemap replay URL")
        month = datetime.strptime(match[1], "%Y%m%d%H%M%S").strftime("%Y-%m")
        with path.open("rb") as source:
            body = source.read(MAX_SITEMAP_BYTES + 1)
        if len(body) > MAX_SITEMAP_BYTES:
            raise ValueError(f"Sitemap exceeds byte limit: {path}")
        digest = hashlib.sha256(body).hexdigest()
        if digest != expected_digest:
            raise ValueError(f"Sitemap hash mismatch: {path}")
        xml = body.decode("utf-8-sig")
        if "\x00" in xml or "<!DOCTYPE" in xml or "<!ENTITY" in xml:
            raise ValueError("Expected UTF-8 sitemap XML without DTDs")
        root = ElementTree.fromstring(xml)
        if root.tag != SITEMAP_NS + "urlset":
            raise ValueError("Expected a sitemap urlset")
        for loc in root.iterfind(f"{SITEMAP_NS}url/{SITEMAP_NS}loc"):
            vacancy = VACANCY_URL.fullmatch((loc.text or "").strip())
            if not vacancy or not TECHNICAL_SLUG.search(vacancy[2] or "") or vacancy[1] in seen:
                continue
            seen.add(vacancy[1])
            by_month[month].append({"id": vacancy[1], "discovery": replay, "sitemap_sha256": digest})

    selected = []
    for group in zip_longest(*by_month.values()):
        for entry in group:
            if entry is not None:
                selected.append(entry)
                if len(selected) == limit:
                    return selected
    return selected


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch_detail(vacancy):
    request = Request(DETAIL_BASE + vacancy, headers={
        "Accept": "application/json",
        "User-Agent": "J26-SE-355 academic historical advert research",
    })
    try:
        with build_opener(NoRedirects()).open(request, timeout=12) as response:
            if response.status != 200:
                return response.status, b""
            body = response.read(MAX_RESPONSE_BYTES + 1)
            return (200, body) if len(body) <= MAX_RESPONSE_BYTES else ("size_limit", b"")
    except HTTPError as error:
        error.close()
        return error.code, b""
    except (OSError, HTTPException):
        return "transport_error", b""


def collect(candidates, output, *, fetch=fetch_detail, sleep=pause):
    vacancies = [item["id"] for item in candidates]
    if (len(vacancies) > MAX_REQUESTS or len(set(vacancies)) != len(vacancies)
            or any(not VACANCY_ID.fullmatch(vacancy) for vacancy in vacancies)):
        raise ValueError("Expected a bounded list of distinct numeric vacancy IDs")

    output.mkdir(mode=0o700)
    attempts = []
    with (output / "attempts.jsonl").open("x", encoding="utf-8") as manifest:
        for candidate in candidates:
            if attempts:
                sleep(DELAY_SECONDS)
            vacancy = candidate["id"]
            status, body = fetch(vacancy)
            attempt = {**candidate, "status": status, "publisher_url": DETAIL_BASE + vacancy}
            if status == 200:
                filename = f"{vacancy}.json"
                with (output / filename).open("xb") as capture:
                    capture.write(body)
                attempt.update(file=filename, sha256=hashlib.sha256(body).hexdigest())
            manifest.write(json.dumps(attempt) + "\n")
            manifest.flush()
            attempts.append(attempt)
            if status not in (200, 404, 410):
                break
    return attempts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sitemap_manifest", type=Path, help="Saved Wayback sitemap attempts JSONL")
    parser.add_argument("--exclude-manifest", type=Path, action="append", default=[],
                        help="Previous publisher attempts JSONL, repeatable")
    parser.add_argument("--exclude-ids", type=Path, help="One known publisher vacancy ID per line")
    parser.add_argument("--limit", type=int, required=True, help=f"Maximum shortlist size, up to {MAX_REQUESTS}")
    parser.add_argument("--fetch-to", type=Path, help="Opt in to publisher requests and save in a new directory")
    args = parser.parse_args()
    try:
        excluded = {entry["id"] for path in args.exclude_manifest for entry in read_manifest(path)}
        if args.exclude_ids:
            excluded.update(args.exclude_ids.read_text(encoding="utf-8").split())
        candidates = shortlist(sitemap_captures(args.sitemap_manifest), excluded, args.limit)
        if args.fetch_to is None:
            print(json.dumps(candidates, indent=2))
            return
        attempts = collect(candidates, args.fetch_to)
    except (OSError, ValueError, KeyError, TypeError, ElementTree.ParseError) as error:
        parser.error(str(error))

    stopped = bool(attempts) and attempts[-1]["status"] not in (200, 404, 410)
    print(json.dumps({"selected": len(candidates), "attempted": len(attempts),
                      "stop_status": attempts[-1]["status"] if stopped else None,
                      "manifest": str(args.fetch_to / "attempts.jsonl")}, indent=2))
    if stopped:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
