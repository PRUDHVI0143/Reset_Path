"""Groq (Llama) optional secondary LLM provider for Reset Path 2.0."""
import json
import time
from typing import Any, Dict, Optional
import httpx


class GroqProvider:
    API_URL = "https://api.groq.com/openai/v1/chat/completions"

    def __init__(self, api_key: str, default_model: str = "llama-3.3-70b-versatile", timeout: float = 45.0):
        self.api_key = api_key.strip()
        self.default_model = default_model.strip() or "llama-3.3-70b-versatile"
        self.timeout = timeout

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    async def generate(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        model: Optional[str] = None,
        json_mode: bool = False,
        temperature: float = 0.2,
        max_tokens: int = 4096,
    ) -> Dict[str, Any]:
        if not self.is_configured:
            raise RuntimeError("GROQ_API_KEY is not configured.")

        target_model = model or self.default_model
        messages = []
        if system_instruction:
            messages.append({"role": "system", "content": system_instruction})
        messages.append({"role": "user", "content": prompt})

        payload: Dict[str, Any] = {
            "model": target_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        start = time.perf_counter()
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(self.API_URL, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()

        latency_ms = int((time.perf_counter() - start) * 1000)
        choices = data.get("choices") or []
        if not choices:
            raise RuntimeError("Groq returned no choices.")

        text = (choices[0].get("message", {}).get("content") or "").strip()
        usage = data.get("usage", {})
        prompt_tokens = int(usage.get("prompt_tokens", 0))
        completion_tokens = int(usage.get("completion_tokens", 0))

        parsed_json = None
        if json_mode:
            parsed_json = json.loads(text)

        return {
            "provider": "groq",
            "model": target_model,
            "text": text,
            "json": parsed_json,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "latency_ms": latency_ms,
        }
