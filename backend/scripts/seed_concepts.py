"""Seed the 6 units, 23 concepts, and their prerequisite edges.

Idempotent: safe to re-run. Existing rows are matched by `slug` and updated
in place rather than re-inserted, so this can be run as part of every deploy.

Run from `backend/` with:
    python -m scripts.seed_concepts
"""

from __future__ import annotations

from app.db import SessionLocal
from app.models.concept import Concept, ConceptPrerequisite
from app.models.unit import Unit

# --------------------------------------------------------------------------
# Units (sort_order matches the `<sort_order>-<unit-slug>` directory naming
# used for the knowledge-base markdown files).
# --------------------------------------------------------------------------
UNITS: list[dict] = [
    {
        "slug": "foundations",
        "title": "Foundations of Machine Learning",
        "description": (
            "Core ML vocabulary and ideas: what learning from data means, the "
            "supervised/unsupervised split, how to honestly evaluate a model, "
            "and how models actually improve via loss and gradient descent."
        ),
        "sort_order": 1,
    },
    {
        "slug": "neural-nets",
        "title": "Neural Networks",
        "description": (
            "From a single perceptron to trainable multilayer networks: "
            "activations, backpropagation, and regularization techniques like "
            "dropout that keep networks from overfitting."
        ),
        "sort_order": 2,
    },
    {
        "slug": "dl-architectures",
        "title": "Deep Learning Architectures",
        "description": (
            "Specialized architectures beyond the plain feedforward network: "
            "CNNs for grid-like data, RNNs/LSTMs for sequences, and embeddings "
            "as the shared vector-space representation underlying both."
        ),
        "sort_order": 3,
    },
    {
        "slug": "transformers",
        "title": "Transformers",
        "description": (
            "The architecture behind modern LLMs: tokenization, the attention "
            "mechanism, the full transformer block, and how models move from "
            "pretraining to task-specific fine-tuning."
        ),
        "sort_order": 4,
    },
    {
        "slug": "prompting-rag",
        "title": "Prompting and Retrieval-Augmented Generation",
        "description": (
            "Getting reliable behavior out of an LLM without training it "
            "further: prompt engineering, few-shot/chain-of-thought, vector "
            "search, RAG pipelines, and grounding answers to reduce hallucination."
        ),
        "sort_order": 5,
    },
    {
        "slug": "agents-eval",
        "title": "Agents, Evaluation, and Safety",
        "description": (
            "Building LLM systems that act (tool-using agents), measuring "
            "whether they're actually good (evaluation and LLM-as-judge), and "
            "keeping their behavior aligned with what users and operators want."
        ),
        "sort_order": 6,
    },
]

# --------------------------------------------------------------------------
# Concepts. difficulty_base rises from 1 (first concept in a unit) toward
# 2-3 later in the unit, and drifts slightly upward across later units,
# reflecting the curriculum getting harder overall. Kept within 1-5.
# --------------------------------------------------------------------------
CONCEPTS: list[dict] = [
    # foundations
    {
        "slug": "ml-what-is-ml",
        "unit_slug": "foundations",
        "title": "What Is Machine Learning?",
        "summary": "What machine learning is, how it differs from rule-based programming, and where it fits within AI.",
        "difficulty_base": 1,
        "sort_order": 1,
    },
    {
        "slug": "ml-supervised-unsupervised",
        "unit_slug": "foundations",
        "title": "Supervised vs. Unsupervised Learning",
        "summary": "The distinction between learning from labeled data versus finding structure in unlabeled data.",
        "difficulty_base": 1,
        "sort_order": 2,
    },
    {
        "slug": "ml-train-test-overfitting",
        "unit_slug": "foundations",
        "title": "Train/Test Splits and Overfitting",
        "summary": "Why we hold out data to evaluate models honestly, and how overfitting/underfitting show up.",
        "difficulty_base": 2,
        "sort_order": 3,
    },
    {
        "slug": "ml-loss-gradient-descent",
        "unit_slug": "foundations",
        "title": "Loss Functions and Gradient Descent",
        "summary": "How a loss function scores model error, and how gradient descent uses it to improve parameters.",
        "difficulty_base": 2,
        "sort_order": 4,
    },
    # neural-nets
    {
        "slug": "nn-perceptron",
        "unit_slug": "neural-nets",
        "title": "The Perceptron",
        "summary": "The single artificial neuron: weighted sums, bias, and the limits of linear separability.",
        "difficulty_base": 1,
        "sort_order": 1,
    },
    {
        "slug": "nn-activation-functions",
        "unit_slug": "neural-nets",
        "title": "Activation Functions",
        "summary": "Why non-linear activations like ReLU and softmax are essential for a network's expressive power.",
        "difficulty_base": 2,
        "sort_order": 2,
    },
    {
        "slug": "nn-backpropagation",
        "unit_slug": "neural-nets",
        "title": "Backpropagation",
        "summary": "How the chain rule lets a network efficiently compute gradients for every parameter at once.",
        "difficulty_base": 2,
        "sort_order": 3,
    },
    {
        "slug": "nn-regularization-dropout",
        "unit_slug": "neural-nets",
        "title": "Regularization and Dropout",
        "summary": "Techniques like weight decay and dropout that fight overfitting in neural networks.",
        "difficulty_base": 3,
        "sort_order": 4,
    },
    # dl-architectures
    {
        "slug": "dl-cnns",
        "unit_slug": "dl-architectures",
        "title": "Convolutional Neural Networks (CNNs)",
        "summary": "How convolution, filters, and pooling let networks learn hierarchical visual features efficiently.",
        "difficulty_base": 2,
        "sort_order": 1,
    },
    {
        "slug": "dl-rnns-lstm",
        "unit_slug": "dl-architectures",
        "title": "RNNs and LSTMs",
        "summary": "Sequential processing with hidden state, the vanishing gradient problem, and how LSTMs fix it.",
        "difficulty_base": 3,
        "sort_order": 2,
    },
    {
        "slug": "dl-embeddings-vector-space",
        "unit_slug": "dl-architectures",
        "title": "Embeddings and Vector Space",
        "summary": "How learned dense vectors represent meaning geometrically, enabling similarity-based reasoning.",
        "difficulty_base": 3,
        "sort_order": 3,
    },
    # transformers
    {
        "slug": "tx-tokenization",
        "unit_slug": "transformers",
        "title": "Tokenization",
        "summary": "How raw text is broken into subword tokens that a language model actually operates on.",
        "difficulty_base": 2,
        "sort_order": 1,
    },
    {
        "slug": "tx-attention-mechanism",
        "unit_slug": "transformers",
        "title": "The Attention Mechanism",
        "summary": "How queries, keys, and values let every token directly attend to every other token.",
        "difficulty_base": 3,
        "sort_order": 2,
    },
    {
        "slug": "tx-transformer-architecture",
        "unit_slug": "transformers",
        "title": "The Transformer Architecture",
        "summary": "The full encoder/decoder transformer block, and why most modern LLMs are decoder-only.",
        "difficulty_base": 3,
        "sort_order": 3,
    },
    {
        "slug": "tx-pretraining-finetuning",
        "unit_slug": "transformers",
        "title": "Pretraining and Fine-Tuning",
        "summary": "How next-token pretraining builds general competence, and fine-tuning/RLHF specialize it.",
        "difficulty_base": 4,
        "sort_order": 4,
    },
    # prompting-rag
    {
        "slug": "pr-prompt-engineering-basics",
        "unit_slug": "prompting-rag",
        "title": "Prompt Engineering Basics",
        "summary": "How prompt structure, system messages, and specificity shape an LLM's output quality.",
        "difficulty_base": 2,
        "sort_order": 1,
    },
    {
        "slug": "pr-few-shot-cot",
        "unit_slug": "prompting-rag",
        "title": "Few-Shot Prompting and Chain-of-Thought",
        "summary": "Using in-context examples and step-by-step reasoning to improve LLM task performance.",
        "difficulty_base": 2,
        "sort_order": 2,
    },
    {
        "slug": "pr-vector-databases",
        "unit_slug": "prompting-rag",
        "title": "Vector Databases",
        "summary": "How approximate nearest-neighbor indexes like HNSW make embedding similarity search scalable.",
        "difficulty_base": 3,
        "sort_order": 3,
    },
    {
        "slug": "pr-retrieval-augmented-generation",
        "unit_slug": "prompting-rag",
        "title": "Retrieval-Augmented Generation (RAG)",
        "summary": "How retrieval, chunking, and grounded generation combine to reduce hallucination and cite sources.",
        "difficulty_base": 3,
        "sort_order": 4,
    },
    {
        "slug": "pr-hallucination-grounding",
        "unit_slug": "prompting-rag",
        "title": "Hallucination and Grounding",
        "summary": "Why LLMs confidently fabricate facts, and how grounding and citations mitigate the risk.",
        "difficulty_base": 3,
        "sort_order": 5,
    },
    # agents-eval
    {
        "slug": "ag-llm-agents-tool-use",
        "unit_slug": "agents-eval",
        "title": "LLM Agents and Tool Use",
        "summary": "How agents call external tools and loop through reasoning, action, and observation (ReAct).",
        "difficulty_base": 3,
        "sort_order": 1,
    },
    {
        "slug": "ag-evaluation-llm-as-judge",
        "unit_slug": "agents-eval",
        "title": "Evaluation and LLM-as-Judge",
        "summary": "How to evaluate open-ended LLM output quality, including using an LLM as an automated judge.",
        "difficulty_base": 4,
        "sort_order": 2,
    },
    {
        "slug": "ag-safety-alignment-basics",
        "unit_slug": "agents-eval",
        "title": "Safety and Alignment Basics",
        "summary": "What it means for a model to be helpful, honest, and harmless, and how alignment is pursued in practice.",
        "difficulty_base": 4,
        "sort_order": 3,
    },
]

# --------------------------------------------------------------------------
# Prerequisite edges: (concept_slug, prerequisite_slug)
# --------------------------------------------------------------------------
PREREQUISITES: list[tuple[str, str]] = [
    ("ml-supervised-unsupervised", "ml-what-is-ml"),
    ("ml-train-test-overfitting", "ml-supervised-unsupervised"),
    ("ml-loss-gradient-descent", "ml-train-test-overfitting"),
    ("nn-perceptron", "ml-loss-gradient-descent"),
    ("nn-activation-functions", "nn-perceptron"),
    ("nn-backpropagation", "nn-activation-functions"),
    ("nn-regularization-dropout", "nn-backpropagation"),
    ("dl-cnns", "nn-backpropagation"),
    ("dl-rnns-lstm", "nn-backpropagation"),
    ("dl-embeddings-vector-space", "nn-regularization-dropout"),
    ("tx-tokenization", "dl-embeddings-vector-space"),
    ("tx-attention-mechanism", "dl-embeddings-vector-space"),
    ("tx-attention-mechanism", "dl-rnns-lstm"),
    ("tx-transformer-architecture", "tx-attention-mechanism"),
    ("tx-transformer-architecture", "tx-tokenization"),
    ("tx-pretraining-finetuning", "tx-transformer-architecture"),
    ("pr-prompt-engineering-basics", "tx-pretraining-finetuning"),
    ("pr-few-shot-cot", "pr-prompt-engineering-basics"),
    ("pr-vector-databases", "dl-embeddings-vector-space"),
    ("pr-retrieval-augmented-generation", "pr-vector-databases"),
    ("pr-retrieval-augmented-generation", "pr-prompt-engineering-basics"),
    ("pr-hallucination-grounding", "pr-retrieval-augmented-generation"),
    ("ag-llm-agents-tool-use", "pr-few-shot-cot"),
    ("ag-llm-agents-tool-use", "pr-retrieval-augmented-generation"),
    ("ag-evaluation-llm-as-judge", "pr-hallucination-grounding"),
    ("ag-safety-alignment-basics", "ag-evaluation-llm-as-judge"),
]


def seed_units(session) -> tuple[dict[str, int], int, int]:
    """Upsert units, matching by slug. Returns (slug -> id map, created, existed)."""
    created = 0
    existed = 0
    slug_to_id: dict[str, int] = {}

    existing = {u.slug: u for u in session.query(Unit).all()}
    for data in UNITS:
        unit = existing.get(data["slug"])
        if unit is None:
            unit = Unit(
                slug=data["slug"],
                title=data["title"],
                description=data["description"],
                sort_order=data["sort_order"],
            )
            session.add(unit)
            created += 1
        else:
            unit.title = data["title"]
            unit.description = data["description"]
            unit.sort_order = data["sort_order"]
            existed += 1

    session.flush()  # assign IDs to newly-created units
    for unit in session.query(Unit).all():
        slug_to_id[unit.slug] = unit.id

    return slug_to_id, created, existed


def seed_concepts(session, unit_slug_to_id: dict[str, int]) -> tuple[dict[str, int], int, int]:
    """Upsert concepts, matching by slug. Returns (slug -> id map, created, existed)."""
    created = 0
    existed = 0
    slug_to_id: dict[str, int] = {}

    existing = {c.slug: c for c in session.query(Concept).all()}
    for data in CONCEPTS:
        unit_id = unit_slug_to_id[data["unit_slug"]]
        concept = existing.get(data["slug"])
        if concept is None:
            concept = Concept(
                unit_id=unit_id,
                slug=data["slug"],
                title=data["title"],
                summary=data["summary"],
                difficulty_base=data["difficulty_base"],
                sort_order=data["sort_order"],
            )
            session.add(concept)
            created += 1
        else:
            concept.unit_id = unit_id
            concept.title = data["title"]
            concept.summary = data["summary"]
            concept.difficulty_base = data["difficulty_base"]
            concept.sort_order = data["sort_order"]
            existed += 1

    session.flush()  # assign IDs to newly-created concepts
    for concept in session.query(Concept).all():
        slug_to_id[concept.slug] = concept.id

    return slug_to_id, created, existed


def seed_prerequisites(session, concept_slug_to_id: dict[str, int]) -> tuple[int, int]:
    """Upsert prerequisite edges. Returns (created, existed)."""
    created = 0
    existed = 0

    existing_pairs = {
        (row.concept_id, row.prerequisite_concept_id)
        for row in session.query(ConceptPrerequisite).all()
    }

    for concept_slug, prereq_slug in PREREQUISITES:
        concept_id = concept_slug_to_id[concept_slug]
        prereq_id = concept_slug_to_id[prereq_slug]
        if (concept_id, prereq_id) in existing_pairs:
            existed += 1
            continue
        session.add(
            ConceptPrerequisite(
                concept_id=concept_id,
                prerequisite_concept_id=prereq_id,
            )
        )
        created += 1

    return created, existed


def main() -> None:
    session = SessionLocal()
    try:
        unit_ids, units_created, units_existed = seed_units(session)
        concept_ids, concepts_created, concepts_existed = seed_concepts(session, unit_ids)
        prereqs_created, prereqs_existed = seed_prerequisites(session, concept_ids)

        session.commit()

        print("Seed summary:")
        print(f"  Units:          {units_created} created, {units_existed} already existed")
        print(f"  Concepts:       {concepts_created} created, {concepts_existed} already existed")
        print(f"  Prerequisites:  {prereqs_created} created, {prereqs_existed} already existed")
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    main()
