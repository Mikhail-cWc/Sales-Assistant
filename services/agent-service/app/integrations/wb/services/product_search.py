import re
from typing import Any, Literal, Protocol

from ..context import WBUserContext


SearchMode = Literal["auto", "nm_id", "vendor_code", "text"]
ResolvedSearchMode = Literal["nm_id", "vendor_code", "text"]
_VALID_MODES = {"auto", "nm_id", "vendor_code", "text"}
_VENDOR_CODE_PATTERN = re.compile(r"^[A-Za-zА-Яа-я0-9][A-Za-zА-Яа-я0-9._/\- ]*$")


class CatalogLoader(Protocol):
    async def load_all_cards(self, limit: int = 100) -> list[dict[str, Any]]:
        ...


class ProductSearchService:
    def __init__(self, catalog_loader: CatalogLoader, user_context: WBUserContext) -> None:
        self._catalog_loader = catalog_loader
        self._user_context = user_context

    async def search(
        self,
        query: str,
        mode: SearchMode = "auto",
        limit: int = 10,
    ) -> dict[str, Any]:
        normalized_query = _normalize_text(query)
        if not normalized_query:
            cards = await self._catalog_loader.load_all_cards()
            return {
                "status": "ok",
                "query": query,
                "mode_requested": mode,
                "mode_resolved": "list_all",
                "results": cards[:limit],
                "meta": {
                    "cache_hit": True,
                    "cache_key_scope": self._user_context.cache_scope,
                    "match_strategy": "list_all",
                    "total_catalog": len(cards),
                    "applied_limit": limit,
                    "capabilities": {"content": True},
                },
            }

        if mode not in _VALID_MODES:
            return self._validation_error(query, mode, limit, f"unsupported mode: {mode}")

        if limit <= 0:
            return self._validation_error(query, mode, limit, "limit must be greater than 0")

        cards = await self._catalog_loader.load_all_cards()
        resolved_mode = self._resolve_mode(query, mode)

        if resolved_mode == "nm_id":
            matches, strategy = self._search_by_nm_id(cards, query)
        elif resolved_mode == "vendor_code":
            matches, strategy = self._search_by_vendor_code(cards, query)
        else:
            matches, strategy = self._search_by_text(cards, query)

        result = {
            "query": query,
            "mode_requested": mode,
            "mode_resolved": resolved_mode,
            "results": matches[:limit],
            "meta": {
                "cache_hit": True,
                "cache_key_scope": self._user_context.cache_scope,
                "match_strategy": strategy,
                "total_catalog": len(cards),
                "applied_limit": limit,
                "capabilities": {"content": True},
            },
        }

        if result["results"]:
            result["status"] = "ok"
            return result

        result["status"] = "not_found"
        result["message"] = "Товары не найдены. Уточни запрос или попробуй другое название."
        return result

    @staticmethod
    def _resolve_mode(query: str, requested_mode: str) -> ResolvedSearchMode:
        if requested_mode != "auto":
            return requested_mode  # type: ignore[return-value]

        stripped_query = query.strip()
        if stripped_query.isdigit():
            return "nm_id"

        if _looks_like_vendor_code(stripped_query):
            return "vendor_code"

        return "text"

    @staticmethod
    def _search_by_nm_id(
        cards: list[dict[str, Any]],
        query: str,
    ) -> tuple[list[dict[str, Any]], str]:
        try:
            target_nm_id = int(query.strip())
        except ValueError:
            return [], "nm_id_exact"

        matches = [card for card in cards if card.get("nm_id") == target_nm_id]
        return matches, "nm_id_exact"

    @staticmethod
    def _search_by_vendor_code(
        cards: list[dict[str, Any]],
        query: str,
    ) -> tuple[list[dict[str, Any]], str]:
        normalized_query = _normalize_vendor_code(query)
        matches = [
            card
            for card in cards
            if _normalize_vendor_code(card.get("vendor_code") or "") == normalized_query
        ]
        return matches, "vendor_code_exact"

    @staticmethod
    def _search_by_text(
        cards: list[dict[str, Any]],
        query: str,
    ) -> tuple[list[dict[str, Any]], str]:
        normalized_query = _normalize_text(query)
        query_tokens = _tokenize(normalized_query)
        ranked_matches: list[tuple[tuple[float, float, float, float], str, dict[str, Any]]] = []

        for card in cards:
            ranked_match = _rank_text_match(card, normalized_query, query_tokens)
            if ranked_match is None:
                continue
            ranking, strategy = ranked_match
            ranked_matches.append((ranking, strategy, card))

        ranked_matches.sort(key=lambda item: item[0], reverse=True)
        if not ranked_matches:
            return [], "text_ranked"

        return [card for _, _, card in ranked_matches], ranked_matches[0][1]

    def _validation_error(
        self,
        query: str,
        mode: str,
        limit: int,
        message: str,
    ) -> dict[str, Any]:
        return {
            "status": "validation_error",
            "query": query,
            "mode_requested": mode,
            "mode_resolved": None,
            "results": [],
            "message": message,
            "meta": {
                "cache_hit": False,
                "cache_key_scope": self._user_context.cache_scope,
                "match_strategy": None,
                "total_catalog": 0,
                "applied_limit": limit,
                "capabilities": {"content": True},
            },
        }


def _normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


def _normalize_vendor_code(value: str) -> str:
    normalized = _normalize_text(value)
    return re.sub(r"[-_./\s]+", "", normalized)


def _tokenize(value: str) -> set[str]:
    return {token for token in re.findall(r"\w+", value.lower()) if token}


def _looks_like_vendor_code(value: str) -> bool:
    if not value or " " in value and len(_tokenize(value)) > 1:
        return False

    if not _VENDOR_CODE_PATTERN.fullmatch(value):
        return False

    has_digit = any(char.isdigit() for char in value)
    has_separator = any(char in "-_./ " for char in value)
    return has_digit or has_separator


def _rank_text_match(
    card: dict[str, Any],
    normalized_query: str,
    query_tokens: set[str],
) -> tuple[tuple[float, float, float, float], str] | None:
    title = _normalize_text(card.get("title") or "")
    subject_name = _normalize_text(card.get("subject_name") or "")
    brand = _normalize_text(card.get("brand") or "")

    if title == normalized_query:
        return (5.0, 1.0, 1.0, -float(len(title))), "title_exact"

    if title.startswith(normalized_query):
        return (4.0, 1.0, 1.0, -float(len(title))), "title_prefix"

    title_rank = _score_token_overlap(title, normalized_query, query_tokens)
    if title_rank is not None:
        overlap_ratio, contains_query = title_rank
        return (3.0, overlap_ratio, contains_query, -float(len(title))), "title_token_overlap"

    subject_rank = _score_token_overlap(subject_name, normalized_query, query_tokens)
    if subject_rank is not None:
        overlap_ratio, contains_query = subject_rank
        return (2.0, overlap_ratio, contains_query, -float(len(subject_name or title))), "subject_match"

    brand_rank = _score_token_overlap(brand, normalized_query, query_tokens)
    if brand_rank is not None:
        overlap_ratio, contains_query = brand_rank
        return (1.0, overlap_ratio, contains_query, -float(len(brand or title))), "brand_match"

    return None


def _score_token_overlap(
    haystack: str,
    normalized_query: str,
    query_tokens: set[str],
) -> tuple[float, float] | None:
    if not haystack:
        return None

    if normalized_query and normalized_query in haystack:
        return 1.0, 1.0

    haystack_tokens = _tokenize(haystack)
    if not haystack_tokens or not query_tokens:
        return None

    overlap = query_tokens & haystack_tokens
    if not overlap:
        return None

    return len(overlap) / len(query_tokens), 0.0
