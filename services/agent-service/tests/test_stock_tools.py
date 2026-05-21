import json
import unittest
from unittest.mock import AsyncMock, MagicMock

from app.agent.tools.session_cache import SessionToolCache
from app.agent.tools.stock import create_product_diagnose_tool, create_stock_snapshot_tool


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


class TestStockSnapshotTool(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.service = _make_service("stock_snapshot")
        factory = _make_factory(self.service)
        self.tool = create_stock_snapshot_tool(
            factory, session_tool_cache=SessionToolCache(), ttl_seconds=60,
        )

    async def test_dispatches_to_service(self):
        result = await self.tool.ainvoke({})
        data = json.loads(result)
        self.assertEqual(data["action"], "stock_snapshot")
        self.service.stock_snapshot.assert_called_once()

    async def test_returns_json_string(self):
        result = await self.tool.ainvoke({})
        self.assertIsInstance(result, str)
        json.loads(result)

    async def test_passes_nm_ids(self):
        await self.tool.ainvoke({"nm_ids": [111, 222]})
        call_kwargs = self.service.stock_snapshot.call_args.kwargs
        self.assertEqual(call_kwargs["nm_ids"], [111, 222])

    async def test_passes_date_from(self):
        await self.tool.ainvoke({"date_from": "2024-03-01"})
        call_kwargs = self.service.stock_snapshot.call_args.kwargs
        self.assertEqual(call_kwargs["date_from"], "2024-03-01")

    async def test_unexpected_exception_returns_upstream_error(self):
        self.service.stock_snapshot = AsyncMock(side_effect=RuntimeError("boom"))
        result = await self.tool.ainvoke({})
        data = json.loads(result)
        self.assertEqual(data["status"], "upstream_error")


class TestProductDiagnoseTool(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.service = _make_service("product_diagnose")
        factory = _make_factory(self.service)
        self.tool = create_product_diagnose_tool(
            factory, session_tool_cache=SessionToolCache(), ttl_seconds=60,
        )

    async def test_dispatches_to_service(self):
        result = await self.tool.ainvoke({"nm_id": 123})
        data = json.loads(result)
        self.assertEqual(data["action"], "product_diagnose")
        self.service.product_diagnose.assert_called_once()

    async def test_passes_nm_id_as_int(self):
        await self.tool.ainvoke({"nm_id": 456})
        call_kwargs = self.service.product_diagnose.call_args.kwargs
        self.assertEqual(call_kwargs["nm_id"], 456)
        self.assertIsInstance(call_kwargs["nm_id"], int)

    async def test_returns_json_string(self):
        result = await self.tool.ainvoke({"nm_id": 123})
        self.assertIsInstance(result, str)
        json.loads(result)

    async def test_include_search_default_true(self):
        await self.tool.ainvoke({"nm_id": 123})
        call_kwargs = self.service.product_diagnose.call_args.kwargs
        self.assertTrue(call_kwargs["include_search"])

    async def test_include_search_false(self):
        await self.tool.ainvoke({"nm_id": 123, "include_search": False})
        call_kwargs = self.service.product_diagnose.call_args.kwargs
        self.assertFalse(call_kwargs["include_search"])

    async def test_unexpected_exception_returns_upstream_error(self):
        self.service.product_diagnose = AsyncMock(side_effect=RuntimeError("boom"))
        result = await self.tool.ainvoke({"nm_id": 123})
        data = json.loads(result)
        self.assertEqual(data["status"], "upstream_error")
