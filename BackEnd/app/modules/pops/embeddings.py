from collections.abc import Iterable, Sequence
from typing import Protocol


MODEL_NAME = "intfloat/multilingual-e5-small"
EMBEDDING_DIMENSIONS = 384


class EmbeddingModel(Protocol):
    def embed(self, documents: list[str]) -> Iterable[Sequence[float]]: ...


class LocalEmbedder:
    def __init__(self, model: EmbeddingModel | None = None):
        if model is None:
            from fastembed import TextEmbedding

            model = TextEmbedding(model_name=MODEL_NAME)
        self._model = model

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._encode([f"passage: {text}" for text in texts])

    def embed_query(self, text: str) -> list[float]:
        return self._encode([f"query: {text}"])[0]

    def _encode(self, texts: list[str]) -> list[list[float]]:
        return [
            [float(value) for value in vector]
            for vector in self._model.embed(texts)
        ]
