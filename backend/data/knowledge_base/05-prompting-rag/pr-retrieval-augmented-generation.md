# Retrieval-Augmented Generation (RAG)

## Layman Explanation
RAG is like giving an AI an open-book exam instead of making it answer purely from memory. Before answering your question, the system first fetches the most relevant pages from a trusted set of documents, hands those pages to the AI along with your question, and asks it to answer using that material — so the answer can be grounded in real, checkable sources instead of whatever the model happens to "remember."

## Technical Explanation
Retrieval-Augmented Generation (RAG) is an architecture that combines a retrieval system with a generative language model to produce responses grounded in an external knowledge source, rather than relying solely on knowledge baked into the model's weights during pretraining. A typical RAG pipeline has three stages: (1) **indexing** — source documents are split into smaller **chunks**, each converted into an embedding vector and stored in a vector database (or similar index); (2) **retrieval** — at query time, the user's question is itself embedded, and the most similar chunks are retrieved via nearest-neighbor search (often combined with metadata filtering or keyword-based hybrid search); (3) **generation** — the retrieved chunks are inserted into the LLM's prompt as context, alongside the original question, and the model generates an answer conditioned on that supplied context rather than (or in addition to) its parametric knowledge.

RAG addresses several core LLM limitations: it reduces **hallucination** by grounding answers in retrievable source text; it allows access to information the model was never trained on, including private, proprietary, or newly published content; and it enables **citations** — since the system knows exactly which chunks were retrieved, it can point back to specific source passages supporting a given claim, improving verifiability and trust. Chunking strategy matters significantly: chunks too large dilute relevance and waste context budget, while chunks too small may lack sufficient context to be useful or correctly interpreted in isolation; a common approach is to chunk along natural document boundaries (like sections or headings) rather than arbitrary fixed-length windows. RAG's quality is bottlenecked by retrieval: if the relevant information is never retrieved (a "retrieval miss"), no amount of generation quality can compensate, which is why retrieval evaluation (precision/recall of retrieved chunks) is treated as a first-class concern in production RAG systems, distinct from evaluating the final generated answer.

## Key Terms
- **Chunk**: a segment of a source document, small enough to embed and retrieve meaningfully, that RAG systems index and retrieve.
- **Retrieval**: the step of finding the most relevant stored chunks for a given query, typically via embedding similarity search.
- **Grounding**: constraining a model's generated answer to be based on specific supplied source material rather than unaided parametric knowledge.
- **Parametric knowledge**: information a model "knows" implicitly from its trained weights, as opposed to knowledge supplied externally at query time.
- **Retrieval miss**: a failure where the relevant source information exists in the corpus but is not retrieved for a given query, capping possible answer quality regardless of generation.

## Common Misconceptions
- "RAG fine-tunes the model on the retrieved documents." RAG does not update any model weights; retrieved text is simply inserted into the prompt as context for that single generation, with no persistent learning.
- "RAG guarantees the model's answer will be accurate and hallucination-free." RAG substantially reduces hallucination risk by supplying grounding context, but a model can still ignore, misread, or contradict the retrieved context in its answer; grounding reduces but does not eliminate the risk.
- "Adding RAG always improves answer quality, regardless of retrieval quality." If retrieval returns irrelevant or low-quality chunks, RAG can actually hurt output quality by distracting or misleading the model with unhelpful context — retrieval quality is the pipeline's bottleneck.
