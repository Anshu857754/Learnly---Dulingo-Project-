# Vector Databases

## Layman Explanation
A vector database is a specialized storage system built to answer "what's similar to this?" instead of "what exactly matches this?" Rather than looking up an exact word like a regular database, you give it a numeric fingerprint (embedding) of something — a sentence, an image — and it quickly finds the other stored items whose fingerprints are closest to it, even if the words used are completely different.

## Technical Explanation
A vector database is a data store purpose-built to index and query high-dimensional embedding vectors efficiently, returning the items whose vectors are most similar to a query vector — a task known as **nearest-neighbor search**. A naive approach, **exact k-nearest-neighbor (k-NN) search**, computes the distance between the query vector and every stored vector, which is accurate but scales linearly with dataset size and becomes too slow for large collections (millions+ vectors) at low latency.

To scale, vector databases use **Approximate Nearest Neighbor (ANN)** indexing algorithms, which trade a small amount of accuracy for dramatically faster query times. Common ANN approaches include **HNSW (Hierarchical Navigable Small World)** graphs, which build a multi-layered graph structure enabling fast greedy-search traversal toward nearby vectors, and **IVF (Inverted File Index)** methods, which partition the vector space into clusters and only search the most relevant clusters for a given query. Similarity is typically measured via cosine similarity, dot product, or Euclidean distance, and the choice must match how the embeddings were trained to behave. Beyond raw similarity search, production vector databases typically support **metadata filtering** (restricting search to a subset of items matching certain attributes, e.g., "only documents from this concept"), hybrid search (combining vector similarity with traditional keyword/BM25 search), and CRUD operations on stored vectors. Popular implementations include dedicated vector databases (Pinecone, Qdrant, Weaviate, Milvus) as well as vector-search extensions added to general-purpose databases, such as the `pgvector` extension for PostgreSQL, which is a common, lower-operational-overhead choice when an application already relies on Postgres for its primary data.

## Key Terms
- **Nearest-neighbor search**: finding the stored vectors closest to a given query vector by some distance/similarity metric.
- **Approximate Nearest Neighbor (ANN)**: indexing algorithms that trade small accuracy losses for large speed gains versus exact search, essential at scale.
- **HNSW**: a graph-based ANN indexing algorithm that enables fast approximate similarity search via layered navigable graphs.
- **Metadata filtering**: restricting a vector search to items matching certain non-vector attributes (e.g., category, date, source document).
- **pgvector**: a PostgreSQL extension adding vector storage and similarity search capability to a standard relational database.

## Common Misconceptions
- "Vector search always returns exact, guaranteed-best matches." Most production vector databases use approximate nearest-neighbor algorithms for speed at scale, which occasionally miss the true closest match in exchange for much faster queries — an intentional, tunable trade-off.
- "A vector database replaces the need for a regular relational database entirely." Vector databases (or vector extensions) are usually used alongside, not instead of, traditional structured storage — metadata, relationships, and transactional data are often still better served by a relational or document database, sometimes the very same one via an extension like pgvector.
- "Any similarity metric (cosine, dot product, Euclidean) will give equally good results for any embedding model." The appropriate similarity metric depends on how the embedding model was trained; using a mismatched metric can silently degrade retrieval quality even though the search still runs and returns results.
