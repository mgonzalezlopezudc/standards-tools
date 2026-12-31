# Shared standards processor

Use `bin/process-standards` from this directory or the installed command on `PATH`. The executable resolves its own source path, including when linked. ARDORA lookup defaults to this processor and supports explicit archive and processor overrides.

## Project archives

The four sibling directories `inet-standards`, `ardora-standards`, `rodas-standards` and `MIoT-standards` each hold independent originals under `source/<organization>/` and indexes under `processed/<organization>/`. Consult each archive's `CATALOG.md` for the index and document ID. ARDORA keeps one index per edition within the organization directory.

Run `bin/process-standards check-archive ../MIoT-standards` to check every source against the local manifests, extractor versions and artifacts. The command fails if any source lacks a full, current index. It also checks files outside the registered profiles, which ordinary build discovery skips. A matching digest verifies the edition's bytes. Consult the original for figures, equations, tables and interpretation.

### Look up repeated IEEE labels

With an explicit document ID, `get` can locate reviewed headings missing
from the canonical hierarchy. For example, the first command finds a
clause in 802.11be-2024 whose number also appears in a diagram. The second
selects the later of two headings on the same page in 802.11-2024.

```sh
index=../rodas-standards/processed/ieee
bin/process-standards get clause 36.3.13 --document ieee80211be-2024 --output "$index"
bin/process-standards get clause 8.3.5.17.3 --document ieee80211-2024 --output "$index" --occurrence 2 --context 180
```

If several headings remain, omitting `--occurrence` lists the choices
and exits with an error. Numbering starts at 1 in source order. Table or
checklist continuations share the preceding heading's number for that label.
JSON results of type `reviewed-heading` provide verified heading spans only.
Check the full passage in the original. Hierarchy queries and
`check-clauses` still require canonical nodes.

For citations to repeated labels, `refs` reports `reviewed-heading` when
the source offset, edition text and heading review match. The JSON
`target` contains the heading spans and occurrence number, and
`target_node_id` stays null. To trace the citations back, use
`referenced-by` with the same occurrence number.

```sh
bin/process-standards refs clause AH.3.1 --document ieee80211be-2024 --output "$index"
bin/process-standards referenced-by figure AH-10 --document ieee80211be-2024 --occurrence 1 --output "$index"
```

These queries leave stored reference records and lint counts unchanged.
When the embedded destination conflicts with the prose, the outgoing
reference stays unresolved. Inspect `heading_candidates.prose` and
`heading_candidates.pdf_link` in the JSON result. Neither candidate
counts as an incoming edge.

The INET and RODAS archives share the reviews for IEEE 802.11-2020,
802.11-2024, 802.11be-2024 and 802.1Q-2022. In the RODAS IEEE index,
use `--occurrence 1` or `--occurrence 2` for IEEE 802.3-2022 clauses
30.12.3.1.24 through 30.12.3.1.31 and 45.2.7.11.9.

The INET IEEE index also covers the following labels. Page numbers count
from the PDF cover.

| Edition | Label | Lookup |
| --- | --- | --- |
| 802.11-2012 | Clause 6.3.42.2 and subclauses .1 through .4 | Occurrence 1 is the request on page 320. Occurrence 2 is the confirmation on page 321. |
| 802.11-2012 | Clauses 11.5.9.3 and 18 | Omit `--occurrence` to reach pages 1326 and 1681, respectively. |
| 802.11ax-2021 | Table 9-277 | Occurrence 1 covers power units on page 162. Occurrence 2 covers the power count on page 164. |
| 802.11e-2005 | Clauses 7.2.3.4 and 9.9.2.1 | Omit `--occurrence` to reach pages 58 and 108, respectively. |

```sh
index=../inet-standards/processed/ieee
bin/process-standards get table 9-277 --document ieee80211ax-2021 --output "$index" --occurrence 2
bin/process-standards get clause 18 --document ieee80211-2012 --output "$index"
```

Each review requires a full extraction matching the source digest and ordered
candidate metadata. `lint --json` retains the raw diagnostics and adds
`heading_review` to matching findings. Its `occurrence` is null for prose,
diagram labels and references within table cells. No index rebuild is needed.

### Choose the GTK definition in IEEE 802.11-2020

The group temporal key (GTK) appears in two definitions. Use occurrence 1
for clause 3.1 on PDF page 163 or occurrence 2 for clause 3.2 on page 184.
Omitting the selector lists both choices. The INET and RODAS indexes
support the same commands.

```sh
index=../rodas-standards/processed/ieee
bin/process-standards define 'group temporal key (GTK)' --document ieee80211-2020 --occurrence 1 --output "$index"
bin/process-standards get definition 'group temporal key (GTK)' --document ieee80211-2020 --occurrence 2 --output "$index" --json
```

Each `reviewed-definition` result contains the complete paragraph, its
source locator and its occurrence number. The processor checks the full
edition fingerprint and the selected paragraph hash. The two entries
remain separate, so neither has a canonical definition ID. The original
ambiguity remains visible in `lint`.

### Search every extracted page

Use `bin/process-standards get` for a known structural node. When a heading
is ambiguous, split across lines or absent from the publisher outline,
search pages directly. Some front matter and unnumbered passages also lie
outside the structural nodes.

```bash
bin/standards-pages ../rodas-standards --search 27.3.11.7.3 --document ieee80211-2024
bin/standards-pages ../rodas-standards --search "transport protocol" --limit 5 --json
bin/standards-pages ../rodas-standards
```

Search returns the physical or logical page number, the index directory,
a character span and a short excerpt. Pass the span to `process-standards get`
with the returned directory under the archive root as `--output`. A dotted
identifier matches adjacent tokens. Separate words can occur anywhere on
the same page. Confirm the heading and any diagrams against the original.
Keep excerpts and the search database private.

After updating an organization index, run
`bin/standards-pages ARCHIVE --build`. This checks the source archive, builds
a temporary SQLite full-text index and verifies it before replacing
`processed/pages.sqlite`. It includes each full edition once, preserving
ARDORA's separate six-page Appendix 18 lookup. Blank pages retain their
positions. Running without flags verifies the existing page index.
`standards-inventory --archive` also validates it when present.

### Index public evidence

ARDORA, RODAS and MIoT keep public records under
`doc/project/evidence/standard/<family>/<edition>/`. Use lowercase identifiers
such as `rfc/rfc9171`, `itu/r-m1371-6` and `3gpp/ts-38212-v16.14.0`.
Use the publisher or series familiar to readers. The archive path can use a
different name. For instance, RFC originals live under `source/ietf/`.

* Record each original and processed index in `sources.csv` with columns
  `document_id,source,manifest,source_sha256,pages`. Both paths are relative
  to the project archive. Use `all` or one-based page selections such as
  `332-337`. Keep separate rows for different extractions of the same original.
* Add `catalog.md` for selected statements and `requirements.csv` or
  `requirements/*.csv` for the project's register entries. The project's
  reading guide explains which files are generated and where verdicts live.
* Record processor-declared amendments in `dependencies.csv` with columns
  `document_id,relation,target` and relation `amends`. Use `interpretations.md`
  to point readers to scope decisions and open questions.

From this checkout, run the following checks. The first uses public files
alone. The second verifies every archive pin and exports available clause,
table, figure and equation locations into a new directory. It omits source
text. An empty set of locations produces no file for that category.

```bash
bin/standards-inventory ../rodas
bin/standards-inventory ../rodas --archive ../rodas-standards --locations ../rodas/out/standard-locations
```

Use `--write` after reviewing changes to refresh `index.md` and `inventory.csv`.
It leaves the edition files and private archive untouched. Use each project's
register checks to verify the meaning and completeness of the requirement rows.

### Rebuild one organization

A build replaces its output. Use a fresh directory, then inspect the status and the source list before replacing an archive index. Discovery recognizes registered filenames in a single organization, the source directory or the whole archive. Use one explicit `--source` per file for a subset.

```bash
archive=$(realpath ../MIoT-standards)
scratch=$(mktemp -d)
bin/process-standards build --standards-dir "$archive/source/ietf" --output "$scratch/ietf"
bin/process-standards status --standards-dir "$archive/source/ietf" --output "$scratch/ietf"
bin/process-standards get clause 4.2 --document rfc7252 --output "$scratch/ietf"
```

The additional editions listed in `python/inet/standards/editions.py` support full-text search and `get page NUMBER` for nonempty pages. PDFs use physical pages, RFC text uses form feeds, and HTML uses one logical page. Numbered headings and bookmarks supply clause labels where available. Supporting code and unnumbered reference material use page search. These profiles omit inferred cross-references. The text editions of RFCs 9171 and 9174 use IDs ending in `-text` so they can coexist with the PDFs.

## Automotive communications

Building IEEE 1588-2019 together with IEEE 802.1AS-2020 enables the
automotive heading and citation reviews. A reviewed qualifier applies
only at its recorded offset in the matching extracted text. An undated
reference without a declared base remains a candidate. The combined
index also distinguishes the 802.11be-2024 Data field heading on PDF
page 814 from the diagram on page 684.

For a disputed citation, `refs --json` can include a `citation_review`
with a verdict, evidence in `note`, indexed `passages` and any `unavailable`
node IDs. For example, IEEE 802.1AS-2020 Cor 1 amends the reference
to 6.3.3.2 in clause 12.5.1.2. That citation receives a `corrigendum`
verdict while the similar note in 12.5.1.4.5 receives only `related`
context. An `open` verdict leaves the intended destination uncertain.
The printed citation stays unresolved and creates no reverse link.

IEEE citations to NIST SP 800-56A Rev. 2, the 2004 POSIX time zone
definition and ISO/IEC 7498-1:1994 use the sibling `nist`, `opengroup`
and `iso` indexes. A missing sibling leaves the printed citation unresolved.
The POSIX source covers only Chapter 8. Rebuilding the ISO scan requires
the archive's digest-checked `transcriptions/iso/isoiec7498-1-1994.txt`.

The ETSI index uses the published headings of EN 302 571 V2.1.1,
TR 103 300-1 V2.3.1 and TS 103 300-2 V2.3.1 to resolve qualified
citations. An undated citation with multiple indexed versions requires
an edition check.

For ETSI EN 303 797 clauses 4.2 and 4.3.5, `refs` and `referenced-by`
join four reviewed citations across sibling `etsi` and `ieee` indexes.
The JSON results identify both indexes. Standalone exports and lint
counts remain local to each organization. GeoNetworking references to
Part 4-1 without a release list the available candidates. Confirm the
applicable release before citing it.

Use `rodas-standards` for RODAS and `inet-standards` for INET. The ETSI index combines ITS PDFs, ASN.1 modules and 5G specifications. Each index lists its sources in `corpus.json`.

```bash
archive=$(realpath ../rodas-standards)
bin/process-standards get clause 8.6.8.4 --document ieee8021q-2022 --output "$archive/processed/ieee"
bin/process-standards get table F.1 --document etsi-ts-103324-v2.1.1 --output "$archive/processed/etsi"
bin/process-standards define SREM --document asn1-srem-pdu-descriptions-v2.3.1 --output "$archive/processed/etsi"
bin/process-standards search PRS_SOMEIP_00941 --document autosar-someip-r22-11 --output "$archive/processed/autosar"
bin/process-standards search SWS_Dcm_00438 --document autosar-dcm-r24-11 --output "$archive/processed/autosar"
bin/process-standards search SWS_DoIP_00331 --document autosar-doip-r24-11 --output "$archive/processed/autosar"
bin/process-standards search SWS_CanTp_00315 --document autosar-cantp-r24-11 --output "$archive/processed/autosar"
```

The processor indexes amendments and corrigenda separately. For AUTOSAR,
use bookmarks for clause navigation and search for requirement IDs. The
unversioned Service Discovery file is R21-11. Select `autosar-someip-sd-r22-11`
to pair it with the R22-11 protocol. Each reviewed ASN.1 module occupies
one logical page. Use `define` with the release-specific document ID to
distinguish the CPM and infrastructure versions of a shared type.

### LIN and 5G NR

Use `processed/lin` for LIN 2.2A and `processed/etsi` for the
Release 16 PDFs. These indexes follow numbered publisher bookmarks, so
tables and figures appear within their clauses. Check the PDF for formulas
and full headings where bookmarks abbreviate them.

```bash
archive=$(realpath ../rodas-standards)
bin/process-standards get clause 2.3.1.5 --document lin-2.2a --output "$archive/processed/lin"
bin/process-standards get clause 10.2A --document etsi-ts-138213-v16.11.0 --output "$archive/processed/etsi"
bin/process-standards get clause 8.1.4 --document etsi-ts-138214-v16.11.0 --output "$archive/processed/etsi"
bin/process-standards get clause 5.22.1.3.1a --document etsi-ts-138321-v16.13.0 --output "$archive/processed/etsi"
```

## Maritime and DTN editions

Install Poppler (`pdfinfo`, `pdftotext` and `pdftohtml`). Use the publisher PDF with the file name below. The processor checks its SHA-256 digest and uses the publisher's bookmarks to find headings in the extracted text. MSC.593(111) has only blank-page bookmarks, so its reviewed outline uses the nine numbered sections of the annex. Every indexed label must have one matching line on its physical PDF page.

| PDF | Indexed pages | Example clause |
|---|---:|---|
| [itu-r-m2092-2.pdf](https://www.itu.int/rec/R-REC-M.2092-2-202602-I/en) | 159 | A3-4.3.6 |
| [itu-r-m1371-5.pdf](https://www.itu.int/rec/R-REC-M.1371-5-201402-S/en) | 148 | A2-3.3.7 |
| [itu-r-m1084-5.pdf](https://www.itu.int/rec/R-REC-M.1084-5-201203-I/en) | 14 | A4 |
| [itu-radio-regulations-2024-volume-2.pdf](https://search.itu.int/history/HistoryDigitalCollectionDocLibrary/1.49.48.en.102.pdf#page=332) | 332–337 only | 18 |
| [rfc9171.pdf](https://www.rfc-editor.org/rfc/rfc9171.pdf) | 53 | 5.6 |
| [rfc9174.pdf](https://www.rfc-editor.org/rfc/rfc9174.pdf) | 62 | 5.1.2 |
| [rfc9172.pdf](https://www.rfc-editor.org/rfc/rfc9172.pdf) | 35 | 3 |
| [rfc9173.pdf](https://www.rfc-editor.org/rfc/rfc9173.pdf) | 51 | A.4 |
| [rfc9713.pdf](https://www.rfc-editor.org/rfc/rfc9713.pdf) | 5 | 2 |
| [rfc9758.pdf](https://www.rfc-editor.org/rfc/rfc9758.pdf) | 26 | 4 |
| [imo-msc-593-111.pdf](https://wwwcdn.imo.org/localresources/en/KnowledgeCentre/IndexofIMOResolutions/MSCResolutions/MSC.593(111).pdf) | 7 | 2 |

```bash
archive=$(realpath ../ardora-standards)
id=itu-r-m2092-2
scratch=$(mktemp -d)
args=(--standards-dir "$archive" --pdf "$archive/source/itu/$id.pdf" --output "$scratch/index")
bin/process-standards build "${args[@]}"
bin/process-standards status "${args[@]}"
bin/process-standards get clause A3-4.3.6 --document "$id" --output "$scratch/index"
```

Check for a ready corpus, fresh extractor and fresh document. The default Regulations profile selects Appendix 18 and reports `partial` with 6 of 811 pages for ARDORA’s `rr18` lookup. Build this PDF separately with `--pages 1-811` for the full edition in `processed/itu/full-volume`. Use `get clause`, `search` and `lint` for these profiles. Add `--children --json` to `get` to list immediate children, then retrieve each by label. Tables, figures and unbookmarked subsections can sit inside a clause. Reference links and definitions are unavailable. Check the original PDF for symbols, columns and figures. A short parent heading can have substantial child sections.

To verify several sample clauses in one process, repeat `--clause SOURCE INDEX DOCUMENT LABEL`. Each lookup checks the source, index, extractor and page coverage. The command prints the node IDs in order after all lookups succeed.

```bash
bin/process-standards check-clauses \
    --clause "$archive/source/itu/$id.pdf" "$scratch/index" "$id" A3-4.3.6 \
    --clause "$archive/source/ietf/rfc9171.pdf" "$archive/processed/ietf/rfc9171" rfc9171 5.6
```

## RFC Editor text for acoustic models

Use the original text with `--source` in place of `--pdf` for build and status. For example, set `id=rfc791` above and pass `--source "$archive/source/ietf/$id.txt"`. The index covers numbered sections and full text. Page numbers count form-feed sections from one, including front matter. RFC 791 printed page 25 is physical page 31. The manifest retains its existing page field names.

| Source | Pages | Example clause |
|---|---:|---|
| [rfc791.txt](https://www.rfc-editor.org/rfc/rfc791.txt) | 51 | 3.2 |
| [rfc1122.txt](https://www.rfc-editor.org/rfc/rfc1122.txt) | 116 | 3.2.1.3 |
| [rfc3561.txt](https://www.rfc-editor.org/rfc/rfc3561.txt) | 37 | 10 |
| [rfc3626.txt](https://www.rfc-editor.org/rfc/rfc3626.txt) | 75 | 3.3 |
| [rfc8259.txt](https://www.rfc-editor.org/rfc/rfc8259.txt) | 16 | 4 |

## Verification

```bash
export INET_STANDARDS_CORPUS="$(realpath ../inet-standards)/processed/ieee"
export INET_STANDARDS_PAGES="$INET_STANDARDS_CORPUS/documents/ieee80211-2024/pages"
export RODAS_STANDARDS_CORPUS="$(realpath ../rodas-standards)/processed/ieee"
PYTHONPATH=python python3 -B -m unittest discover -s python/inet/standards -t python
python3 -B -m unittest discover -s tests
python3 ../worktree-tools/sync-bundles.py
```

The [GitHub Actions workflow](.github/workflows/validate.yml) runs fixture-based processor and index integrity tests and checks the portable INET copy against pinned repositories. Checks requiring the local IEEE archive are skipped on GitHub. Use the commands above to include them locally.

## Compare conformance records

Use `bin/standards-conformance PROJECT` with an ARDORA, RODAS or MIoT
checkout. It first checks the edition inventory and runs the project's own
register checks. These commands read the current worktree and do not start a
simulation. Run them on a trusted local checkout.

```bash
bin/standards-conformance ../rodas --export ../rodas/out/conformance-register.csv
bin/standards-conformance ../ardora
bin/standards-conformance ../MIoT
bin/standards-conformance ../ardora ../rodas ../MIoT --export ../rodas/out/combined.csv
```

By default the command checks `doc/project/evidence/conformance/status.md`.
Use `--write` to refresh it. The optional CSV export requires a new file.
Each entry has one row even if it cites multiple editions. Keep the project
as part of the identity when combining exports.

| Dimension | How to read the export |
| --- | --- |
| Identity | ARDORA uses a decision ID. MIoT uses catalog and requirement ID. RODAS uses profile, original reference, locator, role and obligation. |
| Sources | `editions` lists the bound directories. A pin identifies a document. Use `standards-inventory --archive` to verify its bytes. RODAS tracks unpinned editions in `standard/missing-sources.csv`. |
| Applicability | Selected covers a mapped or in-scope behavior. Conditional, optional, outside, informative and undetermined retain separate meanings. An optional feature can still have execution evidence. |
| Evidence | Observations, claims, examples and related leads retain their original strength. A related lead alone supplies no execution link. |
| Execution | `run_records` identifies historical evidence. ARDORA uses campaign observations. RODAS uses matrix history, including changes to inputs. MIoT matches the current example file against the SHA-256 digest recorded with the run. A matching file can contain more than one assertion. |
| Verdict | Only an explicit assessment supplies verified or partial status. Missing includes unsupported capabilities. Unassessed covers every other open or excluded case. Use `local_status` and `notes` for the original distinction. |

For MIoT, review 57 includes offline comparisons and uses its inventory for
source hashes. Review 60 records revised script results against a separate
manifest. From review 60 onward, native tables record both modes together.
Later `checks.csv` and `scripts.csv` tables pair debug and release by review,
table, revision when supplied, file and digest. A missing mode leaves that
pair unlinked. For review 61, `sender.csv` records offline analysis of
archived captures. Match the checker through the review's claim ID and the
originating fixture through its peer table. Both source hashes must match.
Pair only the same scenario, raw setting, seed, decoder and capture digest.
The export retains the outcomes, including failures. It does
not infer a common build or a requirement verdict from matching files.

Verification depth belongs to a scoped pass. Maintain `conformance/depth.csv`
with the profile, scope, target, achieved level and relative evidence link.
Use the five levels from INET's *Derive tests from a standard* guide or
`undeclared` where no level has been assigned. Keep previous branches and
builds separate from live assessments. Counts of passed tests cannot assign
a depth level.

## Validate project evidence in GitHub Actions

ARDORA, RODAS and MIoT can call the [shared workflow](.github/workflows/validate-project.yml)
from their own verification workflows. Add this job under `jobs`, replacing
`FULL_COMMIT_SHA` with the published 40-character commit ID of the reviewed
`standards-tools` revision that contains the workflow.

```yaml
jobs:
  standards:
    permissions:
      contents: read
    uses: mgonzalezlopezudc/standards-tools/.github/workflows/validate-project.yml@FULL_COMMIT_SHA
```

The workflow checks out the caller's event revision and uses the
[workflow identity](https://docs.github.com/en/actions/reference/workflows-and-actions/contexts#job-context)
to load the tools from the same commit as the reusable workflow. This
requires GitHub.com. The job runs `standards-tools/bin/standards-conformance project`
on a fresh Ubuntu runner. It needs no secrets, private archive or simulator.
Because the validator runs Python from the calling project, use ordinary
`pull_request` and `push` events and keep the job read-only.

Commit the project's edition tables, register checks, depth declarations
and generated summaries before enabling the job. A stale inventory, failed
project check or outdated summary fails the job. Reproduce the failure
locally with `bin/standards-conformance PATH_TO_PROJECT`. Review the
underlying records before refreshing generated files. Verify archive bytes
separately with `bin/standards-inventory PATH_TO_PROJECT --archive PATH_TO_ARCHIVE`.
