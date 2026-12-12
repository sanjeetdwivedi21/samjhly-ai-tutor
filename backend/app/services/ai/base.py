from abc import ABC, abstractmethod


class AIProviderError(Exception):
    """An AI call failed. The message is safe to show to the user."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class EmbeddingProvider(ABC):
    """Turns text into vectors. Passages (stored chunks) and queries are embedded differently."""

    dimension: int

    @abstractmethod
    def embed_passages(self, texts: list[str]) -> list[list[float]]:
        """Embed document chunks. Returns one vector per text, in the same order."""

    @abstractmethod
    def embed_query(self, text: str) -> list[float]:
        """Embed a search query or a student's question."""