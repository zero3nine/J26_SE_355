# Staging historical XpressJobs advertisements

Archived copies of the [XpressJobs sitemap](https://xpress.jobs/sitemap.xml) can list expired detail URLs. Some captures contain only organization and listing URLs. Read the XML and keep successful sitemap captures, their timestamps, and the vacancy links that produced the candidate IDs. The [Sri Lanka Software Jobs tracker](https://github.com/Senadeera-NK/sri-lanka-software-jobs) also recorded some XpressJobs vacancies.

## Collect from saved sitemaps

Use the [Docker development image](../README.md#development-and-testing-in-docker) to run collection tools without host Python packages. On Linux, mount the historical-import directory and use your host UID so the container can read existing captures and you can read its output. Use `--network none` for an offline shortlist or staging run. Enable network access only for the explicit `--fetch-to` run.

```bash
docker run --rm --network none --user "$(id -u):$(id -g)" \
  --mount "type=bind,source=$(pwd)/data/raw/historical_imports,target=/history" \
  j26-se-355-dev python -m tools.collect_xpress_history \
  /history/2026-11-28-temporal-backfill/evidence/xpress-sitemaps/attempts.jsonl --limit 8
```

Keep the saved XML files beside a JSONL manifest with `status`, the exact `archive_url`, the local XML basename in `file`, and the file's `sha256`. The collector verifies the hashes and shortlists distinct technical-looking vacancy URLs across capture months. Capture months guide sampling. Staging determines the original posting month.

```bash
python -m tools.collect_xpress_history sitemaps/attempts.jsonl \
  --exclude-manifest previous-captures/attempts.jsonl --limit 8
```

The same command with `--fetch-to new-captures` requests publisher details and writes an `attempts.jsonl` ready for staging. The destination must be a new directory. The collector accepts no more than 50 requests per invocation, waits 2.5 seconds between requests, and only contacts the fixed HTTPS publisher endpoint. It allows missing vacancies to be recorded and stops on redirects, access restrictions, rate limits, and other unexpected failures. After a stop, review the recorded status before another run. Pass the previous attempts as additional `--exclude-manifest` arguments to skip attempted IDs, and optionally use `--exclude-ids` with a text file of known master vacancy IDs. Keep capture files in the ignored historical-import area.

## Stage saved publisher responses

Resolve discovered public vacancy IDs using the publisher's detail response at `https://xpress.jobs/api/jobs/publishedJob?jobId=<id>`. Collect sequentially, using at least the 2.5-second delay in the source registry. Stop on access restrictions or rate limits. Save each JSON body under its numeric vacancy ID and record a JSONL manifest with the following fields.

| Field | Value |
| --- | --- |
| `id` | Vacancy ID as a string |
| `status` | HTTP status |
| `file` | Filename such as `188419.json` for a successful response |
| `publisher_url` | Exact detail response URL |
| `sha256` | SHA-256 of the saved response |
| `discovery` | Sitemap replay, tracker commit, or original public advert used for discovery |

```bash
python -m tools.stage_xpress_history xpress-stage.csv captures/attempts.jsonl --as-of 2026-11-28
```

Staging uses the publisher's `createdDate` and checks that the original date is consistent with the discovery snapshot, where available. Sitemap modification dates guide sampling. The tool screens for Sri Lankan job locations, technical roles, and usable descriptions. It redacts direct email addresses and phone numbers and records exclusions. Image-only adverts require a separate OCR review.

Reconcile source IDs with the master and earlier batches before import. Run the normal cleaning and role-review workflow. Retain zero-skill jobs for valid denominators and report each source's posting-month counts, including gaps. The available archived sitemaps and surviving detail responses sample different periods unevenly.
