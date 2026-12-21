"""The model the agents call, wrapped for the chaos panel's LLM failures.

The OpenAI Agents plugin runs every model call in its invoke_model_activity, so
anything raised here is an activity failure and is retried by LLM_RETRY_POLICY.
Real OpenAI 429s are already handled by the plugin, which turns the response's
Retry-After header into the activity's next retry delay.
"""

from dataclasses import replace
from datetime import timedelta

from agents import ModelSettings, OpenAIChatCompletionsModel
from temporalio.exceptions import ApplicationError

from common.chaos_manager import ChaosFlag
from durable.chaos import inject_failure

# Stands in for the Retry-After header of a real 429.
RATE_LIMIT_RETRY_AFTER = timedelta(seconds=15)


def rate_limited(message: str) -> ApplicationError:
    return ApplicationError(message, type="ModelRateLimited", next_retry_delay=RATE_LIMIT_RETRY_AFTER)


# Reasoning off: on the Chat Completions API, OpenAI's reasoning models (gpt-5.6-sol, gpt-6-luna) refuse function tools
# unless reasoning_effort is "none", and every agent here uses tools. It also keeps replies as quick as gpt-4o's. This SDK
# version's ModelSettings.reasoning doesn't accept "none" yet, so it goes in as an extra request argument.
REASONING_OFF = {"reasoning_effort": "none"}


def without_reasoning(model_settings: ModelSettings) -> ModelSettings:
    """The agent's model settings with reasoning off, unless the agent sets its own reasoning."""
    if model_settings.reasoning is not None:
        return model_settings
    # Sent through extra_body: the SDK already passes reasoning_effort to the client (unset when the
    # agent sets no reasoning), so adding it to extra_args would pass it twice.
    extra_body = model_settings.extra_body if isinstance(model_settings.extra_body, dict) else {}
    return replace(model_settings, extra_body={**REASONING_OFF, **extra_body})


class ChaosAwareOpenAIModel(OpenAIChatCompletionsModel):
    async def get_response(self, *args, **kwargs):
        await inject_failure(ChaosFlag.LLM_DOWN, ConnectionError("LLM API unavailable (injected by the chaos panel)"))
        await inject_failure(ChaosFlag.LLM_RATE_LIMITED, rate_limited("LLM API rate limit exceeded (HTTP 429, injected by the chaos panel)"))
        # model_settings is get_response's third parameter, passed by position or by name
        if "model_settings" in kwargs:
            kwargs["model_settings"] = without_reasoning(kwargs["model_settings"])
        elif len(args) > 2:
            args = (*args[:2], without_reasoning(args[2]), *args[3:])
        return await super().get_response(*args, **kwargs)
