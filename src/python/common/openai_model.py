"""The OpenAI model the agents use, for the frameworks that call OpenAI.

OPENAI_MODEL picks it (scripts/setoaikey.sh can set it), a bare OpenAI model name such as gpt-5.6-sol; unset or empty,
it's DEFAULT_OPENAI_MODEL, the same default as the TypeScript and .NET frameworks. As with gemini_model.py, workflow code
must not read the environment, so workflows get the model through a module imported with
workflow.unsafe.imports_passed_through().
"""
import os

DEFAULT_OPENAI_MODEL = "gpt-5.6-sol"


def openai_model() -> str:
    return (os.getenv("OPENAI_MODEL") or "").strip() or DEFAULT_OPENAI_MODEL
