from types import SimpleNamespace

import httpx
import pytest
from openai import APIConnectionError

from app.services.ai import nvidia_provider
from app.services.ai.base import AIProviderError
from app.services.ai.nvidia_provider import EMBED_BATCH_SIZE, MAX_ATTEMPTS, NvidiaProvider

DIM = 4


class FakeApiError(Exception):
    def __init__(self, status_code: int):
        super().__init__(f"status {status_code}")
        self.status_code = status_code


def embedding_response(count: int, dim: int = DIM):
    return SimpleNamespace(data=[SimpleNamespace(index=i, embedding=[0.1] * dim) for i in range(count)])


class FakeEmbeddings:
    def __init__(self, outcomes=None):
        self.calls: list[dict] = []
        self.outcomes = list(outcomes or [])

    def create(self, model, input, extra_body):
        self.calls.append({"model": model, "input": input, "extra_body": extra_body})
        if self.outcomes:
            outcome = self.outcomes.pop(0)
            if isinstance(outcome, Exception):
                raise outcome
            return outcome
        return embedding_response(len(input))


@pytest.fixture(autouse=True)
def fake_settings(monkeypatch):
    settings = SimpleNamespace(
        nvidia_api_key="test-key",
        nvidia_base_url="http://localhost",
        nvidia_embed_model="test-embed",
        nvidia_llm_model="test-chat",
        embed_dim=DIM,
    )
    monkeypatch.setattr(nvidia_provider, "get_settings", lambda: settings)
    return settings


def make_provider(outcomes=None):
    embeddings = FakeEmbeddings(outcomes)
    sleeps: list[float] = []
    provider = NvidiaProvider(client=SimpleNamespace(embeddings=embeddings), sleep=sleeps.append)
    return provider, embeddings, sleeps


def test_passages_are_sent_in_batches_with_passage_input_type():
    provider, embeddings, _ = make_provider()
    vectors = provider.embed_passages([f"text {i}" for i in range(40)])
    assert len(vectors) == 40
    assert [len(call["input"]) for call in embeddings.calls] == [EMBED_BATCH_SIZE, EMBED_BATCH_SIZE, 8]
    first = embeddings.calls[0]
    assert first["model"] == "test-embed"
    assert first["extra_body"] == {"input_type": "passage", "truncate": "END", "dimensions": DIM}


def test_query_uses_query_input_type():
    provider, embeddings, _ = make_provider()
    vector = provider.embed_query("What is photosynthesis?")
    assert len(vector) == DIM
    assert embeddings.calls[0]["extra_body"]["input_type"] == "query"


def test_empty_input_makes_no_call():
    provider, embeddings, _ = make_provider()
    assert provider.embed_passages([]) == []
    assert embeddings.calls == []


def test_rate_limit_is_retried_then_succeeds():
    provider, embeddings, sleeps = make_provider([FakeApiError(429)])
    vectors = provider.embed_passages(["hello"])
    assert len(vectors) == 1
    assert len(embeddings.calls) == 2
    assert sleeps == [2.0]


def test_gives_up_after_max_attempts_on_rate_limit():
    provider, embeddings, sleeps = make_provider([FakeApiError(429)] * MAX_ATTEMPTS)
    with pytest.raises(AIProviderError) as error:
        provider.embed_passages(["hello"])
    assert error.value.code == "ai_rate_limited"
    assert len(embeddings.calls) == MAX_ATTEMPTS
    assert sleeps == [2.0, 4.0, 8.0]


def test_auth_error_is_not_retried():
    provider, embeddings, sleeps = make_provider([FakeApiError(401)])
    with pytest.raises(AIProviderError) as error:
        provider.embed_passages(["hello"])
    assert error.value.code == "ai_auth_error"
    assert len(embeddings.calls) == 1
    assert sleeps == []


def test_retired_model_gives_clear_error_without_retry():
    provider, embeddings, _ = make_provider([FakeApiError(410)])
    with pytest.raises(AIProviderError) as error:
        provider.embed_query("hello")
    assert error.value.code == "ai_model_unavailable"
    assert len(embeddings.calls) == 1


def test_connection_error_is_retried():
    connection_error = APIConnectionError(request=httpx.Request("POST", "http://localhost"))
    provider, embeddings, sleeps = make_provider([connection_error])
    assert len(provider.embed_passages(["hello"])) == 1
    assert len(embeddings.calls) == 2
    assert len(sleeps) == 1


def test_wrong_vector_size_is_rejected():
    provider, _, _ = make_provider([embedding_response(1, dim=DIM + 1)])
    with pytest.raises(AIProviderError) as error:
        provider.embed_passages(["hello"])
    assert error.value.code == "ai_bad_response"


def test_programming_errors_are_not_hidden_as_service_errors():
    provider, embeddings, sleeps = make_provider([TypeError("bug in our code")])
    with pytest.raises(TypeError):
        provider.embed_passages(["hello"])
    assert len(embeddings.calls) == 1
    assert sleeps == []


def test_missing_api_key_is_reported(fake_settings):
    fake_settings.nvidia_api_key = ""
    with pytest.raises(AIProviderError) as error:
        NvidiaProvider()
    assert error.value.code == "ai_not_configured"