from types import SimpleNamespace

import pytest

from app.services.ai import nvidia_provider
from app.services.ai.base import AIProviderError
from app.services.ai.nvidia_provider import NvidiaProvider


class FakeApiError(Exception):
    def __init__(self, status_code: int):
        super().__init__(f"status {status_code}")
        self.status_code = status_code


def reply(text):
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=text))])


class FakeCompletions:
    def __init__(self, outcomes=None):
        self.calls: list[dict] = []
        self.outcomes = list(outcomes or [])

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.outcomes:
            outcome = self.outcomes.pop(0)
            if isinstance(outcome, Exception):
                raise outcome
            return outcome
        return reply("ok")


@pytest.fixture(autouse=True)
def fake_settings(monkeypatch):
    settings = SimpleNamespace(
        nvidia_api_key="test-key",
        nvidia_base_url="http://localhost",
        nvidia_embed_model="test-embed",
        nvidia_llm_model="test-chat",
        embed_dim=4,
    )
    monkeypatch.setattr(nvidia_provider, "get_settings", lambda: settings)


def make_provider(outcomes=None):
    completions = FakeCompletions(outcomes)
    sleeps: list[float] = []
    client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
    return NvidiaProvider(client=client, sleep=sleeps.append), completions, sleeps


def test_complete_sends_system_and_user_messages_with_zero_temperature():
    provider, completions, _ = make_provider([reply("hello there")])
    assert provider.complete("be brief", "say hi", max_tokens=50) == "hello there"
    call = completions.calls[0]
    assert call["model"] == "test-chat"
    assert call["temperature"] == 0
    assert call["max_tokens"] == 50 + 2000
    assert call["messages"] == [
        {"role": "system", "content": "be brief"},
        {"role": "user", "content": "say hi"},
    ]


def test_complete_retries_a_rate_limit():
    provider, completions, sleeps = make_provider([FakeApiError(429), reply("fine")])
    assert provider.complete("s", "u") == "fine"
    assert len(completions.calls) == 2
    assert sleeps == [2.0]


def test_empty_reply_is_reported():
    provider, _, _ = make_provider([reply(None)])
    with pytest.raises(AIProviderError) as error:
        provider.complete("s", "u")
    assert error.value.code == "ai_bad_response"


def test_retired_chat_model_is_reported_without_retry():
    provider, completions, sleeps = make_provider([FakeApiError(410)])
    with pytest.raises(AIProviderError) as error:
        provider.complete("s", "u")
    assert error.value.code == "ai_model_unavailable"
    assert len(completions.calls) == 1
    assert sleeps == []