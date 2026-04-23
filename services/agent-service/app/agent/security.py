from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Literal

import yaml

if TYPE_CHECKING:
    from ..config import SecurityConfig

logger = logging.getLogger(__name__)


@dataclass
class SecurityResult:
    action: Literal["allow", "block"]
    reason: str
    layer: Literal["regex", "none"]


class SecurityGuard:
    def __init__(self, config: SecurityConfig) -> None:
        self._enabled = config.enabled
        app_dir = Path(__file__).parent.parent
        patterns_file = app_dir / config.patterns_path
        self._patterns: dict[str, list[re.Pattern]] = self._load_patterns(patterns_file)
        logger.info(
            "SecurityGuard: loaded %d pattern groups from %s",
            len(self._patterns),
            patterns_file,
        )

    @staticmethod
    def _load_patterns(path: Path) -> dict[str, list[re.Pattern]]:
        with open(path, "r", encoding="utf-8") as f:
            raw: dict[str, list[str]] = yaml.safe_load(f)

        compiled: dict[str, list[re.Pattern]] = {}
        for group, patterns in raw.items():
            if not isinstance(patterns, list):
                continue
            compiled[group] = [re.compile(p, re.IGNORECASE) for p in patterns]
        return compiled

    def _regex_check(self, text: str) -> SecurityResult:
        for group, patterns in self._patterns.items():
            for pattern in patterns:
                if pattern.search(text):
                    logger.warning(
                        "SecurityGuard [regex]: blocked — group=%s text=%.80r",
                        group,
                        text,
                    )
                    return SecurityResult(action="block", reason=group, layer="regex")
        return SecurityResult(action="allow", reason="", layer="regex")

    def check_input(self, text: str) -> SecurityResult:
        if not self._enabled:
            return SecurityResult(action="allow", reason="", layer="none")
        return self._regex_check(text)
