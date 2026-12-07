import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from tools.collect_xpress_history import NoRedirects, collect, fetch_detail, shortlist
from tools.stage_xpress_history import MAX_RESPONSE_BYTES
from tools.stage_xpress_history import DETAIL_BASE

REPLAY_2022 = "https://web.archive.org/web/20220628060323id_/https://xpress.jobs/sitemap.xml"
REPLAY_2024 = "https://web.archive.org/web/20240410164302id_/https://xpress.jobs/sitemap.xml"


class XpressCollectionTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def sitemap(self, name, *urls):
        path = self.root / name
        notices = "".join(f"<url><loc>{url}</loc></url>" for url in urls)
        path.write_text(f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{notices}</urlset>')
        return path

    def capture(self, replay, path):
        return replay, path, hashlib.sha256(path.read_bytes()).hexdigest()

    def test_shortlist_spreads_captures_and_filters_duplicates_and_unrelated_urls(self):
        first = self.sitemap(
            "first.xml", "https://xpress.jobs/jobs/view/12/software-engineer",
            "https://www.xpress.jobs/jobs/view/13/qa-engineer",
            "https://xpress.jobs/jobs/view/14/chef",
            "https://example.com/jobs/view/15/software-engineer",
            "https://xpress.jobs/jobs/view/20/system-administrator",
        )
        second = self.sitemap(
            "later.xml", "https://xpress.jobs/jobs/view/12/software-engineer",
            "https://xpress.jobs/jobs/view/16/devops-engineer",
        )
        rows = shortlist([self.capture(REPLAY_2024, second), self.capture(REPLAY_2022, first)], {"13"}, limit=3)
        self.assertEqual([row["id"] for row in rows], ["12", "16", "20"])
        self.assertEqual(rows[0]["discovery"], REPLAY_2022)
        self.assertEqual(len(rows[0]["sitemap_sha256"]), 64)

    def test_rejects_invalid_archive_evidence_before_fetching(self):
        sitemap = self.root / "data.xml"
        sitemap.write_text('<!DOCTYPE urlset [<!ENTITY item "text">]><urlset/>')
        with self.assertRaises(ValueError):
            shortlist([self.capture(REPLAY_2022, sitemap)], set(), limit=3)
        with self.assertRaises(ValueError):
            shortlist([self.capture("https://example.com/sitemap.xml", sitemap)], set(), limit=3)
        captured = self.capture(REPLAY_2022, sitemap)
        sitemap.write_text("<urlset/>")
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            shortlist([captured], set(), limit=3)

    def test_publisher_request_is_fixed_host_and_response_read_is_bounded(self):
        with patch("tools.collect_xpress_history.build_opener") as build:
            opener = build.return_value
            response = opener.open.return_value.__enter__.return_value
            response.status = 200
            response.read.return_value = b"x" * (MAX_RESPONSE_BYTES + 1)
            self.assertEqual(fetch_detail("12"), ("size_limit", b""))
        self.assertIsInstance(build.call_args.args[0], NoRedirects)
        self.assertEqual(opener.open.call_args.args[0].full_url, DETAIL_BASE + "12")
        response.read.assert_called_once_with(MAX_RESPONSE_BYTES + 1)

    def test_captures_stager_manifest_and_stops_on_rate_limit(self):
        rows = [{"id": vacancy, "discovery": REPLAY_2022} for vacancy in ("12", "13", "14", "15")]
        fetch = Mock(side_effect=[(200, b'{"sample":true}'), (404, b""), (429, b"")])
        sleep = Mock()
        folder = self.root / "batch"
        attempts = collect(rows, folder, fetch=fetch, sleep=sleep)
        self.assertEqual([row["status"] for row in attempts], [200, 404, 429])
        self.assertEqual(fetch.call_count, 3)
        self.assertEqual([call.args[0] for call in sleep.call_args_list], [2.5, 2.5])
        self.assertEqual(attempts[0]["publisher_url"], DETAIL_BASE + "12")
        self.assertEqual((folder / "12.json").read_bytes(), b'{"sample":true}')
        self.assertEqual([json.loads(line) for line in (folder / "attempts.jsonl").read_text().splitlines()], attempts)
        with self.assertRaises(FileExistsError):
            collect(rows, folder, fetch=fetch, sleep=sleep)
