# Pretraining and Fine-Tuning

## Layman Explanation
Pretraining is like a person reading a huge chunk of the internet to build broad general knowledge and a feel for language, without any specific job in mind yet. Fine-tuning is what comes after: taking that generally knowledgeable person and giving them focused, specialized training for a particular job — like customer support or medical coding — so they get good at that specific task quickly, building on everything they already know.

## Technical Explanation
**Pretraining** is the initial, computationally expensive training phase where a large model learns general language representations from a massive, broad text corpus, typically using a **self-supervised** objective that requires no human-labeled data: for decoder-only LLMs, this is usually **next-token prediction** — repeatedly predicting the next token given all previous tokens, with the "label" simply being the actual next token in the corpus. This single objective, applied at enormous scale (trillions of tokens, billions of parameters), is sufficient for the model to implicitly learn grammar, facts, reasoning patterns, and a broad world model, all as a side effect of getting good at predicting plausible next tokens.

**Fine-tuning** takes an already-pretrained model and continues training it, usually on a much smaller, task-specific or domain-specific dataset, to specialize its behavior. **Supervised fine-tuning (SFT)** trains on curated input-output examples (e.g., instructions paired with ideal responses) to shape the model toward a desired task or style — this is how a raw next-token-predicting base model becomes an "instruction-following" assistant model. A further common stage is preference-based alignment, such as **RLHF (Reinforcement Learning from Human Feedback)**, where human raters compare model outputs and a reward model is trained on those preferences, then used to further tune the model to produce outputs humans prefer (more helpful, honest, and harmless responses). Fine-tuning is dramatically cheaper than pretraining because it starts from a model that already has broad competence and only needs to adjust or specialize existing behavior rather than learn language from scratch. Parameter-efficient fine-tuning methods (like LoRA) further reduce cost by updating only a small number of additional parameters rather than the full model.

## Key Terms
- **Pretraining**: the initial large-scale, self-supervised training phase where a model learns general language capability from broad text data.
- **Next-token prediction**: the self-supervised objective of predicting the next token given preceding context, the core pretraining task for decoder-only LLMs.
- **Fine-tuning**: continuing to train a pretrained model on a smaller, targeted dataset to specialize its behavior for a task or domain.
- **Supervised fine-tuning (SFT)**: fine-tuning on curated input-output example pairs, commonly used to make a base model follow instructions.
- **RLHF (Reinforcement Learning from Human Feedback)**: an alignment technique that fine-tunes a model using a reward signal derived from human preference comparisons of its outputs.

## Common Misconceptions
- "A base (pretrained-only) model already behaves like a helpful chat assistant out of the box." A raw pretrained model is only trained to continue text plausibly; it typically won't reliably follow instructions or maintain a helpful assistant persona without further supervised fine-tuning and alignment.
- "Fine-tuning requires roughly as much data and compute as pretraining." Fine-tuning is generally orders of magnitude cheaper and requires far less data, since it builds on the general competence already learned during pretraining rather than learning language from scratch.
- "Fine-tuning is the only way to make a pretrained model perform a new task well." Many new tasks can be handled through prompting techniques alone (like few-shot examples in the prompt) without any weight updates at all; fine-tuning is typically reserved for cases needing deeper behavioral or stylistic changes, or when prompting proves insufficiently reliable.
