from pydantic import BaseModel, Field


class PopSearchRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=4000)
    limit: int = Field(default=5, ge=1, le=10)


class PopSearchResult(BaseModel):
    document_name: str
    content: str
    similarity: float


class PopSearchResponse(BaseModel):
    results: list[PopSearchResult]


class PopIndexResponse(BaseModel):
    document_name: str
    chunks_indexed: int
