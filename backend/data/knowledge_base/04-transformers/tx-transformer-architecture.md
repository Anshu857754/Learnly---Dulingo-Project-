# The Transformer Architecture

## Layman Explanation
A transformer is the blueprint behind most modern AI language models. It reads an entire sentence at once (rather than word-by-word like older models), and repeatedly uses the attention mechanism to figure out how every word relates to every other word, layering that understanding up through many stages until it can predict, generate, or classify text impressively well.

## Technical Explanation
Introduced in the 2017 paper "Attention Is All You Need," the **Transformer** is a neural network architecture built entirely around the attention mechanism, dispensing with the recurrence of RNNs entirely. Because it processes all tokens of a sequence simultaneously rather than step-by-step, it parallelizes far better on modern hardware (GPUs/TPUs) and captures long-range dependencies more directly.

The original architecture has two stacks: an **encoder**, which processes the input sequence into contextual representations (used for tasks like translation-source encoding or, standalone, for models like BERT), and a **decoder**, which generates output tokens one at a time, attending both to its own previous outputs (via masked/causal self-attention, which prevents looking at future tokens) and to the encoder's output (via cross-attention). Each encoder or decoder layer combines a self-attention sub-layer with a position-wise **feed-forward network** (a small MLP applied independently to each token's representation), with **residual connections** (adding a sub-layer's input to its output) and **layer normalization** around each sub-layer to stabilize training in deep stacks. Since attention itself has no inherent sense of token order (it treats input as an unordered set of vectors), transformers add **positional encodings** to token embeddings so the model can distinguish "the dog bit the man" from "the man bit the dog."

Modern large language models typically use only one half of this design: **decoder-only** architectures (e.g., the GPT family, Llama) stack only masked self-attention decoder blocks and are trained to predict the next token, which is sufficient for both understanding and generation tasks at scale; **encoder-only** architectures (e.g., BERT) are used for representation/classification tasks without generation. Encoder-decoder ("sequence-to-sequence") transformers remain common for tasks with a clear input-to-output mapping, like translation or summarization (e.g., T5).

## Key Terms
- **Encoder**: a transformer stack that converts an input sequence into contextual representations, without generating new tokens.
- **Decoder**: a transformer stack that generates output tokens one at a time, using masked self-attention plus (optionally) cross-attention to an encoder.
- **Residual connection**: adding a layer's input directly to its output, helping gradients flow through very deep networks.
- **Positional encoding**: information added to token embeddings so the model can distinguish token order, since attention alone is order-agnostic.
- **Causal (masked) self-attention**: self-attention restricted so a token can only attend to itself and earlier tokens, enabling autoregressive generation.

## Common Misconceptions
- "All transformer-based LLMs use both an encoder and a decoder." Most modern generative LLMs (the GPT family, Llama, Claude, etc.) are decoder-only; the encoder-decoder design from the original paper is mainly retained for specific sequence-to-sequence tasks like translation.
- "Transformers process tokens strictly in order, one at a time, like an RNN." During training and for a full forward pass, transformers process all input tokens in parallel; sequential, one-token-at-a-time processing only happens during autoregressive generation, where each new token depends on previously generated ones.
- "Positional encoding is optional since attention already captures relationships between tokens." Without positional information, attention treats the input as an unordered set — "dog bites man" and "man bites dog" would look identical to the self-attention mechanism without some form of positional signal.
