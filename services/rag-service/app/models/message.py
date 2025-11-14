from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional


class MessageRole(str, Enum):
    """
    Роли участников диалога.
    """

    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


@dataclass
class Message:
    """
    Сообщение в диалоге.

    :param role: Роль отправителя сообщения
    :param content: Текст сообщения
    :param message_id: Уникальный идентификатор сообщения (опционально)
    :param dialog_id: Идентификатор диалога (опционально)
    :param created_at: Время создания сообщения (опционально)
    """

    role: MessageRole
    content: str
    message_id: Optional[str] = None
    dialog_id: Optional[str] = None
    created_at: Optional[datetime] = None

    def to_dict(self) -> dict[str, str]:
        """
        Преобразует сообщение в словарь для API LLM.

        :returns: Словарь с ключами "role" и "content"
        """
        return {
            "role": self.role.value,
            "content": self.content,
        }

    @classmethod
    def from_dict(cls, data: dict[str, str]) -> "Message":
        """
        Создает объект Message из словаря.

        :param data: Словарь с ключами "role" и "content"
        :returns: Объект Message
        """
        return cls(
            role=MessageRole(data["role"]),
            content=data["content"],
        )
