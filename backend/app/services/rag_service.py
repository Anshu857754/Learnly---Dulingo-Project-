"""RAG-grounded "why was I wrong" explanations.

Retrieval always happens against our own curated knowledge_chunks table via
pgvector cosine similarity -- this is what makes the explanation "grounded"
rather than the LLM freestyling. Generation (turning the retrieved excerpts
into a readable explanation) is the only part that can fail gracefully:

  1. Best case: LLM composes a short explanation citing the retrieved excerpts.
  2. LLM chain down: return the raw top excerpt verbatim, no rewrite -- the
     citation and grounding survive even though the prose isn't polished.
  3. Embedding/pgvector unavailable: fall back to a plain keyword (ILIKE)
     match on the concept's own document.
  4. Nothing found at all: return None -- the frontend simply hides the
     explanation card rather than showing an error.

Pure LLM freestyle (no retrieval at all) is never used -- an ungrounded
explanation is worse than no explanation for a learning app.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.concept import Concept
from app.models.knowledge import KnowledgeChunk, KnowledgeDocument
from app.schemas.rag import RagExplanation, RagExplanationLLMResult, RagSource
from app.services.embeddings import embed_text
from app.services.language import ANSWER_LANGUAGE_NOTE, normalize, response_instruction
from app.services.llm_client import LLMAllModelsFailedError, chat_completion_structured

TOP_K = 3
EXCERPT_MAX_CHARS = 400

RAG_SYSTEM_PROMPT = (
    "You explain why a learner's answer was wrong, grounded ONLY in the numbered excerpts "
    "provided below. Cite excerpts inline as [1], [2], etc. Do not introduce facts that are "
    "not present in the excerpts. Keep it to 2-4 sentences."
)


def _rag_system_prompt(language: str) -> str:
    """The knowledge base is English, and stays English -- retrieval quality is
    what makes the explanation grounded, so it is not worth translating the
    corpus. Only the prose we generate follows the learner's language, and the
    excerpt citations shown underneath remain in their original English."""
    return f"{RAG_SYSTEM_PROMPT} {ANSWER_LANGUAGE_NOTE} {response_instruction(language)}"


def _keyword_fallback(db: Session, concept: Concept) -> RagExplanation | None:
    chunk_and_title = db.execute(
        select(KnowledgeChunk, KnowledgeDocument.title)
        .join(KnowledgeDocument, KnowledgeDocument.id == KnowledgeChunk.document_id)
        .where(KnowledgeChunk.concept_id == concept.id)
        .order_by(KnowledgeChunk.chunk_index.asc())
        .limit(1)
    ).first()
    if chunk_and_title is None:
        return None

    chunk, title = chunk_and_title
    excerpt = chunk.content[:EXCERPT_MAX_CHARS]
    return RagExplanation(
        text=excerpt,
        sources=[RagSource(document_title=title, excerpt=excerpt, concept_slug=concept.slug)],
    )


def explain_why(
    db: Session, concept: Concept, question: str, user_wrong_answer: str, language: str = "en"
) -> RagExplanation | None:
    language = normalize(language)
    query_text = f"{concept.title}: {question}\nLearner's incorrect answer: {user_wrong_answer}"

    try:
        query_embedding = embed_text(query_text)
        rows = db.execute(
            select(KnowledgeChunk, KnowledgeDocument.title)
            .join(KnowledgeDocument, KnowledgeDocument.id == KnowledgeChunk.document_id)
            .where(KnowledgeChunk.concept_id == concept.id)
            .order_by(KnowledgeChunk.embedding.cosine_distance(query_embedding))
            .limit(TOP_K)
        ).all()
    except Exception:
        # pgvector/embedding pipeline unavailable -- degrade to keyword match
        return _keyword_fallback(db, concept)

    if not rows:
        return None

    sources = [
        RagSource(document_title=title, excerpt=chunk.content[:EXCERPT_MAX_CHARS], concept_slug=concept.slug)
        for chunk, title in rows
    ]
    context = "\n\n".join(f"[{i + 1}] ({title}) {chunk.content}" for i, (chunk, title) in enumerate(rows))

    user_prompt = (
        f"Concept: {concept.title}\n"
        f"Question: {question}\n"
        f"Learner's incorrect answer: {user_wrong_answer}\n\n"
        f"Excerpts:\n{context}"
    )

    try:
        parsed, _model_used = chat_completion_structured(_rag_system_prompt(language), user_prompt, RagExplanationLLMResult)
        text = parsed.text
    except LLMAllModelsFailedError:
        # generation failed, but retrieval succeeded -- surface the raw top chunk
        text = rows[0][0].content[:EXCERPT_MAX_CHARS]

    return RagExplanation(text=text, sources=sources)
