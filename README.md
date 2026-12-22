# Shared standards processor

Use `bin/process-standards` from this directory or the installed command on `PATH`. The executable resolves its own source path, including when linked. ARDORA lookup defaults to this processor and supports explicit archive and processor overrides.

Use the local archive first. Check status and freshness for the correct source document. Build into a fresh output directory because a build replaces the selected index. Keep `inet-standards` and `ardora-standards` separate from this tool. INET's standalone package retains a portable copy of the processor.

## Maritime and DTN editions

Install Poppler (`pdfinfo`, `pdftotext` and `pdftohtml`). Use the publisher PDF with the file name below. The processor checks its SHA-256 digest and uses the publisher's bookmarks to find headings in the extracted text. Every indexed label must have one matching line on its physical PDF page.

| PDF | Indexed pages | Example clause |
|---|---:|---|
| [itu-r-m2092-2.pdf](https://www.itu.int/rec/R-REC-M.2092-2-202602-I/en) | 159 | A3-4.3.6 |
| [itu-r-m1371-5.pdf](https://www.itu.int/rec/R-REC-M.1371-5-201402-S/en) | 148 | A2-3.3.7 |
| [itu-r-m1084-5.pdf](https://www.itu.int/rec/R-REC-M.1084-5-201203-I/en) | 14 | A4 |
| [itu-radio-regulations-2024-volume-2.pdf](https://search.itu.int/history/HistoryDigitalCollectionDocLibrary/1.49.48.en.102.pdf#page=332) | 332–337 only | 18 |
| [rfc9171.pdf](https://www.rfc-editor.org/rfc/rfc9171.pdf) | 53 | 5.6 |
| [rfc9174.pdf](https://www.rfc-editor.org/rfc/rfc9174.pdf) | 62 | 5.1.2 |

```bash
archive=$(realpath ../ardora-standards)
id=itu-r-m2092-2
scratch=$(mktemp -d)
args=(--standards-dir "$archive" --pdf "$archive/$id.pdf" --output "$scratch/index")
bin/process-standards build "${args[@]}"
bin/process-standards status "${args[@]}"
bin/process-standards get clause A3-4.3.6 --document "$id" --output "$scratch/index"
```

Check for a ready corpus, fresh extractor and fresh document. The Regulations profile always selects Appendix 18 and reports `partial` with 6 of 811 pages. Use `get clause`, `search` and `lint` for these six profiles. Add `--children --json` to `get` to list immediate children, then retrieve each by label. Tables, figures and unbookmarked subsections can sit inside a clause. Reference links and definitions are unavailable. Check the original PDF for symbols, columns and figures. A short parent heading can have substantial child sections.

## Verification

```bash
export INET_STANDARDS_CORPUS="$(realpath ../inet-standards)/processed/ieee"
export INET_STANDARDS_PAGES="$INET_STANDARDS_CORPUS/documents/ieee80211-2024/pages"
PYTHONPATH=python python3 -B -m unittest discover -s python/inet/standards -t python
python3 ../worktree-tools/sync-bundles.py
```

The [GitHub Actions workflow](.github/workflows/validate.yml) runs fixture-based processor and index integrity tests and checks the portable INET copy against pinned repositories. Checks requiring the local IEEE archive are skipped on GitHub. Use the commands above to include them locally.
