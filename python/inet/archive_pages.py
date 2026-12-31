"""Archive-wide page search, independent of reviewed structural node boundaries."""

import hashlib
import json
import re
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from standards.corpus import sha256_file
from standards.index import _fts_query, _snippet

VERSION = "standards-pages-1"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def documents(root):
    """Only complete editions enter archive-wide search. Keep scoped lookups separate."""
    docs = {}
    for manifest in sorted((root / "processed").rglob("corpus.json")):
        data = json.loads(manifest.read_text(encoding="utf-8"))
        for doc in data["documents"]:
            if doc["extracted_pdf_pages"] is not None:
                continue
            key = doc["document_id"]
            if key in docs:
                raise ValueError(f"Duplicate full document {key}")
            folder = manifest.parent.relative_to(root)
            text = f"documents/{key}/text.txt"
            source = Path(doc["source_path"]).relative_to(root)
            docs[key] = (str(folder), str(source), doc["source_sha256"], doc["pdf_page_count"],
                         data["artifact_sha256"][text])
    sources = {str(path.relative_to(root)) for path in (root / "source").rglob("*") if not path.is_dir()}
    if not docs or sources != {entry[1] for entry in docs.values()}:
        raise ValueError("Full indexes and source files differ. Run process-standards check-archive.")
    return docs


def page_rows(root, docs):
    for key, (folder, _, _, count, expected) in docs.items():
        directory = root / folder / "documents" / key
        raw = (directory / "text.txt").read_bytes()
        if digest(raw) != expected:
            raise ValueError(f"Stale text for {key}")
        text = raw.decode("utf-8")
        offset = 0
        for number in range(1, count + 1):
            page = (directory / "pages" / f"page-{number:06d}.txt").read_text(encoding="utf-8")
            end = offset + len(page)
            if text[offset:end] != page or (number < count and text[end:end + 1] != "\f"):
                raise ValueError(f"Page {number} differs from canonical text for {key}")
            yield (key, number, offset, end), page
            offset = end + 1
        if offset != len(text) + 1:
            raise ValueError(f"Page count mismatch for {key}")


def signature(docs):
    return digest(json.dumps(docs, sort_keys=True).encode())


def create(db, root, docs):
    db.executescript("""
        CREATE TABLE metadata(version TEXT, inputs TEXT);
        CREATE TABLE pages(id INTEGER PRIMARY KEY, document TEXT, page INTEGER, start INTEGER,
                           stop INTEGER, UNIQUE(document, page));
        CREATE VIRTUAL TABLE search USING fts5(body, content='');
    """)
    db.execute("INSERT INTO metadata VALUES (?,?)", (VERSION, signature(docs)))
    for fields, body in page_rows(root, docs):
        row = db.execute("INSERT INTO pages(document,page,start,stop) VALUES (?,?,?,?)", fields)
        db.execute("INSERT INTO search(rowid,body) VALUES (?,?)", (row.lastrowid, body))
    db.execute("INSERT INTO search(search) VALUES ('integrity-check')")
    db.commit()


def check_inputs(db, docs):
    if db.execute("SELECT version,inputs FROM metadata").fetchall() != [(VERSION, signature(docs))]:
        raise ValueError("Page index is stale. Verify the archive and rebuild with --build.")


def verify(db, root, docs):
    check_inputs(db, docs)
    if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
        raise ValueError("Failed SQLite integrity check")
    count = sum(item[3] for item in docs.values())
    if db.execute("SELECT count(*) FROM search").fetchone()[0] != count:
        raise ValueError("Incorrect page search row count")
    indexed = db.execute("SELECT document,page,start,stop FROM pages JOIN search ON id=search.rowid ORDER BY id")
    for expected_id, (saved, (expected, body)) in enumerate(zip(indexed, page_rows(root, docs), strict=True), 1):
        if saved != expected:
            raise ValueError(f"Page mapping differs for {expected[:2]}")
        # Exercise the actual postings even for pages outside every named node.
        word = re.search(r"(?<!\w)[A-Za-z0-9]{4,}(?!\w)", body)
        if word:
            hit = db.execute("SELECT 1 FROM search WHERE search MATCH ? AND rowid=?",
                             (f'"{word[0]}"', expected_id)).fetchone()
            if not hit:
                raise ValueError(f"Missing search term on {expected[:2]}")
    # FTS5's own integrity command requires a writable connection.
    with closing(sqlite3.connect(":memory:")) as copy:
        db.backup(copy)
        copy.execute("INSERT INTO search(search) VALUES ('integrity-check')")


def lookup(db, root, docs, query, document, limit):
    check_inputs(db, docs)
    if document is not None and document not in docs:
        raise ValueError(f"Unknown document {document}")
    # A stale source could introduce a new match, so check even documents
    # without hits. Page and structure verification belongs to the archive check.
    for key in ([document] if document is not None else docs):
        _, source, expected, _, _ = docs[key]
        if sha256_file(root / source) != expected:
            raise ValueError(f"Changed source for {key}. Run process-standards check-archive.")
    match, tokens = _fts_query(query)
    # A dotted identifier must match adjacent tokens in order. With AND, a
    # page containing each of the separate numbers can outrank the heading.
    if len(query.split()) == 1 and len(tokens) > 1:
        match = '"' + query.replace('"', '""') + '"'
        tokens = [query]
    sql = """SELECT document,page,start,stop FROM search JOIN pages ON id=search.rowid
             WHERE search MATCH ? AND (? IS NULL OR document=?)
             ORDER BY rank,document,page LIMIT ?"""
    checked = {}
    for key, number, start, stop in db.execute(sql, (match, document, document, limit)):
        folder, _, _, _, text_hash = docs[key]
        path = root / folder / "documents" / key
        if key not in checked:
            raw = (path / "text.txt").read_bytes()
            if digest(raw) != text_hash:
                raise ValueError(f"Changed input for {key}. Run process-standards check-archive.")
            checked[key] = raw.decode("utf-8")
        page = path / "pages" / f"page-{number:06d}.txt"
        body = page.read_text(encoding="utf-8")
        if checked[key][start:stop] != body:
            raise ValueError(f"Stale page {page}")
        yield dict(document=key, page=number, output=folder, locator=f"{key}@{start}:{stop}",
                   snippet=_snippet(body, tokens))


def check_pages(root):
    path = root / "processed/pages.sqlite"
    docs = documents(root)
    with closing(sqlite3.connect(path.as_uri() + "?immutable=1", uri=True)) as db:
        verify(db, root, docs)


def publish(root, docs, path):
    if path.is_symlink():
        raise ValueError(f"Refusing to replace linked page index {path}")
    if path.exists():
        with closing(sqlite3.connect(path.as_uri() + "?immutable=1", uri=True)) as db:
            if db.execute("SELECT version FROM metadata").fetchall() != [(VERSION,)]:
                raise ValueError(f"Unrecognized database {path}")
    with tempfile.TemporaryDirectory(dir=path.parent, prefix=".pages-") as work:
        candidate = Path(work) / path.name
        candidate.touch(mode=0o600)
        with closing(sqlite3.connect(candidate)) as db:
            create(db, root, docs)
            verify(db, root, docs)
        if documents(root) != docs:
            raise ValueError("Archive changed during indexing")
        candidate.replace(path)
