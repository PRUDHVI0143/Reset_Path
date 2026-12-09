"""
Centralized AI Model Router for Reset Path 2.0.
Handles provider selection, fallback, retries, structured Pydantic validation,
token/cost accounting, and response caching. Never fabricates AI responses.
"""
import asyncio
import hashlib
import logging
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Type, TypeVar
from pydantic import BaseModel

from backend.config import get_settings
from backend.llm.gemini_provider import GeminiProvider
from backend.llm.groq_provider import GroqProvider

logger = logging.getLogger("resetpath.llm")
T = TypeVar("T", bound=BaseModel)


class LLMNotConfiguredError(RuntimeError):
    """Raised when no LLM provider API key is configured."""


class LLMProviderError(RuntimeError):
    """Raised when all configured LLM providers fail."""


@dataclass
class LLMResult:
    provider: str
    model: str
    text: str
    parsed: Optional[Any] = None
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_ms: int = 0
    estimated_cost_usd: float = 0.0
    cached: bool = False


class ModelRouter:
    # Approximate public per-1M token pricing (USD) for cost telemetry
    PRICING_PER_1M = {
        "gemini-2.5-flash": (0.15, 0.60),
        "gemini-2.0-flash": (0.10, 0.40),
        "llama-3.3-70b-versatile": (0.59, 0.79),
    }

    def __init__(self):
        settings = get_settings()
        self.gemini = GeminiProvider(
            api_key=settings.gemini_api_key,
            default_model=settings.gemini_model,
            timeout=float(settings.agent_timeout_seconds),
        )
        self.groq = GroqProvider(
            api_key=settings.groq_api_key,
            default_model=settings.groq_model,
            timeout=float(settings.agent_timeout_seconds),
        )
        self.max_retries = settings.max_agent_retries
        self._cache: Dict[str, tuple[float, LLMResult]] = {}
        self._cache_ttl_seconds = 600
        self.usage_log: List[Dict[str, Any]] = []

    @property
    def is_available(self) -> bool:
        return self.gemini.is_configured or self.groq.is_configured

    def _estimate_cost(self, model: str, prompt_tokens: int, completion_tokens: int) -> float:
        in_rate, out_rate = self.PRICING_PER_1M.get(model, (0.20, 0.60))
        return round((prompt_tokens * in_rate + completion_tokens * out_rate) / 1_000_000, 6)

    def _cache_key(self, prompt: str, system: Optional[str], schema_name: str, preferred: str) -> str:
        raw = f"{preferred}|{schema_name}|{system or ''}|{prompt}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    async def generate_text(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        preferred_provider: str = "gemini",
        temperature: float = 0.2,
        use_cache: bool = True,
    ) -> LLMResult:
        return await self._dispatch(
            prompt=prompt,
            system_instruction=system_instruction,
            schema=None,
            preferred_provider=preferred_provider,
            temperature=temperature,
            use_cache=use_cache,
        )

    async def generate_structured(
        self,
        prompt: str,
        schema: Type[T],
        system_instruction: Optional[str] = None,
        preferred_provider: str = "gemini",
        temperature: float = 0.1,
        use_cache: bool = True,
    ) -> LLMResult:
        schema_json = schema.model_json_schema()
        enriched_system = (
            f"{system_instruction or ''}\n\n"
            f"Return ONLY valid JSON matching this schema:\n{schema_json}"
        ).strip()
        return await self._dispatch(
            prompt=prompt,
            system_instruction=enriched_system,
            schema=schema,
            preferred_provider=preferred_provider,
            temperature=temperature,
            use_cache=use_cache,
        )

    async def _dispatch(
        self,
        prompt: str,
        system_instruction: Optional[str],
        schema: Optional[Type[T]],
        preferred_provider: str,
        temperature: float,
        use_cache: bool,
    ) -> LLMResult:
        if not self.is_available:
            raise LLMNotConfiguredError(
                "No LLM API key configured. Set GEMINI_API_KEY or GROQ_API_KEY in .env."
            )

        schema_name = schema.__name__ if schema else "text"
        key = self._cache_key(prompt, system_instruction, schema_name, preferred_provider)
        if use_cache and key in self._cache:
            ts, cached_res = self._cache[key]
            if time.time() - ts < self._cache_ttl_seconds:
                return LLMResult(
                    provider=cached_res.provider,
                    model=cached_res.model,
                    text=cached_res.text,
                    parsed=cached_res.parsed,
                    prompt_tokens=0,
                    completion_tokens=0,
                    latency_ms=0,
                    estimated_cost_usd=0.0,
                    cached=True,
                )

        providers = []
        if preferred_provider == "groq":
            if self.groq.is_configured:
                providers.append(self.groq)
            if self.gemini.is_configured:
                providers.append(self.gemini)
        else:
            if self.gemini.is_configured:
                providers.append(self.gemini)
            if self.groq.is_configured:
                providers.append(self.groq)

        errors: List[str] = []
        for provider in providers:
            for attempt in range(self.max_retries + 1):
                try:
                    raw = await provider.generate(
                        prompt=prompt,
                        system_instruction=system_instruction,
                        json_mode=schema is not None,
                        temperature=temperature,
                    )
                    parsed = schema.model_validate(raw["json"]) if schema else None
                    cost = self._estimate_cost(
                        raw["model"], raw["prompt_tokens"], raw["completion_tokens"]
                    )
                    result = LLMResult(
                        provider=raw["provider"],
                        model=raw["model"],
                        text=raw["text"],
                        parsed=parsed,
                        prompt_tokens=raw["prompt_tokens"],
                        completion_tokens=raw["completion_tokens"],
                        latency_ms=raw["latency_ms"],
                        estimated_cost_usd=cost,
                    )
                    self.usage_log.append(
                        {
                            "provider": result.provider,
                            "model": result.model,
                            "prompt_tokens": result.prompt_tokens,
                            "completion_tokens": result.completion_tokens,
                            "latency_ms": result.latency_ms,
                            "estimated_cost_usd": result.estimated_cost_usd,
                        }
                    )
                    if use_cache:
                        self._cache[key] = (time.time(), result)
                    return result
                except Exception as exc:
                    errors.append(f"{provider.__class__.__name__}[attempt={attempt+1}]: {exc}")
                    if attempt < self.max_retries:
                        await asyncio.sleep(0.5 * (attempt + 1))

        raise LLMProviderError("All LLM providers failed: " + " | ".join(errors))


_router_instance: Optional[ModelRouter] = None


def get_model_router() -> ModelRouter:
    global _router_instance
    if _router_instance is None:
        _router_instance = ModelRouter()
    return _router_instance
