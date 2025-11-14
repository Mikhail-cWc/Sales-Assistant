from dataclasses import dataclass
from datetime import datetime
from typing import Any, Optional


@dataclass
class CacheEntry:
    """
    Запись в семантическом кэше.

    :param query_text: Текст запроса пользователя
    :param response: Ответ от RAG системы
    :param timestamp: Время создания записи
    :param score: Оценка схожести при поиске (опционально, только при чтении)
    :param entry_id: Уникальный идентификатор записи (опционально)
    """

    query_text: str
    response: str
    timestamp: datetime
    score: Optional[float] = None
    entry_id: Optional[str] = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CacheEntry":
        """
        Создает объект CacheEntry из словаря.

        :param data: Словарь с ключами query_text, response, timestamp, score, entry_id
        :returns: Объект CacheEntry
        """
        timestamp = data.get("timestamp")
        if isinstance(timestamp, str):
            timestamp = datetime.fromisoformat(timestamp)

        return cls(
            query_text=data.get("query_text", ""),
            response=data.get("response", ""),
            timestamp=timestamp or datetime.utcnow(),
            score=data.get("score"),
            entry_id=data.get("entry_id"),
        )

    def to_dict(self) -> dict[str, Any]:
        """
        Преобразует запись кэша в словарь.

        :returns: Словарь с данными записи
        """
        result: dict[str, Any] = {
            "query_text": self.query_text,
            "response": self.response,
            "timestamp": self.timestamp.isoformat(),
        }

        if self.score is not None:
            result["score"] = self.score
        if self.entry_id is not None:
            result["entry_id"] = self.entry_id

        return result
