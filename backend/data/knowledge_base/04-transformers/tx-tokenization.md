# Tokenization

## Layman Explanation
Before a language model can read text, it has to chop that text into small chunks it knows how to handle — a bit like breaking a sentence into Scrabble tiles before you can play with it. These chunks, called tokens, aren't always whole words; common words might be a single tile, while rare or made-up words get split into smaller pieces, like syllables.

## Technical Explanation
**Tokenization** is the process of converting raw text into a sequence of discrete units, or **tokens**, drawn from a fixed **vocabulary**, each mapped to an integer ID that the model actually operates on. Early NLP systems tokenized at the word level, but this causes an **out-of-vocabulary (OOV)** problem: any word not seen during vocabulary construction (typos, new slang, rare technical terms) has no representation. Character-level tokenization avoids OOV entirely but produces very long sequences and makes it harder for the model to learn word-level meaning directly.

Modern large language models use **subword tokenization** algorithms that strike a balance between these extremes. **Byte-Pair Encoding (BPE)** starts with individual characters (or bytes) and iteratively merges the most frequently co-occurring adjacent pairs into new vocabulary entries, repeating until a target vocabulary size is reached; the result is that common words become single tokens while rare words are split into a small number of frequent subword pieces (e.g., "unhappiness" might become "un" + "happi" + "ness"). **WordPiece** (used by BERT) and **SentencePiece/Unigram** (used by many modern LLMs) are related subword schemes with slightly different merge/scoring criteria. Because every possible byte sequence can eventually be represented as some combination of subword tokens, subword tokenization effectively eliminates the OOV problem while keeping sequence lengths manageable and vocabulary sizes practical (typically 30,000-100,000+ tokens). Tokenization choices directly affect model cost and context-window usage, since LLM pricing and context limits are measured in tokens, not characters or words — and, notably, this is also why LLMs can struggle with character-level tasks like counting letters in a word, since the model often never sees individual characters, only the tokens they were merged into.

## Key Terms
- **Token**: a discrete unit of text (a word, subword, or character) that a model's vocabulary maps to an integer ID.
- **Vocabulary**: the fixed set of all possible tokens a tokenizer/model can produce or consume.
- **Out-of-vocabulary (OOV)**: a word or symbol not represented in a tokenizer's vocabulary, historically a major issue for word-level tokenization.
- **Byte-Pair Encoding (BPE)**: a subword tokenization algorithm that iteratively merges the most frequent adjacent symbol pairs to build a vocabulary.
- **Context window**: the maximum number of tokens a model can process at once as input plus generated output.

## Common Misconceptions
- "Tokens are basically the same thing as words." Many tokens are subword fragments, not whole words — common words are often one token, but longer or rarer words routinely split into multiple tokens, and even punctuation or whitespace can be its own token.
- "Tokenization is a fixed, universal process — all models tokenize text the same way." Different models and families use different tokenizers and vocabularies (e.g., GPT models vs. BERT vs. Llama each tokenize differently), so token counts for the identical text can differ meaningfully across models.
- "Since LLMs are fluent with language, they must process text character-by-character like humans reading letters." Most LLMs never see individual characters directly for common text — they operate on subword tokens — which is precisely why they can be unreliable at character-level tasks like spelling or counting letters.
