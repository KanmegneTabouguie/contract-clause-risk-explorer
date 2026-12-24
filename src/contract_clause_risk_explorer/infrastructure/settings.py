"""Runtime settings, read from the environment (never committed). Defaults keep
the live path cheap and off the Claude tiers: the gateway's Anthropic-backed
tiers are out of credit, so branch/score default to an Azure tier. Secrets come
from the environment only - see ``.env.example`` for the shape.
"""

import os

from ..domain.models import Bounds, Model

# Not a Claude tier: the gateway's Anthropic tiers have no credit.
DEFAULT_MODEL_TIER = "tier-standard-azure"


class Settings(Model):
    litellm_base_url: str
    litellm_api_key: str
    model_tier: str
    bounds: Bounds
    token_budget: int
    langfuse_host: str
    langfuse_public_key: str
    langfuse_secret_key: str
    langfuse_enabled: bool

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            litellm_base_url=os.environ.get("LITELLM_BASE_URL", "http://localhost:4000/v1"),
            litellm_api_key=os.environ.get("LITELLM_API_KEY", ""),
            model_tier=os.environ.get("LITELLM_MODEL_TIER", DEFAULT_MODEL_TIER),
            bounds=Bounds(
                width=int(os.environ.get("EXPLORE_WIDTH", "3")),
                depth=int(os.environ.get("EXPLORE_DEPTH", "1")),
                max_tokens=int(os.environ.get("EXPLORE_MAX_TOKENS", "800")),
            ),
            token_budget=int(os.environ.get("TOKEN_BUDGET", "6000")),
            langfuse_host=os.environ.get("LANGFUSE_HOST", "https://cloud.langfuse.com"),
            langfuse_public_key=os.environ.get("LANGFUSE_PUBLIC_KEY", ""),
            langfuse_secret_key=os.environ.get("LANGFUSE_SECRET_KEY", ""),
            langfuse_enabled=os.environ.get("LANGFUSE_ENABLED", "false").lower() == "true",
        )
