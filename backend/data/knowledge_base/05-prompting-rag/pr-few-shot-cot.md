# Few-Shot Prompting and Chain-of-Thought

## Layman Explanation
Few-shot prompting means showing the AI a couple of worked examples before asking your real question, the way you might show someone one or two solved homework problems before asking them to solve a similar one themselves. Chain-of-thought means asking the AI to "think out loud" step by step rather than blurting out a final answer immediately — much like a student showing their work on a math test, which usually leads to fewer careless mistakes.

## Technical Explanation
**Few-shot prompting** provides a small number of example input-output pairs directly within the prompt before the actual query, letting the model infer the desired task, format, and style purely from those in-context examples, without any weight updates. This is often called **in-context learning**: the model conditions its next-token predictions on the pattern established by the examples. **Zero-shot** prompting provides no examples (instructions only); **one-shot** provides exactly one; **few-shot** typically provides a handful (roughly 2-10). Few-shot prompting is especially useful for constraining output format or demonstrating an unusual or ambiguous task that instructions alone might not fully specify, though it consumes context-window tokens and its benefit can plateau or even reverse if examples are poorly chosen or too numerous.

**Chain-of-thought (CoT) prompting** asks the model to produce intermediate reasoning steps before its final answer (e.g., "let's think step by step"), rather than jumping directly to a conclusion. Because LLMs generate output autoregressively — each token conditioned on all previous tokens, including ones the model itself just generated — explicit intermediate reasoning steps become part of the context that later tokens (including the final answer) can condition on. This measurably improves performance on tasks requiring multi-step reasoning, arithmetic, or logic, where jumping straight to an answer is more error-prone. CoT can be elicited via explicit instruction alone (zero-shot CoT) or by including few-shot examples that themselves demonstrate step-by-step reasoning before their answers (few-shot CoT), often yielding the strongest results. Modern "reasoning" models extend this idea by being explicitly trained to generate extensive internal reasoning before answering, rather than relying purely on prompting to elicit it.

## Key Terms
- **In-context learning**: a model inferring a task's pattern from examples given directly in the prompt, without any weight updates.
- **Few-shot prompting**: including a handful of example input-output pairs in the prompt to demonstrate the desired task/format.
- **Chain-of-thought (CoT)**: prompting a model to generate intermediate reasoning steps before its final answer.
- **Autoregressive generation**: generating output one token at a time, each conditioned on all previously generated tokens.
- **Prompt sensitivity**: the phenomenon where small wording, ordering, or formatting changes in a prompt can noticeably change model outputs.

## Common Misconceptions
- "Few-shot prompting permanently teaches the model new information, similar to fine-tuning." The examples only influence the current context/generation; no model weights change, and the model 'forgets' the examples the moment they're outside the context window in a new conversation.
- "Chain-of-thought reasoning displayed in the output is a transparent, guaranteed-accurate window into the model's actual internal computation." CoT text is generated the same way as any other output — a plausible continuation — and can look coherent while still containing errors or not fully reflecting the actual computation that led to the answer; it should be treated as a helpful aid to correctness, not a guaranteed explanation.
- "Adding more few-shot examples always improves performance." Benefits often plateau, and irrelevant, low-quality, or excessive examples can dilute the prompt, waste context budget, or even bias the model toward an unwanted pattern.
