# Supervised vs. Unsupervised Learning

## Layman Explanation
Supervised learning is like studying with an answer key: you practice on questions where you already know the correct answer, so you can check yourself and improve. Unsupervised learning is more like being handed a big pile of photos with no labels at all and being asked to sort them into groups that seem to belong together, purely based on what looks similar.

## Technical Explanation
**Supervised learning** trains a model on labeled data: each training example is a pair `(x, y)`, an input and its correct output. The model learns a mapping from `x` to `y` by minimizing the difference between its predictions and the true labels, measured by a loss function. Common supervised tasks are **classification** (predicting a discrete category, like spam vs. not-spam) and **regression** (predicting a continuous value, like a house price).

**Unsupervised learning** trains on unlabeled data: only inputs `x` are available, with no target `y`. The model instead looks for structure inherent in the data itself — grouping similar points together (**clustering**, e.g., k-means), reducing data to fewer dimensions while preserving structure (**dimensionality reduction**, e.g., PCA), or estimating the underlying data distribution. There is no "correct answer" to check against, so success is judged by internal metrics (like cluster cohesion) or downstream usefulness rather than prediction accuracy.

A related middle ground is **self-supervised learning**, where labels are automatically derived from the data itself (e.g., predicting the next word in a sentence, or a masked-out word). This is how most large language models are pretrained: no human-labeled dataset is required, because the "label" at each position is just the next token in naturally occurring text, yet the model still learns from a supervised-style loss.

## Key Terms
- **Label**: the known correct output associated with a training input in supervised learning.
- **Classification**: predicting a discrete category label for an input.
- **Regression**: predicting a continuous numeric value for an input.
- **Clustering**: grouping unlabeled data points by similarity without predefined categories.
- **Self-supervised learning**: a technique where labels are automatically generated from the input data itself (e.g., next-word prediction).

## Common Misconceptions
- "Unsupervised learning has no notion of correctness at all." It doesn't have ground-truth labels, but it still optimizes a well-defined objective (like minimizing within-cluster distance); "no labels" is not the same as "no objective."
- "Self-supervised learning is a third completely separate category unrelated to supervised learning." Mechanically, self-supervised learning uses the same supervised-style loss functions and optimization; what differs is only where the labels come from.
- "Supervised learning always needs a human to hand-label every example." Labels can also come from existing structured data, logs, or automated heuristics — the defining feature is that a target output exists, not who produced it.
