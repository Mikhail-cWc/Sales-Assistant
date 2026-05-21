import json
import unittest
from unittest.mock import AsyncMock, MagicMock

from app.agent.tools.funnel import create_funnel_history_tool, create_funnel_overview_tool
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


class TestFunnelOverviewTool(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.service = _make_service("funnel_overview")
        factory = _make_factory(self.service)
        self.tool = create_funnel_overview_tool(
            factory, session_tool_cache=SessionToolCache(), ttl_seconds=60,
        )

    async def test_dispatches_to_service(self):
        result = await self.tool.ainvoke({})
        data = json.loads(result)
        self.assertEqual(data["action"], "funnel_overview")
        self.service.funnel_overview.assert_called_once()

    async def test_returns_json_string(self):
        result = await self.tool.ainvoke({})
        self.assertIsInstance(result, str)
        json.loads(result)

    async def test_passes_nm_ids(self):
        await self.tool.ainvoke({"nm_ids": [111, 222]})
        call_kwargs = self.service.funnel_overview.call_args.kwargs
        self.assertEqual(call_kwargs["nm_ids"], [111, 222])

    async def test_passes_period(self):
        period = {"start": "2024-01-01", "end": "2024-01-07"}
        await self.tool.ainvoke({"selected_period": period})
        call_kwargs = self.service.funnel_overview.call_args.kwargs
        self.assertEqual(call_kwargs["selected_period"], period)

    async def test_unexpected_exception_returns_upstream_error(self):
        self.service.funnel_overview = AsyncMock(side_effect=RuntimeError("boom"))
        result = await self.tool.ainvoke({})
        data = json.loads(result)
        self.assertEqual(data["status"], "upstream_error")


class TestFunnelHistoryTool(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.service = _make_service("funnel_history")
        factory = _make_factory(self.service)
        self.tool = create_funnel_history_tool(
            factory, session_tool_cache=SessionToolCache(), ttl_seconds=60,
        )

    async def test_dispatches_to_service(self):
        result = await self.tool.ainvoke({"nm_ids": [123]})
        data = json.loads(result)
        self.assertEqual(data["action"], "funnel_history")
        self.service.funnel_history.assert_called_once()

    async def test_returns_json_string(self):
        result = await self.tool.ainvoke({"nm_ids": [123]})
        self.assertIsInstance(result, str)
        json.loads(result)

    async def test_passes_nm_ids(self):
        nm_ids = [1, 2, 3]
        await self.tool.ainvoke({"nm_ids": nm_ids})
        call_kwargs = self.service.funnel_history.call_args.kwargs
        self.assertEqual(call_kwargs["nm_ids"], nm_ids)

    async def test_unexpected_exception_returns_upstream_error(self):
        self.service.funnel_history = AsyncMock(side_effect=RuntimeError("boom"))
        result = await self.tool.ainvoke({"nm_ids": [123]})
        data = json.loads(result)
        self.assertEqual(data["status"], "upstream_error")
