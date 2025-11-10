import requests
import json
from typing import List, Dict, Any, Generator
from .base import BaseLLM


class OpenRouterLLM(BaseLLM):
    def __init__(self, api_key: str, proxies: Dict, model: str = "gpt-4o"):
        self.api_key = api_key
        self.model = model
        self.endpoint = "https://openrouter.ai/api/v1/chat/completions"
        self.proxies = proxies

    def _headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def generate(self, prompt: str, **kwargs) -> str:
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            **kwargs
        }

        response = requests.post(
            self.endpoint,
            json=payload,
            headers=self._headers(),
            proxies=self.proxies
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]

    def generate_stream(self, prompt: str, **kwargs) -> Generator[str, None, None]:
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": True,
            **kwargs
        }

        with requests.post(
            self.endpoint,
            json=payload,
            headers=self._headers(),
            proxies=self.proxies,
            stream=True
        ) as response:
            response.raise_for_status()
            for line in response.iter_lines():
                if not line:
                    continue
                decoded = line.decode("utf-8")
                if not decoded.startswith("data: "):
                    continue
                data = decoded[len("data: "):]
                if data == "[DONE]":
                    break
                try:
                    chunk = json.loads(data)
                    delta = chunk["choices"][0]["delta"].get("content")
                    if delta:
                        yield delta
                except Exception:
                    continue

    def chat(self, messages: List[Dict[str, str]], **kwargs) -> str:
        payload = {
            "model": self.model,
            "messages": messages,
            **kwargs
        }

        response = requests.post(
            self.endpoint,
            json=payload,
            headers=self._headers(),
            proxies=self.proxies
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]

    def get_model_name(self) -> str:
        return self.model
