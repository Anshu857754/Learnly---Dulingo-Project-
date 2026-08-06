# RNNs and LSTMs

## Layman Explanation
A recurrent neural network reads a sequence one piece at a time — like reading a sentence word by word — while keeping a running memory of what it has seen so far, so each new word is understood in the context of everything before it. An LSTM is a smarter version of that memory that's better at deciding what to remember for a long time and what to forget quickly, the way you might remember the main plot of a book chapters later while forgetting a throwaway line from page two.

## Technical Explanation
A **Recurrent Neural Network (RNN)** processes sequential data (text, time series, audio) by maintaining a **hidden state** that is updated at each time step: at step `t`, the network combines the current input `x_t` with the previous hidden state `h_{t-1}` to produce a new hidden state `h_t`, which carries information forward to subsequent steps. This lets an RNN, in principle, use context from arbitrarily far back in the sequence. In practice, plain ("vanilla") RNNs suffer badly from the **vanishing gradient problem**: when backpropagating error through many time steps (backpropagation through time), gradients shrink multiplicatively at each step and become negligibly small, so the network effectively cannot learn dependencies spanning more than a handful of steps.

The **Long Short-Term Memory (LSTM)** architecture was designed specifically to fix this. It introduces a separate **cell state** that acts as a more stable long-term memory channel, along with three learned **gates** — the forget gate (deciding what to discard from the cell state), the input gate (deciding what new information to add), and the output gate (deciding what to expose as the hidden state) — each implemented as a sigmoid-activated layer producing values between 0 and 1 that control how much information flows through. Because the cell state is updated mostly additively (rather than through repeated multiplication at every step), gradients can flow backward through many time steps with much less decay, allowing LSTMs to learn dependencies over hundreds of steps where vanilla RNNs fail after a handful. A simpler and slightly cheaper alternative, the **GRU (Gated Recurrent Unit)**, merges some of these gates and often performs comparably. RNNs and LSTMs dominated sequence modeling until the transformer architecture, which handles long-range dependencies more effectively and parallelizes far better, largely superseded them for most large-scale text and speech tasks.

## Key Terms
- **Hidden state**: the RNN's evolving internal summary of the sequence seen so far, updated at every time step.
- **Vanishing gradient problem**: gradients shrinking to near-zero as they're backpropagated through many time steps, preventing learning of long-range dependencies.
- **Cell state**: the LSTM's long-term memory channel, updated mostly additively to preserve information over long sequences.
- **Gate**: a learned sigmoid-activated mechanism in an LSTM/GRU controlling how much information flows into, out of, or is discarded from memory.
- **Backpropagation through time**: applying backpropagation to an RNN by "unrolling" it across time steps and treating each step like a layer.

## Common Misconceptions
- "LSTMs completely eliminate the vanishing gradient problem." LSTMs greatly mitigate it via the additive cell-state pathway, allowing much longer effective context than vanilla RNNs, but very long sequences can still be challenging — this is one reason transformers with attention became preferred for very long contexts.
- "RNNs process a whole sequence at once, like a CNN scanning an image." RNNs are inherently sequential: each time step depends on the previous hidden state, so steps must be processed largely in order, which also makes RNNs harder to parallelize than transformers.
- "LSTMs and RNNs are now obsolete and never used." They remain reasonable, cheaper choices for many smaller-scale or streaming/low-latency sequence tasks; transformers have displaced them mainly at the large-scale, long-context end of the spectrum.
