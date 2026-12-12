# Monetary Policy Transmission Database — Layer 1 Corpus (v1)

*Released 2026-07-18. 28,583 documents, 283,585,065 words, 20 channels.*

A comprehensive, machine-readable corpus of official Federal Reserve
communication — speeches, statements, minutes, transcripts, testimony, reports,
and staff research — assembled for monetary-policy-transmission research.

## Files

| File | Description |
|------|-------------|
| `metadata.csv` | One row per document, 15 metadata fields (see dictionary). |
| `corpus.jsonl` | One JSON object per document: the same metadata plus a `text` field with the full document text. 28,353 of 28,583 documents carry text (the remainder are records for which no machine-readable text could be extracted). |
| `mptd-metadata.sqlite` | The metadata as a queryable SQLite `documents` table. |

## Data dictionary

- `doc_id` — stable unique identifier.
- `channel` — communication channel (see coverage table).
- `date` — document date (`YYYY-MM-DD`); for periodicals, the coverage/issue date.
- `title` — document title.
- `speaker` — attributed speaker, where applicable (normalized name).
- `speaker_role` — Chair, Vice Chair, Governor, or President, where applicable.
- `word_count` — token count of the extracted text.
- `source_url` — canonical URL of the original document.
- `source_format` — `html` or `pdf` (the original publication format).
- `fraser_url` — St. Louis Fed FRASER archive URL, where applicable.
- `document_group` — grouping key for multi-document releases (e.g. an FOMC meeting).
- `authors`, `abstract`, `publication_number`, `publication_series` — working-paper
  metadata (FEDS and IFDP series only).

## Coverage

| Channel | Documents | Words | Earliest | Latest |
|---------|----------:|------:|----------|--------|
| speeches | 9,449 | 26,888,916 | 1897-01-08 | 2026-07-15 |
| statement_of_condition | 5,773 | 14,126,918 | 1916-01-01 | 2026-07-09 |
| press_releases | 3,667 | 766,064 | 2006-01-03 | 2026-07-09 |
| feds | 2,369 | 35,516,099 | 1997-01-01 | 2026-07-07 |
| ifdp | 1,422 | 16,981,778 | 1971-08-01 | 2026-07-08 |
| greenbooks | 1,366 | 6,889,764 | 1964-06-17 | 2020-12-16 |
| bulletin | 1,081 | 117,032,995 | 1915-05-01 | 2022-01-01 |
| fomc_minutes | 877 | 6,703,224 | 1935-12-18 | 2026-06-17 |
| beige_book | 497 | 6,545,382 | 1970-05-26 | 2026-07-15 |
| testimony | 466 | 10,843,302 | 1978-04-10 | 2026-07-14 |
| bluebooks | 424 | 3,242,555 | 1965-11-02 | 2010-04-28 |
| fomc_transcripts | 422 | 16,401,096 | 1976-03-29 | 2020-12-16 |
| fomc_statements | 257 | 136,510 | 1994-02-04 | 2026-06-17 |
| memoranda | 118 | 2,858,137 | 1967-06-20 | 1976-03-16 |
| annual_reports | 111 | 16,126,451 | 1914-01-01 | 2024-01-01 |
| monetary_policy_reports | 98 | 1,199,476 | 1979-02-20 | 2026-07-10 |
| press_conferences | 95 | 801,616 | 2011-04-27 | 2026-06-17 |
| sep | 61 | 141,909 | 2011-04-27 | 2026-06-17 |
| financial_stability | 16 | 378,190 | 2018-11-01 | 2026-05-08 |
| longer_run_goals | 14 | 4,683 | 2012-01-25 | 2026-01-28 |

## Methodology

Documents were collected from federalreserve.gov and the St. Louis Fed's FRASER
archive with rate-limit and robots.txt compliance. Text was extracted from HTML
or from PDFs (with OCR fallback for scanned documents), then normalized to
repair character-encoding artifacts and strip residual website navigation.
Speaker names and roles were normalized across channels.

## Known limitations

- Text extracted from older scanned PDFs (largely pre-2000) may contain residual
  OCR errors.
- A small number of documents (230) have metadata but no
  machine-readable text (extraction failures on scanned or malformed sources).
- Dates for periodicals (e.g. Annual Reports, the Bulletin) are coverage dates,
  which can precede the publication/availability date.
- The original source PDFs are not included; each document's `source_url` and
  `fraser_url` link to the freely available original.

## License

Federal Reserve publications are works of the U.S. government and are in the
public domain. This compiled dataset is released under **CC BY 4.0** — you may
share and adapt it with attribution.

## Citation

> Harmon, D. (2026). *Monetary Policy Transmission Database — Layer 1 Corpus*
> (v1) [Data set]. When the Fed Speaks. https://whenthefedspeaks.com

(A DOI will be added on Zenodo deposit.)
