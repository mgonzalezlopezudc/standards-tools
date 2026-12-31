# Shared standards processor

Use `bin/process-standards` from this directory or the installed command on `PATH`. The executable resolves its own source path, including when linked. ARDORA lookup defaults to this processor and supports explicit archive and processor overrides.

## Project archives

The four sibling directories `inet-standards`, `ardora-standards`, `rodas-standards` and `MIoT-standards` each hold independent originals under `source/<organization>/` and indexes under `processed/<organization>/`. Consult each archive's `CATALOG.md` for the index and document ID. ARDORA keeps one index per edition within the organization directory.

Run `bin/process-standards check-archive ../MIoT-standards` to check every source against the local manifests, extractor versions and artifacts. The command fails if any source lacks a full, current index. It also checks files outside the registered profiles, which ordinary build discovery skips. A matching digest verifies the edition's bytes. Consult the original for figures, equations, tables and interpretation.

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
PYTHONPATH=python python3 -B -m unittest discover -s python/inet/standards -t python
python3 ../worktree-tools/sync-bundles.py
```

The [GitHub Actions workflow](.github/workflows/validate.yml) runs fixture-based processor and index integrity tests and checks the portable INET copy against pinned repositories. Checks requiring the local IEEE archive are skipped on GitHub. Use the commands above to include them locally.
