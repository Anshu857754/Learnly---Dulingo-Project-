# Prompt Engineering Basics

## Layman Explanation
A prompt is simply the instructions you give an AI model, and prompt engineering is the skill of writing those instructions clearly enough that the model actually does what you want. It's a lot like giving directions to a new employee: vague instructions get inconsistent results, while specific, well-structured instructions with examples of what "good" looks like tend to get much better, more reliable work.

## Technical Explanation
Prompt engineering is the practice of designing the input text given to a language model to reliably elicit a desired output, without modifying the model's weights. Because LLMs generate text by predicting plausible continuations, the prompt effectively sets the context and pattern the model will continue — so its structure, framing, and content directly shape output quality, and even superficial changes (word order, formatting, examples) can measurably shift results.

Effective prompts commonly separate concerns explicitly: a **system prompt** (or system message) sets persistent context, role, tone, and constraints for the entire interaction (e.g., "You are a helpful customer support agent for Acme Corp; never discuss competitors"), while the **user prompt** carries the specific request. Well-engineered prompts tend to be specific about the desired output format (e.g., "respond in JSON with keys X and Y"), provide necessary context the model wouldn't otherwise have, break complex tasks into clear steps, and explicitly state constraints or things to avoid. Techniques like providing examples of desired input-output behavior (few-shot prompting) or asking the model to reason step by step (chain-of-thought) build on these fundamentals. Because prompting requires no training and can be iterated in seconds, it is typically the first lever engineers reach for before considering fine-tuning, and it remains an essential skill even in systems that also use retrieval or fine-tuning, since a poorly structured prompt can undermine even a well-designed pipeline.

## Key Terms
- **System prompt**: an instruction given to a model that sets persistent role, tone, and constraints for a whole conversation or session.
- **Prompt template**: a reusable prompt structure with placeholders filled in dynamically (e.g., with retrieved context or user input) at request time.
- **Zero-shot prompting**: asking a model to perform a task with instructions only, no examples of the desired behavior included.
- **Instruction following**: a model's trained ability to comply with explicit natural-language directions in a prompt.
- **Temperature**: a generation parameter controlling output randomness; lower values make responses more deterministic, higher values more varied.

## Common Misconceptions
- "Prompt engineering is a minor cosmetic detail that barely affects output quality." Prompt structure, specificity, and examples can substantially change accuracy and reliability, sometimes as much as switching to a notably different model.
- "A longer, more detailed prompt is always a better prompt." Overly long or unfocused prompts can bury the key instruction, introduce irrelevant or contradictory context, and in some cases degrade performance compared to a concise, well-structured one.
- "The system prompt and user prompt are functionally the same thing, just at different positions." The system prompt is meant to set stable, overarching behavior/role, while the user prompt carries the specific, per-turn request; conflating them can make an application's behavior inconsistent across different user inputs.
