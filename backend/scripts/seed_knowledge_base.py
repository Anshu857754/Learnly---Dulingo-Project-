"""Seed KnowledgeDocument/KnowledgeChunk rows from the knowledge-base markdown files.

Reads every `backend/data/knowledge_base/**/*.md` file (one per concept, filename
without extension == concept slug), upserts a KnowledgeDocument per concept, and
chunks it by its four fixed H2 sections (Layman Explanation, Technical
Explanation, Key Terms, Common Misconceptions), embedding each chunk with
`app.services.embeddings.embed_texts`.

Idempotent: re-running deletes and re-inserts a document's chunks and updates
the document in place, rather than duplicating rows.

Run from `backend/` with:
    python -m scripts.seed_knowledge_base
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from app.db import SessionLocal
from app.models.concept import Concept
from app.models.knowledge import KnowledgeChunk, KnowledgeDocument
from app.services.embeddings import embed_texts

KB_ROOT = Path(__file__).resolve().parent.parent / "data" / "knowledge_base"

# Fixed section order used for deterministic chunk_index assignment. Every doc
# is expected to contain exactly these four H2 headings, in this order.
EXPECTED_SECTIONS = [
    "Layman Explanation",
    "Technical Explanation",
    "Key Terms",
    "Common Misconceptions",
]

H1_RE = re.compile(r"^#\s+(.+?)\s*$", re.MULTILINE)
H2_SPLIT_RE = re.compile(r"^##\s+(.+?)\s*$\n", re.MULTILINE)


@dataclass
class ParsedDoc:
    title: str
    sections: list[tuple[str, str]]  # (heading, body) in file order


def parse_markdown(text: str) -> ParsedDoc:
    """Parse a knowledge-base markdown file into its H1 title and H2 sections."""
    h1_match = H1_RE.search(text)
    title = h1_match.group(1).strip() if h1_match else ""

    # re.split with a capturing group keeps the captured heading text as the
    # elements between the surrounding body text: [preamble, h1, body1, h2, body2, ...]
    parts = H2_SPLIT_RE.split(text)
    sections: list[tuple[str, str]] = []
    # parts[0] is everything before the first "## " heading (the H1 + preamble).
    for i in range(1, len(parts), 2):
        heading = parts[i].strip()
        body = parts[i + 1].strip() if i + 1 < len(parts) else ""
        sections.append((heading, body))

    return ParsedDoc(title=title, sections=sections)


def find_markdown_files() -> list[Path]:
    return sorted(KB_ROOT.glob("**/*.md"))


def main() -> None:
    files = find_markdown_files()
    if not files:
        print(f"No markdown files found under {KB_ROOT}")
        return

    session = SessionLocal()
    docs_created = 0
    docs_updated = 0
    docs_skipped = 0
    chunks_written = 0

    try:
        for path in files:
            slug = path.stem
            concept = session.query(Concept).filter(Concept.slug == slug).one_or_none()
            if concept is None:
                print(f"WARNING: no Concept found for slug '{slug}' ({path}) - skipping")
                docs_skipped += 1
                continue

            text = path.read_text(encoding="utf-8")
            parsed = parse_markdown(text)

            if len(parsed.sections) != len(EXPECTED_SECTIONS):
                print(
                    f"WARNING: '{slug}' has {len(parsed.sections)} H2 sections, "
                    f"expected {len(EXPECTED_SECTIONS)} {EXPECTED_SECTIONS} - skipping"
                )
                docs_skipped += 1
                continue
            found_headings = [heading for heading, _ in parsed.sections]
            if found_headings != EXPECTED_SECTIONS:
                print(
                    f"WARNING: '{slug}' section headings {found_headings} don't match "
                    f"expected order {EXPECTED_SECTIONS} - skipping"
                )
                docs_skipped += 1
                continue

            title = parsed.title or concept.title

            document = (
                session.query(KnowledgeDocument)
                .filter(KnowledgeDocument.concept_id == concept.id)
                .one_or_none()
            )
            if document is None:
                document = KnowledgeDocument(
                    concept_id=concept.id,
                    title=title,
                    content=text,
                    version=1,
                )
                session.add(document)
                docs_created += 1
            else:
                document.title = title
                document.content = text
                document.version = (document.version or 1) + 1
                docs_updated += 1

            session.flush()  # ensure document.id is available

            # Delete any pre-existing chunks for this document before re-inserting.
            session.query(KnowledgeChunk).filter(
                KnowledgeChunk.document_id == document.id
            ).delete()

            chunk_bodies = [body for _, body in parsed.sections]
            print(f"Embedding {slug} ({len(chunk_bodies)} chunks)...")
            embeddings = embed_texts(chunk_bodies)

            for index, ((heading, body), embedding) in enumerate(
                zip(parsed.sections, embeddings)
            ):
                session.add(
                    KnowledgeChunk(
                        document_id=document.id,
                        concept_id=concept.id,
                        chunk_index=index,
                        section_heading=heading,
                        content=body,
                        token_count=len(body.split()),
                        embedding=embedding,
                    )
                )
                chunks_written += 1

            session.commit()

        print("Seed summary:")
        print(f"  Documents: {docs_created} created, {docs_updated} updated, {docs_skipped} skipped")
        print(f"  Chunks written: {chunks_written}")
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    main()
