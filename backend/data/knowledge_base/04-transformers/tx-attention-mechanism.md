# The Attention Mechanism

## Layman Explanation
Attention lets a model figure out, for each word it's processing, which other words in the sentence it should focus on to understand it correctly. If you read "the trophy didn't fit in the suitcase because it was too big," attention is what helps a model figure out that "it" most likely refers to the trophy, not the suitcase, by directly looking back at both candidates and weighing which one fits better.

## Technical Explanation
The attention mechanism computes, for each element in a sequence, a weighted combination of all other elements, where the weights reflect how relevant each other element is to the current one — regardless of distance between them. This is a major departure from RNNs, which can only access earlier context indirectly, through a hidden state compressed and decayed over many sequential steps.

The dominant formulation is **scaled dot-product attention**, using three learned linear projections of each token's embedding: a **Query (Q)**, a **Key (K)**, and a **Value (V)**. For a given token, its query vector is compared (via dot product) against every token's key vector to produce relevance scores; these scores are scaled by `1/√d_k` (to keep gradients stable as dimensionality grows) and passed through softmax to produce attention weights that sum to 1. The token's output is then the weighted sum of all tokens' value vectors using those weights. This is computed for every token in parallel, in matrix form: `Attention(Q, K, V) = softmax(QK^T / √d_k) V`.

**Self-attention** applies this within a single sequence (each token attends to other tokens in the same input), while **cross-attention** lets one sequence attend to a different sequence (e.g., a decoder attending to an encoder's outputs, as in translation). **Multi-head attention** runs several independent attention computations ("heads") in parallel, each with its own learned Q/K/V projections, allowing different heads to specialize in capturing different types of relationships (e.g., syntactic vs. coreference patterns); their outputs are concatenated and linearly combined. Because every token can directly attend to every other token in a single step, attention captures long-range dependencies far more directly than RNNs, at the cost of computation and memory that scale quadratically with sequence length.

## Key Terms
- **Query, Key, Value (Q/K/V)**: three learned projections of each token used to compute attention: queries are compared against keys to produce weights applied to values.
- **Self-attention**: attention where a sequence attends to itself, letting each token gather context from every other token in the same sequence.
- **Multi-head attention**: running several attention computations in parallel with separate learned projections, each potentially specializing in different relationship types.
- **Attention weights**: the softmax-normalized relevance scores determining how much each token contributes to another token's output.
- **Quadratic complexity**: attention's computational/memory cost grows with the square of sequence length, since every token compares against every other token.

## Common Misconceptions
- "Attention is just a fancy weighted average with no learned components." The Query, Key, and Value projections are all learned parameters, so what gets attended to and how strongly is itself learned from data during training, not fixed or hand-designed.
- "Multi-head attention means the model looks at multiple sentences at once." Multi-head refers to running multiple parallel attention computations over the same input, each potentially learning to focus on different types of relationships, not processing multiple separate inputs.
- "Self-attention can only look at earlier tokens, like an RNN's memory." Basic self-attention has no inherent directional limit — it can look both backward and forward in a sequence; directionality (e.g., only attending to earlier tokens) is a deliberate architectural choice called causal masking, used specifically in autoregressive decoders.
