import logging
import sys
from typing import Optional


def setup_logging(level: Optional[str] = None) -> None:
    """
    Настраивает логирование для приложения.

    :param level: Уровень логирования (DEBUG, INFO, WARNING, ERROR, CRITICAL)
                  Если не указан, берется из переменной окружения LOG_LEVEL или INFO
    """
    if level is None:
        import os

        level = os.getenv("LOG_LEVEL", "INFO").upper()

    log_level = getattr(logging, level, logging.INFO)

    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    date_format = "%Y-%m-%d %H:%M:%S"

    logging.basicConfig(
        level=log_level,
        format=log_format,
        datefmt=date_format,
        handlers=[logging.StreamHandler(sys.stdout)],
    )

    logging.getLogger("grpc").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
