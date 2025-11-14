"""
Модуль с реализациями LLM моделей.
"""

from .base import BaseLLM
from .openrouter_llm import OpenRouterLLM

__all__ = ["BaseLLM", "OpenRouterLLM"]
