import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

from test_xpress_historical import detail
from tools import collect_xpress_history, stage_xpress_history
from tools.collect_xpress_history import NoRedirects, collect, fetch_detail, shortlist
from tools.stage_xpress_history import DETAIL_BASE, MAX_RESPONSE_BYTES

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

    def manifest(self, *urls):
        path = self.sitemap("capture.xml", *urls)
        replay, path, digest = self.capture(REPLAY_2022, path)
        manifest = self.root / "sitemaps.jsonl"
        manifest.write_text(json.dumps({
            "status": 200, "archive_url": replay, "file": path.name, "sha256": digest,
        }) + "\n")
        return manifest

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

    def test_cli_dry_run_excludes_known_ids_without_fetching(self):
        manifest = self.manifest("https://xpress.jobs/jobs/view/12/software-engineer",
                                 "https://xpress.jobs/jobs/view/13/qa-engineer")
        known = self.root / "known.txt"
        known.write_text("12\n")
        argv = ["collector", str(manifest), "--limit", "2", "--exclude-ids", str(known)]
        with patch("sys.argv", argv), patch.object(collect_xpress_history, "collect") as live:
            with redirect_stdout(io.StringIO()) as output:
                collect_xpress_history.main()
        live.assert_not_called()
        self.assertEqual([entry["id"] for entry in json.loads(output.getvalue())], ["13"])

    def test_cli_capture_manifest_is_consumed_by_existing_stager(self):
        manifest = self.manifest("https://xpress.jobs/jobs/view/188419/software-engineer")
        folder = self.root / "publisher"
        fetch = Mock(return_value=(200, detail(createdDate="2021-06-05T07:01:14.647")))
        capture = collect_xpress_history.collect
        argv = ["collector", str(manifest), "--limit", "1", "--fetch-to", str(folder)]
        with patch("sys.argv", argv), patch.object(collect_xpress_history, "collect",
                                                   side_effect=lambda rows, dest: capture(rows, dest, fetch=fetch)):
            with redirect_stdout(io.StringIO()):
                collect_xpress_history.main()
        fetch.assert_called_once_with("188419")

        staged = self.root / "staged.csv"
        argv = ["stager", str(staged), str(folder / "attempts.jsonl"), "--as-of", "2026-12-07"]
        with patch("sys.argv", argv), redirect_stdout(io.StringIO()) as output:
            stage_xpress_history.main()
        self.assertEqual(json.loads(output.getvalue())["staged_rows"], 1)
        self.assertIn("2021-06-05", staged.read_text())
