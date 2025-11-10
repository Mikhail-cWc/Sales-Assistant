import os
import pytest
from dotenv import load_dotenv
from core.llm.openrouter_llm import OpenRouterLLM


@pytest.fixture(scope="module")
def llm():
    """Создаёт экземпляр OpenRouterLLM для тестов."""
    load_dotenv()
    api_key = os.getenv("OPENROUTER_API_KEY")
    proxies = {
        "http": os.getenv("HTTP_PROXY"),
        "https": os.getenv("HTTPS_PROXY"),
    }
    if not api_key:
        pytest.skip("Нет OPENROUTER_API_KEY — тесты пропущены.")
    return OpenRouterLLM(api_key=api_key, proxies=proxies, model="kwaipilot/kat-coder-pro:free")


def test_generate(llm):
    """Проверка синхронного метода generate"""
    prompt = "Привет! Расскажи короткий анекдот про программиста."
    response = llm.generate(prompt)
    assert isinstance(response, str)
    assert len(response) > 0
    print("\n✅ Ответ generate:", response)


def test_chat(llm):
    """Проверка чатового метода"""
    messages = [
        {"role": "system", "content": "Ты — полезный ассистент."},
        {"role": "user", "content": "Что такое REST API? Объясни просто."}
    ]
    response = llm.chat(messages)
    assert "API" in response or "интерфейс" in response
    print("\n✅ Ответ chat:", response)


def test_generate_stream(llm):
    """Проверка стриминга"""
    print("\n=== Тест стриминга ===")
    text = ""
    for chunk in llm.generate_stream("Объясни, зачем нужны Docker контейнеры простыми словами."):
        print(chunk, end="", flush=True)
        text += chunk
    print("\n✅ Поток завершён.")
    assert "Docker" in text or "контейнер" in text


def test_model_name(llm):
    """Проверка имени модели"""
    assert isinstance(llm.get_model_name(), str)
    print("\n✅ Модель:", llm.get_model_name())
