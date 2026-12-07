# Historical Sri Lankan IT job advert sources

Evidence checked on 7 December 2026. A usable advert needs a distinct vacancy or notice identifier, Sri Lankan scope, substantive technical requirements or duties, and a defensible publication or original opening date. Keep closing dates, archive capture times, and sitemap modification times as separate evidence.

## XpressJobs

The existing [XpressJobs staging workflow](xpress-historical-collection.md) is the strongest confirmed job-board route beyond ITPro. Archived sitemaps reveal vacancy IDs. The publisher's detail response supplies the publication date and text. The 28 November 2026 import admitted 286 XpressJobs ads to the verified extraction cohort, including 219 sourced through Wayback sitemap discovery, 61 from tracker observations, and six from publisher links. The verified Wayback-discovered set contains postings from August 2021 through April 2024. The whole XpressJobs cohort has two 2025 ads, both discovered through direct publisher links.

Eighteen retained sitemap replay files from June 2022 through April 2024 contain 22,270 distinct vacancy IDs. Of these, 291 were attempted via sitemap discovery. Among the remaining IDs, 2,021 have a technical-looking slug. Those are candidates for screening. Fourteen captured sitemap files dated February 2025 through March 2026 were byte-identical and contained no vacancy-detail URLs. [Example sitemap replay](https://web.archive.org/web/20220628060323id_/https://xpress.jobs/sitemap.xml)

The December check selected six untried IDs from three periods and used the existing public publisher detail route. All six returned HTTP 200 and staged successfully with usable text and original dates consistent with their discovery snapshots. None matched a canonical XpressJobs vacancy in the master. The posted dates span May 2021 to March 2024. The May 2021 advert extends the earliest previously verified XpressJobs posting by about three months. A second staging run on the saved responses produced a byte-identical CSV. The four focused XpressJobs regression tests passed. The sample intentionally favored IT-looking titles and cannot establish the yield of the remaining IDs.

| Vacancy IDs | Original posting dates |
| --- | --- |
| 70264, 74393 | 6 May and 24 August 2021 |
| 102108, 109749 | 6 February and 6 June 2023 |
| 134325, 135602 | 12 and 21 March 2024 |

Reuse the staged publisher details and retained sitemap captures to avoid duplicate requests. Prioritize underrepresented publication periods, and report discovery, usable responses, technical eligibility, and new unique vacancies separately. Use the [existing staging CLI](../tools/stage_xpress_history.py) and its recorded source delays.

The opt-in [expansion collector](xpress-historical-collection.md#collect-from-saved-sitemaps) was exercised on eight additional IDs across eight archived sitemap months. Previous detail attempts and known master vacancy IDs were excluded. Seven returned HTTP 200 and the eighth produced a transport error. The stager accepted five, one per month in August 2021 and July, August, October, and November 2022. Two records were excluded for identity and insufficient text respectively. Restaging the saved manifest produced an identical CSV. The local captures and staged CSV are in `data/raw/historical_imports/2026-12-07-xpress-expansion/`. The subsequent review imported 10 of the 11 staged pilot and expansion ads into the local master. One expansion advert duplicated the normalized text of existing vacancy 104585 and was held. A repeat import on a temporary master skipped all 10 with no new job versions. The matching extraction run predates this import.

### Older backfill and SkillScope publication on 8 December 2026

Three paced batches returned 150 previously untried publisher responses from saved sitemap captures through June 2023. Evidence, location, role, and duplicate checks yielded 97 candidates. Manual review held six more for possible reposts, unclear Sri Lankan scope, or a non-IT role. The remaining 91 were imported into the local master. Their publisher posting dates span 19 January 2021 to 29 May 2023, with 8 ads in 2021, 54 in 2022, and 29 in 2023. Replaying the import against a temporary copy skipped all 91 and added no job versions.

The refreshed local SkillScope snapshot contains 1,671 reviewed Sri Lankan ads, including the prior 10 and all 91 newly imported ads. Both extraction methods completed on the whole cohort, including 63 zero-skill ads. The running dashboard returned snapshot `91ba5f599d7c4a96` and identified it as empirical. Local evidence, the import audit, the cohort manifest, and pre-update database backups are under `data/raw/historical_imports/2026-12-07-xpress-historical-scale/`.

## University vacancy notices

Four notice documents from three institutions were retrieved over verified HTTPS. They contain five distinct technical role notices or role entries across 2023–2025. These are primary institutional notices and should be analyzed as a separate cohort.

| Publisher and date evidence | Sample result |
| --- | --- |
| [University of Colombo School of Computing, 7 December 2023](https://ucsc.cmb.ac.lk/vacancy-2023-12-psa/) | Signed notice for a Programmer cum Systems Analyst, with MIS development, database responsibilities and Moodle administration. The closing date is separate. The [past notices index](https://ucsc.cmb.ac.lk/vacancies/) provides recent discovery links. |
| [University of Ruhuna, 12 December 2023](https://fgs.ruh.ac.lk/temp_news/20231212911.pdf) | Signed PDF for a Trainee System Analyst, with web frameworks, programming languages, databases and network maintenance. PDF text extraction recovered the date and technical requirements. |
| [University of Ruhuna, 28 October 2024](https://fgs.ruh.ac.lk/temp_news/20241028726.pdf) | One signed PDF has two eligible Systems Analyst roles and one Management Assistant role outside scope. The publisher hostname without `www` passed HTTPS validation. |
| [University of Vavuniya, 24 January 2025](https://www.vau.ac.lk/software-developer-on-assignment-basis-for-university-information-system-development/) | Employer page with visible and structured publication dates, duties and a separate deadline. This is assignment-based recruitment, so retain the appointment type. |

Start from official vacancy indexes and their linked HTML or PDFs. Use Wayback only when a known historic index or notice disappears. Archive recoverability and yield across institutions and quarters remain unmeasured.

## Government Gazette

The Government Printer's [annual index](https://www.documents.gov.lk/view/gz/find_gazette.html) provides dated issues. The official PDF indexed for Gazette No. 2408, Section IIA, lists four IT Engineering roles with text on 25 October 2024. A November 2025 issue explicitly amends the original Software Engineer notice. Link amendments to the original vacancy, or exclude them until identity is resolved. The direct request to the indexed 2024 PDF URL returned HTTP 404 during this check, although its indexed PDF text was readable. Confirm reliable retrieval before treating this as a collection source. This is a public-sector cohort. [Original issue](https://documents.gov.lk/view/gazettes/2024/10/2024-10-25%28I-IIA%29E.pdf#page=19) · [2025 amendment](https://documents.gov.lk/view/gazettes/2025/11/2025-11-21%28I-IIA%29E.pdf#page=24)

## TopJobs

The September 2023 software-category replay returned 348 distinct vacancy references with explicit opening dates in the listing table. Of those rows, 207 had the same placeholder description and the longest preview was 160 characters. One unusually old opening date with a 2024 closing date needs review. Both sampled linked detail URLs returned archive HTTP 404 and the sampled listing contained zero flyer URLs. An additional eight detail requests from May 2024 failed in the November pilot. The archived listing can supply dated entries and partial previews. Full-ad skill extraction still requires a surviving original detail or flyer. A bounded detail-index request also timed out, so the indexed detail inventory remains unknown. [September 2023 category replay](https://web.archive.org/web/20230929162153id_/https://topjobs.lk/applicant/vacancybyfunctionalarea.jsp?FA=SDQ) · [TopJobs pilot checklist](../tasks/todo.md)

## Recruitme.lk

One live Colombo category page contains 20 distinct IDs with displayed dates from 2017 through 2021. A 2018 Wayback replay returned 16 distinct IDs, and one replayed vacancy retained the date, Colombo location, and technical duties. The 2018, 2019, and 2021 live samples have detailed technical requirements, but the site shows inconsistencies between listing and detail text. Ten cards on the live listing share 12 December 2017. One separately checked 2017 ad displays that date alongside a July 2017 closing date. The publisher's terms restrict automated crawling and data aggregation. Exclude this source from automation and import unless the publisher authorizes the intended collection and use. [Publisher terms](https://recruitme.lk/privacy-policy) · [Colombo listing](https://recruitme.lk/software-engineering-jobs-in-colombo) · [2018 listing replay](https://web.archive.org/web/20181008090852id_/http://www.recruitme.lk:80/software-engineering-jobs-in-colombo) · [2018 detail replay](https://web.archive.org/web/20181018010618id_/http://www.recruitme.lk:80/vacancy/full-stack-developer-recruitmelk-colombo-1399) · [2017 date conflict](https://recruitme.lk/vacancy/trainee-tour-coordinator-inbound-company-name-withheld-colombo-colombo-03)

## Acceptance before merge

- Run a bounded pilot on this feature branch. Stage results outside the master and record total attempts, successful fetches, usable original dates and text, identity conflicts, repeats, source-month coverage, and exclusions. Preserve the original URL, evidence URL or document page, date source, and content hash for each staged record.
- Verify each supported path with offline fixtures, including absent captures, missing or conflicting dates, duplicate vacancy IDs, and redirects or denied requests. Maintain source delays and stop on access restrictions. Record reproducible live samples for the source and prove a repeat staging run yields the same identities.
- Review the source cohort and required evidence before proposing any merge to `main`. Keep partial text, public-sector notices, and ordinary private-sector portal ads identifiable so temporal comparisons can account for source differences.
