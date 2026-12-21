"""The OpenAI model: OPENAI_MODEL or the default (common/openai_model.py), and Pydantic AI's openai: prefix."""
import pytest
from pydantic_ai.models.openai import OpenAIChatModel

from common.openai_model import DEFAULT_OPENAI_MODEL, openai_model
from durable.model_config import agent_model
from prompts.agent_constants import pydantic_ai_model_name


@pytest.mark.parametrize("value, expected", [
    (None, "gpt-5.6-sol"),
    ("", "gpt-5.6-sol"),
    ("   ", "gpt-5.6-sol"),
    ("gpt-6-luna", "gpt-6-luna"),
    (" gpt-6-luna ", "gpt-6-luna"),
])
def test_openai_model_is_openai_model_or_the_default(monkeypatch, value, expected):
    if value is None:
        monkeypatch.delenv("OPENAI_MODEL", raising=False)
    else:
        monkeypatch.setenv("OPENAI_MODEL", value)
    assert DEFAULT_OPENAI_MODEL == "gpt-5.6-sol"
    assert openai_model() == expected


@pytest.mark.parametrize("model, expected", [
    ("gpt-5.6-sol", "openai:gpt-5.6-sol"),
    ("openai:gpt-5.6-sol", "openai:gpt-5.6-sol"),  # not doubled
])
def test_pydantic_ai_model_name_adds_the_openai_prefix_once(model, expected):
    assert pydantic_ai_model_name(model) == expected


def test_a_bare_model_name_builds_an_openai_chat_model_without_client_retries(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    model = agent_model(pydantic_ai_model_name("gpt-5.6-sol"))
    assert isinstance(model, OpenAIChatModel)
    assert model.model_name == "gpt-5.6-sol"
    assert model.client.max_retries == 0  # Temporal's retry policy owns retries


def test_the_openai_model_turns_reasoning_off(monkeypatch):
    # On Chat Completions, OpenAI's reasoning models refuse function tools unless reasoning_effort is "none"
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    model = agent_model(pydantic_ai_model_name("gpt-5.6-sol"))
    assert model.settings["openai_reasoning_effort"] == "none"
