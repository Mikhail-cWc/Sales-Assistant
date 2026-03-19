import json
import unittest
from unittest.mock import AsyncMock, MagicMock

from app.agent.tools.analytics import create_analytics_tool


def _make_tool():
    service = MagicMock()
    for method in [
        "funnel_overview", "funnel_history", "search_overview",
        "search_texts", "search_orders", "stock_snapshot", "product_diagnose",
    ]:
        ok_envelope = {
            "status": "ok", "action": method, "summary": "ok",
            "data": {}, "warnings": [], "errors": [], "meta": {}
        }
        setattr(service, method, AsyncMock(return_value=ok_envelope))
    return create_analytics_tool(service), service


class TestAnalyticsToolDispatch(unittest.IsolatedAsyncioTestCase):
    async def test_funnel_overview_dispatches(self):
        tool_fn, service = _make_tool()
        result = await tool_fn.ainvoke({"action": "funnel_overview"})
        data = json.loads(result)
        self.assertEqual(data["action"], "funnel_overview")
        service.funnel_overview.assert_called_once()

    async def test_funnel_history_rejects_empty_nm_ids(self):
        tool_fn, _ = _make_tool()
        result = await tool_fn.ainvoke({"action": "funnel_history", "nm_ids": []})
        data = json.loads(result)
        self.assertEqual(data["status"], "validation_error")

    async def test_funnel_history_rejects_21_nm_ids(self):
        tool_fn, _ = _make_tool()
        result = await tool_fn.ainvoke({
            "action": "funnel_history",
            "nm_ids": list(range(21)),
        })
        data = json.loads(result)
        self.assertEqual(data["status"], "validation_error")

    async def test_product_diagnose_rejects_multiple_nm_ids(self):
        tool_fn, _ = _make_tool()
        result = await tool_fn.ainvoke({
            "action": "product_diagnose",
            "nm_ids": [1, 2],
        })
        data = json.loads(result)
        self.assertEqual(data["status"], "validation_error")

    async def test_search_orders_rejects_31_texts(self):
        tool_fn, _ = _make_tool()
        result = await tool_fn.ainvoke({
            "action": "search_orders",
            "nm_ids": [123],
            "search_texts": [f"q{i}" for i in range(31)],
        })
        data = json.loads(result)
        self.assertEqual(data["status"], "validation_error")

    async def test_returns_json_string(self):
        tool_fn, _ = _make_tool()
        result = await tool_fn.ainvoke({"action": "funnel_overview"})
        self.assertIsInstance(result, str)
        json.loads(result)  # должно не упасть

    async def test_unknown_action_returns_validation_error(self):
        tool_fn, _ = _make_tool()
        result = await tool_fn.ainvoke({"action": "nonexistent_action"})
        data = json.loads(result)
        self.assertEqual(data["status"], "validation_error")

    async def test_unexpected_exception_returns_upstream_error(self):
        service = MagicMock()
        service.funnel_overview = AsyncMock(side_effect=RuntimeError("boom"))
        tool_fn = create_analytics_tool(service)
        result = await tool_fn.ainvoke({"action": "funnel_overview"})
        data = json.loads(result)
        self.assertEqual(data["status"], "upstream_error")
