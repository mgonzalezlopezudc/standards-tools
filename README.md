# Shared standards processor

Use `bin/inet_process_standards` from this directory or the installed command in `~/bin`. The executable resolves its own source path, including when linked. ARDORA lookup defaults to this processor and supports explicit archive and processor overrides.

Use the local archive first. Check status and freshness for the correct source document. Build into a fresh output directory because a build replaces the selected index. Keep `inet-standards` and `ardora-standards` separate from this tool. INET's standalone package retains a portable copy of the processor.

```bash
export INET_STANDARDS_CORPUS="$HOME/workspace/inet-standards/processed/ieee"
export INET_STANDARDS_PAGES="$INET_STANDARDS_CORPUS/documents/ieee80211-2024/pages"
PYTHONPATH=python python3 -B -m unittest discover -s python/inet/standards -t python
python3 ../worktree-tools/sync-bundles.py
```

The [GitHub Actions workflow](.github/workflows/validate.yml) runs fixture-based processor and index integrity tests and checks the portable INET copy against pinned repositories. Checks requiring the local IEEE archive are skipped on GitHub. Use the commands above to include them locally.
