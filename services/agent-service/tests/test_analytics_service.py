import unittest
from unittest.mock import AsyncMock, MagicMock

from app.integrations.wb.analytics_cache import TTLCache
from app.integrations.wb.analytics_client import WBAnalyticsError
from app.integrations.wb.analytics_service import CAPABILITY_SEARCH_KEY, WBAnalyticsService


def _make_service(client_mock=None):
    client = client_mock or MagicMock()
    return WBAnalyticsService(client=client, cache=TTLCache())


class TestPeriodDefaults(unittest.IsolatedAsyncioTestCase):
    async def test_funnel_overview_applies_default_selected_period(self):
        client = MagicMock()
        client.get_sales_funnel_products = AsyncMock(
            return_value={"data": [], "total": 0, "cursor": None}
        )
        service = _make_service(client)
        result = await service.funnel_overview()
        call_kwargs = client.get_sales_funnel_products.call_args[1]
        self.assertIn("selected_period", call_kwargs)
        period = call_kwargs["selected_period"]
        self.assertIn("start", period)
        self.assertIn("end", period)

    async def test_funnel_overview_uses_provided_period(self):
        client = MagicMock()
        client.get_sales_funnel_products = AsyncMock(
            return_value={"data": [], "total": 0, "cursor": None}
        )
        service = _make_service(client)
        period = {"start": "2024-01-01", "end": "2024-01-07"}
        await service.funnel_overview(selected_period=period)
        call_kwargs = client.get_sales_funnel_products.call_args[1]
        self.assertEqual(call_kwargs["selected_period"], period)


class TestEnvelope(unittest.IsolatedAsyncioTestCase):
    async def test_funnel_overview_returns_ok_envelope(self):
        client = MagicMock()
        client.get_sales_funnel_products = AsyncMock(
            return_value={"data": [{"nmId": 1}], "total": 1, "cursor": None}
        )
        service = _make_service(client)
        result = await service.funnel_overview()
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["action"], "funnel_overview")
        self.assertIn("data", result)
        self.assertIn("meta", result)
        self.assertIn("sdk_methods_used", result["meta"])

    async def test_funnel_overview_upstream_error_envelope(self):
        client = MagicMock()
        client.get_sales_funnel_products = AsyncMock(
            side_effect=WBAnalyticsError("API down", status_code=500)
        )
        service = _make_service(client)
        result = await service.funnel_overview()
        self.assertEqual(result["status"], "upstream_error")
        self.assertTrue(len(result["errors"]) > 0)


class TestFunnelHistory(unittest.IsolatedAsyncioTestCase):
    async def test_funnel_history_validates_nm_ids_count(self):
        service = _make_service()
        result = await service.funnel_history(nm_ids=[])
        self.assertEqual(result["status"], "validation_error")

    async def test_funnel_history_validates_max_20(self):
        service = _make_service()
        result = await service.funnel_history(nm_ids=list(range(21)))
        self.assertEqual(result["status"], "validation_error")


class TestStockSnapshot(unittest.IsolatedAsyncioTestCase):
    async def test_returns_warehouse_remains_on_success(self):
        csv_bytes = b"nmId,quantity\r\n123,5\r\n"
        client = MagicMock()
        client.create_warehouse_remains_task = AsyncMock(return_value="42")
        client.get_warehouse_remains_task_status = AsyncMock(return_value="done")
        client.get_warehouse_remains_task_download = AsyncMock(return_value=csv_bytes)
        service = WBAnalyticsService(client, TTLCache(), sleep_func=AsyncMock())
        result = await service.stock_snapshot()
        self.assertEqual(result["status"], "ok")
        self.assertIn("warehouse_remains", result["meta"]["sources"])

    async def test_falls_back_to_stocks_products_on_task_error(self):
        client = MagicMock()
        client.create_warehouse_remains_task = AsyncMock(
            side_effect=WBAnalyticsError("error", status_code=500)
        )
        client.get_stocks_products = AsyncMock(
            return_value={"data": [{"nmId": 1}], "total": 1}
        )
        service = WBAnalyticsService(client, TTLCache(), sleep_func=AsyncMock())
        result = await service.stock_snapshot()
        self.assertEqual(result["status"], "ok")
        self.assertIn("stocks_products", result["meta"]["sources"])
        self.assertTrue(len(result["warnings"]) > 0)

    async def test_returns_partial_when_all_fallbacks_fail(self):
        client = MagicMock()
        client.create_warehouse_remains_task = AsyncMock(
            side_effect=WBAnalyticsError("error", status_code=500)
        )
        client.get_stocks_products = AsyncMock(
            side_effect=WBAnalyticsError("error", status_code=500)
        )
        service = WBAnalyticsService(client, TTLCache(), sleep_func=AsyncMock())
        result = await service.stock_snapshot()
        self.assertIn(result["status"], ("partial", "upstream_error"))

    async def test_polling_timeout_triggers_fallback(self):
        # Polling всегда возвращает "processing" → timeout → fallback
        client = MagicMock()
        client.create_warehouse_remains_task = AsyncMock(return_value="99")
        client.get_warehouse_remains_task_status = AsyncMock(return_value="processing")
        client.get_stocks_products = AsyncMock(
            return_value={"data": [], "total": 0}
        )
        call_count = 0
        async def fake_sleep(n):
            nonlocal call_count
            call_count += 1
            if call_count > 3:
                raise Exception("too many polls")  # защита от бесконечного цикла в тесте
        service = WBAnalyticsService(client, TTLCache(), sleep_func=fake_sleep)
        # В тесте используем маленький timeout
        service._poll_timeout = 5.0  # override для теста
        result = await service.stock_snapshot()
        # Должен упасть в fallback, не зависнуть
        self.assertIsNotNone(result)


class TestSearchActions(unittest.IsolatedAsyncioTestCase):
    async def test_search_overview_returns_capability_unavailable_when_cached(self):
        client = MagicMock()
        cache = TTLCache()
        cache.set(CAPABILITY_SEARCH_KEY, False, 3600)
        service = WBAnalyticsService(client, cache)
        result = await service.search_overview()
        self.assertEqual(result["status"], "capability_unavailable")
        client.get_search_report.assert_not_called()

    async def test_search_overview_caches_jam_unavailability_on_403(self):
        client = MagicMock()
        client.get_search_report = AsyncMock(
            side_effect=WBAnalyticsError(
                "Forbidden", status_code=403, is_capability_error=True
            )
        )
        cache = TTLCache()
        service = WBAnalyticsService(client, cache)
        result = await service.search_overview()
        self.assertEqual(result["status"], "capability_unavailable")
        self.assertIsNotNone(cache.get(CAPABILITY_SEARCH_KEY))

    async def test_search_overview_does_not_cache_on_500(self):
        client = MagicMock()
        client.get_search_report = AsyncMock(
            side_effect=WBAnalyticsError(
                "Server error", status_code=500, is_capability_error=False
            )
        )
        cache = TTLCache()
        service = WBAnalyticsService(client, cache)
        result = await service.search_overview()
        self.assertEqual(result["status"], "upstream_error")
        self.assertIsNone(cache.get(CAPABILITY_SEARCH_KEY))

    async def test_search_orders_validates_max_period(self):
        service = _make_service()
        result = await service.search_orders(
            nm_id=123,
            search_texts=["запрос"],
            current_period={"start": "2024-01-01", "end": "2024-01-10"},  # 10 дней > 7
        )
        self.assertEqual(result["status"], "validation_error")

    async def test_search_orders_validates_max_30_texts(self):
        service = _make_service()
        result = await service.search_orders(
            nm_id=123,
            search_texts=[f"q{i}" for i in range(31)],
            current_period={"start": "2024-01-01", "end": "2024-01-05"},
        )
        self.assertEqual(result["status"], "validation_error")


class TestProductDiagnose(unittest.IsolatedAsyncioTestCase):
    async def test_returns_funnel_and_stock_without_search(self):
        client = MagicMock()
        client.get_sales_funnel_products = AsyncMock(
            return_value={"data": [{"nmId": 123}], "total": 1, "cursor": None}
        )
        client.create_warehouse_remains_task = AsyncMock(
            side_effect=WBAnalyticsError("err", status_code=500)
        )
        client.get_stocks_products = AsyncMock(
            return_value={"data": [{"nmId": 123, "quantity": 5}], "total": 1}
        )
        service = WBAnalyticsService(client, TTLCache(), sleep_func=AsyncMock())
        result = await service.product_diagnose(nm_id=123, include_search=False)
        self.assertIn(result["status"], ("ok", "partial"))
        self.assertIsNotNone(result["data"]["funnel"])
        self.assertIsNone(result["data"]["search"])

    async def test_skips_search_when_jam_cached_unavailable(self):
        client = MagicMock()
        client.get_sales_funnel_products = AsyncMock(
            return_value={"data": [], "total": 0, "cursor": None}
        )
        client.create_warehouse_remains_task = AsyncMock(
            side_effect=WBAnalyticsError("err", status_code=500)
        )
        client.get_stocks_products = AsyncMock(
            return_value={"data": [], "total": 0}
        )
        cache = TTLCache()
        cache.set(CAPABILITY_SEARCH_KEY, False, 3600)
        service = WBAnalyticsService(client, cache, sleep_func=AsyncMock())
        result = await service.product_diagnose(nm_id=123, include_search=True)
        self.assertIsNone(result["data"]["search"])
        self.assertTrue(any("Jam" in w or "search" in w.lower() for w in result["warnings"]))
        client.get_search_report.assert_not_called()

    async def test_marks_search_unavailable_on_capability_error(self):
        client = MagicMock()
        client.get_sales_funnel_products = AsyncMock(
            return_value={"data": [], "total": 0, "cursor": None}
        )
        client.create_warehouse_remains_task = AsyncMock(
            side_effect=WBAnalyticsError("err", status_code=500)
        )
        client.get_stocks_products = AsyncMock(
            return_value={"data": [], "total": 0}
        )
        client.get_search_report = AsyncMock(
            side_effect=WBAnalyticsError(
                "Forbidden", status_code=403, is_capability_error=True
            )
        )
        cache = TTLCache()
        service = WBAnalyticsService(client, cache, sleep_func=AsyncMock())
        await service.product_diagnose(nm_id=123, include_search=True)
        self.assertIsNotNone(cache.get(CAPABILITY_SEARCH_KEY))
