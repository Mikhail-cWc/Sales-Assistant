import os
import importlib
import unittest
from unittest.mock import patch


class TestWBAnalyticsConfig(unittest.TestCase):
    def setUp(self):
        # Force reimport of config module to pick up env changes
        import app.config
        importlib.reload(app.config)

    def test_analytics_enabled_without_token_ok(self):
        """Config loading itself should not raise — validation is in main.py."""
        env = {
            "LLM_API_KEY": "k",
            "EMBEDDINGS_API_KEY": "k",
            "WB_ANALYTICS_TOOL_ENABLED": "true",
            "WB_ANALYTICS_API_TOKEN": "",
        }
        with patch.dict(os.environ, env, clear=False):
            import app.config
            importlib.reload(app.config)
            config = app.config.Config.from_env()
            self.assertTrue(config.wb_analytics.enabled)
            self.assertEqual(config.wb_analytics.analytics_api_token, "")

    def test_analytics_enabled_with_token_ok(self):
        env = {
            "LLM_API_KEY": "k",
            "EMBEDDINGS_API_KEY": "k",
            "WB_ANALYTICS_TOOL_ENABLED": "true",
            "WB_ANALYTICS_API_TOKEN": "test-token",
        }
        with patch.dict(os.environ, env, clear=False):
            import app.config
            importlib.reload(app.config)
            config = app.config.Config.from_env()
            self.assertEqual(config.wb_analytics.analytics_api_token, "test-token")

    def test_analytics_disabled_by_default(self):
        env = {"LLM_API_KEY": "k", "EMBEDDINGS_API_KEY": "k"}
        # Remove any existing WB_ANALYTICS_TOOL_ENABLED
        clean_env = {k: v for k, v in os.environ.items()
                     if k != "WB_ANALYTICS_TOOL_ENABLED"}
        clean_env.update(env)
        with patch.dict(os.environ, clean_env, clear=True):
            import app.config
            importlib.reload(app.config)
            config = app.config.Config.from_env()
            self.assertFalse(config.wb_analytics.enabled)

    def test_analytics_defaults(self):
        env = {"LLM_API_KEY": "k", "EMBEDDINGS_API_KEY": "k"}
        with patch.dict(os.environ, env, clear=True):
            import app.config
            importlib.reload(app.config)
            config = app.config.Config.from_env()
            self.assertEqual(config.wb_analytics.timeout_seconds, 30)
            self.assertEqual(config.wb_analytics.max_retries, 3)
            self.assertAlmostEqual(config.wb_analytics.retry_base_delay_seconds, 1.0)
            self.assertAlmostEqual(config.wb_analytics.retry_max_delay_seconds, 30.0)
