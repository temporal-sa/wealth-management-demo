"""Every model call asks for reasoning_effort "none" (durable/model_config.py): on Chat Completions, OpenAI's reasoning
models refuse function tools otherwise."""
from agents import ModelSettings
from openai.types.shared import Reasoning

from durable.model_config import REASONING_OFF, without_reasoning


def test_reasoning_is_turned_off():
    assert without_reasoning(ModelSettings()).extra_body == {"reasoning_effort": "none"} == REASONING_OFF


def test_other_extra_arguments_are_kept():
    settings = without_reasoning(ModelSettings(temperature=0.2, extra_body={"user": "demo"}))
    assert settings.extra_body == {"reasoning_effort": "none", "user": "demo"}
    assert settings.temperature == 0.2


def test_an_agents_own_reasoning_setting_wins():
    settings = ModelSettings(reasoning=Reasoning(effort="low"))
    assert without_reasoning(settings) is settings


async def test_get_response_sends_reasoning_off_however_the_settings_are_passed(monkeypatch):
    from agents import OpenAIChatCompletionsModel
    from durable import model_config

    async def no_chaos(*a, **k):
        pass

    seen = []

    async def fake_get_response(self, *args, **kwargs):
        seen.append(kwargs["model_settings"] if "model_settings" in kwargs else args[2])

    monkeypatch.setattr(model_config, "inject_failure", no_chaos)
    monkeypatch.setattr(OpenAIChatCompletionsModel, "get_response", fake_get_response)
    model = model_config.ChaosAwareOpenAIModel(model="gpt-5.6-sol", openai_client=None)
    await model.get_response("instructions", "hi", ModelSettings(), [], None, [], None)
    await model.get_response(system_instructions="instructions", input="hi", model_settings=ModelSettings(), tools=[],
                             output_schema=None, handoffs=[], tracing=None)
    assert [s.extra_body for s in seen] == [REASONING_OFF, REASONING_OFF]


async def test_the_request_to_openai_has_reasoning_off(monkeypatch):
    """Goes through the real SDK down to the HTTP request, so a setting the SDK also passes would fail here."""
    import json

    import httpx
    from agents import ModelTracing
    from openai import AsyncOpenAI

    from durable import model_config

    async def no_chaos(*a, **k):
        pass

    bodies = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(200, json={
            "id": "c1", "object": "chat.completion", "created": 0, "model": "gpt-5.6-sol",
            "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": "hi"}}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
        })

    monkeypatch.setattr(model_config, "inject_failure", no_chaos)
    client = AsyncOpenAI(api_key="test", http_client=httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    model = model_config.ChaosAwareOpenAIModel(model="gpt-5.6-sol", openai_client=client)
    await model.get_response(system_instructions="instructions", input="hi", model_settings=ModelSettings(), tools=[],
                             output_schema=None, handoffs=[], tracing=ModelTracing.DISABLED, previous_response_id=None)
    assert bodies[0]["reasoning_effort"] == "none"
