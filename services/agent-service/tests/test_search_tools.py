import json
import unittest
from unittest.mock import AsyncMock, MagicMock

from app.agent.tools.search import (
    create_search_orders_tool,
    create_search_overview_tool,
    create_search_texts_tool,
)
from app.agent.tools.session_cache import SessionToolCache


def _make_service(*methods):
    service = MagicMock()
    for method in methods:
        ok_envelope = {
            "status": "ok", "action": method, "summary": "ok",
            "data": {}, "warnings": [], "errors": [], "meta": {},
        }
        setattr(service, method, AsyncMock(return_value=ok_envelope))
    return service


def _make_factory(service):
    bundle = MagicMock()
    bundle.analytics_service = service
    factory = MagicMock()
    factory.for_current_user.return_value = bundle
    return factory


class TestSearchOverviewTool(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.service = _make_service("search_overview")
        factory = _make_factory(self.service)
        self.tool = create_search_overview_tool(
            factory, session_tool_cache=SessionToolCache(), ttl_seconds=60,
        )

    async def test_dispatches_to_service(self):
        result = await self.tool.ainvoke({})
        data = json.loads(result)
        self.assertEqual(data["action"], "search_overview")
        self.service.search_overview.assert_called_once()

    async def test_returns_json_string(self):
        result = await self.tool.ainvoke({})
        self.assertIsInstance(result, str)
        json.loads(result)

    async def test_unexpected_exception_returns_upstream_error(self):
        self.service.search_overview = AsyncMock(side_effect=RuntimeError("boom"))
        result = await self.tool.ainvoke({})
        data = json.loads(result)
        self.assertEqual(data["status"], "upstream_error")


class TestSearchTextsTool(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.service = _make_service("search_texts")
        factory = _make_factory(self.service)
        self.tool = create_search_texts_tool(
            factory, session_tool_cache=SessionToolCache(), ttl_seconds=60,
        )

    async def test_dispatches_to_service(self):
        result = await self.tool.ainvoke({"nm_id": 123})
        data = json.loads(result)
        self.assertEqual(data["action"], "search_texts")
        self.service.search_texts.assert_called_once()

    async def test_passes_nm_id_as_int(self):
        await self.tool.ainvoke({"nm_id": 456})
        call_kwargs = self.service.search_texts.call_args.kwargs
        self.assertEqual(call_kwargs["nm_id"], 456)
        self.assertIsInstance(call_kwargs["nm_id"], int)

    async def test_returns_json_string(self):
        result = await self.tool.ainvoke({"nm_id": 123})
        self.assertIsInstance(result, str)
        json.loads(result)

    async def test_unexpected_exception_returns_upstream_error(self):
        self.service.search_texts = AsyncMock(side_effect=RuntimeError("boom"))
        result = await self.tool.ainvoke({"nm_id": 123})
        data = json.loads(result)
        self.assertEqual(data["status"], "upstream_error")


class TestSearchOrdersTool(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.service = _make_service("search_orders")
        factory = _make_factory(self.service)
        self.tool = create_search_orders_tool(
            factory, session_tool_cache=SessionToolCache(), ttl_seconds=60,
        )

    async def test_dispatches_to_service(self):
        result = await self.tool.ainvoke({"nm_id": 123, "search_texts": ["кроссовки", "кеды"]})
        data = json.loads(result)
        self.assertEqual(data["action"], "search_orders")
        self.service.search_orders.assert_called_once()

    async def test_passes_nm_id_as_int(self):
        await self.tool.ainvoke({"nm_id": 789, "search_texts": ["запрос"]})
        call_kwargs = self.service.search_orders.call_args.kwargs
        self.assertEqual(call_kwargs["nm_id"], 789)
        self.assertIsInstance(call_kwargs["nm_id"], int)

    async def test_passes_search_texts(self):
        texts = ["кроссовки", "кеды", "обувь"]
        await self.tool.ainvoke({"nm_id": 123, "search_texts": texts})
        call_kwargs = self.service.search_orders.call_args.kwargs
        self.assertEqual(call_kwargs["search_texts"], texts)

    async def test_returns_json_string(self):
        result = await self.tool.ainvoke({"nm_id": 123, "search_texts": ["запрос"]})
        self.assertIsInstance(result, str)
        json.loads(result)

    async def test_unexpected_exception_returns_upstream_error(self):
        self.service.search_orders = AsyncMock(side_effect=RuntimeError("boom"))
        result = await self.tool.ainvoke({"nm_id": 123, "search_texts": ["q"]})
        data = json.loads(result)
        self.assertEqual(data["status"], "upstream_error")
