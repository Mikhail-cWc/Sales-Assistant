import unittest
from unittest.mock import AsyncMock, MagicMock

from app.integrations.wb.analytics_client import WBAnalyticsClient, WBAnalyticsError


def _make_client(analytics_mock=None, sleep_func=None):
    """Создаёт WBAnalyticsClient с замоканным AsyncWBClient."""
    client = WBAnalyticsClient(
        analytics_api_token="test-token",
        sleep_func=sleep_func or AsyncMock(),
    )
    if analytics_mock is not None:
        client._sdk._analytics = analytics_mock
    return client


class TestWBAnalyticsClientFunnel(unittest.IsolatedAsyncioTestCase):
    async def test_get_sales_funnel_products_success(self):
        mock_analytics = MagicMock()
        response = MagicMock()
        response.data = [{"nmId": 1}]
        response.total = 1
        response.cursor = None
        mock_analytics.get_sales_funnel_products = AsyncMock(return_value=response)
        client = _make_client(mock_analytics)
        result = await client.get_sales_funnel_products(
            selected_period={"start": "2024-01-01", "end": "2024-01-07"}
        )
        self.assertEqual(result["data"], [{"nmId": 1}])
        self.assertEqual(result["total"], 1)

    async def test_get_sales_funnel_products_passes_nm_ids(self):
        mock_analytics = MagicMock()
        response = MagicMock(data=[], total=0, cursor=None)
        mock_analytics.get_sales_funnel_products = AsyncMock(return_value=response)
        client = _make_client(mock_analytics)
        await client.get_sales_funnel_products(
            selected_period={"start": "2024-01-01", "end": "2024-01-07"},
            nm_ids=[123, 456],
        )
        call_kwargs = mock_analytics.get_sales_funnel_products.call_args[1]
        self.assertEqual(call_kwargs["nm_ids"], [123, 456])


class TestWBAnalyticsClientErrors(unittest.IsolatedAsyncioTestCase):
    async def test_auth_error_raises_analytics_error(self):
        from wbsdk.exceptions import WBAuthError
        mock_analytics = MagicMock()
        mock_analytics.get_sales_funnel_products = AsyncMock(
            side_effect=WBAuthError("Forbidden", status_code=403)
        )
        client = _make_client(mock_analytics)
        with self.assertRaises(WBAnalyticsError) as ctx:
            await client.get_sales_funnel_products(
                selected_period={"start": "2024-01-01", "end": "2024-01-07"}
            )
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertFalse(ctx.exception.is_capability_error)  # funnel не Jam-gated

    async def test_auth_error_on_jam_endpoint_is_capability_error(self):
        from wbsdk.exceptions import WBAuthError
        mock_analytics = MagicMock()
        mock_analytics.get_search_report = AsyncMock(
            side_effect=WBAuthError("Forbidden", status_code=403)
        )
        client = _make_client(mock_analytics)
        with self.assertRaises(WBAnalyticsError) as ctx:
            await client.get_search_report(
                current_period={"start": "2024-01-01", "end": "2024-01-07"}
            )
        self.assertTrue(ctx.exception.is_capability_error)

    async def test_rate_limit_error_is_retriable(self):
        from wbsdk.exceptions import WBRateLimitError
        mock_analytics = MagicMock()
        response = MagicMock(data=[], total=0, cursor=None)
        mock_analytics.get_sales_funnel_products = AsyncMock(
            side_effect=[
                WBRateLimitError("Rate limit", status_code=429),
                response,
            ]
        )
        sleep_mock = AsyncMock()
        client = _make_client(mock_analytics, sleep_func=sleep_mock)
        # Should retry and succeed on second attempt
        result = await client.get_sales_funnel_products(
            selected_period={"start": "2024-01-01", "end": "2024-01-07"}
        )
        self.assertEqual(mock_analytics.get_sales_funnel_products.call_count, 2)

    async def test_warehouse_remains_task_id_returned_as_string(self):
        mock_analytics = MagicMock()
        mock_analytics.create_warehouse_remains_task = AsyncMock(
            return_value={"taskId": 12345}
        )
        client = _make_client(mock_analytics)
        task_id = await client.create_warehouse_remains_task(date_from="2024-01-07")
        self.assertIsInstance(task_id, str)
        self.assertEqual(task_id, "12345")

    async def test_aclose_closes_sdk(self):
        client = WBAnalyticsClient(analytics_api_token="tok")
        client._sdk.close = AsyncMock()
        await client.aclose()
        client._sdk.close.assert_called_once()
