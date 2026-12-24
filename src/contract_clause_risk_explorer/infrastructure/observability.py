"""Wire LiteLLM generation logging to the project's Langfuse. We call the gateway
through the LiteLLM SDK, so the SDK's Langfuse success-callback is the single place
each generation is logged (one call = one generation in this project) - spans, if
needed, come from ``LangfuseTrace``. No-op when Langfuse is disabled or unset, so
offline, CI and eval-without-tracing runs are unaffected.
"""

import os
from importlib import import_module
from typing import Any

from .settings import Settings


def enable_langfuse(settings: Settings) -> bool:
    """Turn on the LiteLLM -> Langfuse callback. Returns whether it was enabled."""
    if not (
        settings.langfuse_enabled
        and settings.langfuse_public_key
        and settings.langfuse_secret_key
    ):
        return False
    os.environ.setdefault("LANGFUSE_PUBLIC_KEY", settings.langfuse_public_key)
    os.environ.setdefault("LANGFUSE_SECRET_KEY", settings.langfuse_secret_key)
    os.environ.setdefault("LANGFUSE_HOST", settings.langfuse_host)
    litellm: Any = import_module("litellm")
    callbacks = set(getattr(litellm, "success_callback", []) or [])
    callbacks.add("langfuse")
    litellm.success_callback = list(callbacks)
    return True
