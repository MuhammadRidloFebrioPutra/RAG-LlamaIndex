import unittest
from unittest.mock import patch

from pydantic import ValidationError

from app.config import ConfigurationError, Settings
from app.database import postgres_url


class SettingsTests(unittest.TestCase):
    def settings(self, **values):
        with patch.dict("os.environ", {}, clear=True):
            return Settings(_env_file=None, **values)

    def test_table_list_strips_blank_names(self):
        self.assertEqual(self.settings(sql_tables=" products, ,orders ").tables, ["products", "orders"])

    def test_limits_reject_unbounded_retrieval(self):
        for field, value in [("sql_max_rows", 0), ("rag_top_k", 100), ("sql_timeout_ms", -1)]:
            with self.subTest(field=field), self.assertRaises(ValidationError):
                self.settings(**{field: value})

    def test_secrets_not_exposed_in_settings_repr(self):
        settings = self.settings(openai_api_key="test-secret-key")
        self.assertNotIn("test-secret-key", repr(settings))

    def test_postgres_driver_conversion_preserves_credentials(self):
        url = postgres_url("postgresql://reader:p%40ss@localhost:5432/agent")
        self.assertEqual(url.drivername, "postgresql+psycopg2")
        self.assertEqual(url.password, "p@ss")

    def test_missing_or_unsupported_database_rejected(self):
        for value in ["", "sqlite:///local.db"]:
            with self.subTest(value=value), self.assertRaises(ConfigurationError):
                postgres_url(value)


if __name__ == "__main__":
    unittest.main()
