from pydantic import BaseModel


class RagExplanationLLMResult(BaseModel):
    text: str


class RagSource(BaseModel):
    document_title: str
    excerpt: str
    concept_slug: str


class RagExplanation(BaseModel):
    text: str
    sources: list[RagSource]
