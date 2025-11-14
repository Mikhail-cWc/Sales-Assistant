from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class DocumentMetadata:
    """
    Метаданные документа для векторного хранилища.

    :param source: Источник документа (имя файла, URL и т.д.)
    :param tags: Теги документа
    :param language: Язык документа (например, "ru", "en")
    :param version: Версия документа
    :param last_updated: Дата последнего обновления (опционально)
    :param page: Номер страницы (для PDF документов)
    :param file_path: Путь к файлу
    :param extra: Дополнительные метаданные
    """

    source: Optional[str] = None
    tags: list[str] = field(default_factory=list)
    language: Optional[str] = None
    version: Optional[str] = None
    last_updated: Optional[str] = None
    page: Optional[int] = None
    file_path: Optional[str] = None
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """
        Преобразует метаданные в словарь для LangChain Document.

        :returns: Словарь с метаданными
        """
        result: dict[str, Any] = {}

        if self.source:
            result["source"] = self.source
        if self.tags:
            result["tag"] = self.tags
        if self.language:
            result["language"] = self.language
        if self.version:
            result["version"] = self.version
        if self.last_updated:
            result["last_updated"] = self.last_updated
        if self.page is not None:
            result["page"] = self.page
        if self.file_path:
            result["file_path"] = self.file_path

        if self.extra:
            result["metadata"] = self.extra

        return result

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DocumentMetadata":
        """
        Создает объект DocumentMetadata из словаря.

        :param data: Словарь с метаданными
        :returns: Объект DocumentMetadata
        """
        tags = data.get("tag", [])
        if isinstance(tags, str):
            tags = [tags]

        return cls(
            source=data.get("source"),
            tags=tags if isinstance(tags, list) else [],
            language=data.get("language"),
            version=data.get("version"),
            last_updated=data.get("last_updated"),
            page=data.get("page"),
            file_path=data.get("file_path"),
            extra=data.get("metadata", {}),
        )
