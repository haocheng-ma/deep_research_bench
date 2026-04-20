"""Tests for AIClient against a mocked OpenRouter client."""
import os
from unittest.mock import MagicMock, patch

import pytest


@pytest.fixture
def fake_env(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.setenv("JINA_API_KEY", "unused-for-race")


@pytest.fixture
def mock_openai():
    with patch("utils.api.OpenAI") as mock_cls:
        instance = MagicMock()
        mock_cls.return_value = instance
        response = MagicMock()
        response.choices = [MagicMock(message=MagicMock(content="hello"))]
        instance.chat.completions.create.return_value = response
        yield mock_cls, instance


def test_generate_returns_content(fake_env, mock_openai):
    from utils.api import AIClient

    client = AIClient()
    result = client.generate("Hi there")

    assert result == "hello"


def test_generate_sends_user_message(fake_env, mock_openai):
    from utils.api import AIClient

    _, instance = mock_openai
    AIClient().generate("Hi there")

    kwargs = instance.chat.completions.create.call_args.kwargs
    assert kwargs["messages"] == [{"role": "user", "content": "Hi there"}]


def test_generate_prepends_system_prompt(fake_env, mock_openai):
    from utils.api import AIClient

    _, instance = mock_openai
    AIClient().generate("Hi", system_prompt="Be terse.")

    kwargs = instance.chat.completions.create.call_args.kwargs
    assert kwargs["messages"] == [
        {"role": "system", "content": "Be terse."},
        {"role": "user", "content": "Hi"},
    ]


def test_generate_uses_model_override(fake_env, mock_openai):
    from utils.api import AIClient

    _, instance = mock_openai
    AIClient(model="google/gemini-2.5-pro").generate("Hi", model="google/gemini-2.5-flash-lite")

    assert instance.chat.completions.create.call_args.kwargs["model"] == "google/gemini-2.5-flash-lite"


def test_generate_passes_reasoning_budget(fake_env, mock_openai):
    from utils.api import AIClient

    _, instance = mock_openai
    AIClient().generate("Hi")

    kwargs = instance.chat.completions.create.call_args.kwargs
    assert kwargs["extra_body"] == {"reasoning": {"max_tokens": 16000}}
    assert kwargs["max_tokens"] == 60000


def test_generate_handles_none_content(fake_env, mock_openai):
    from utils.api import AIClient

    _, instance = mock_openai
    instance.chat.completions.create.return_value.choices[0].message.content = None

    assert AIClient().generate("Hi") == ""


def test_init_raises_without_api_key(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.setenv("JINA_API_KEY", "unused-for-race")
    import sys
    sys.modules.pop("utils.api", None)
    sys.modules.pop("utils", None)
    from utils import api as api_mod

    with pytest.raises(ValueError, match="OpenRouter API key"):
        api_mod.AIClient()


def test_client_configured_for_openrouter(fake_env, mock_openai):
    from utils.api import AIClient

    mock_cls, _ = mock_openai
    AIClient()

    kwargs = mock_cls.call_args.kwargs
    assert kwargs["base_url"] == "https://openrouter.ai/api/v1"
    assert kwargs["api_key"] == "test-key"
