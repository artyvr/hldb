import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from hldb.config import Settings, _parse_env


class ConfigTests(unittest.TestCase):
    def test_parse_env_file(self) -> None:
        data = _parse_env(
            "# comment\n"
            "HLDB_HOST=127.0.0.1\n"
            "export HLDB_PORT=8080\n"
            'HLDB_ICON_REPO="https://example.test/icons"\n'
            "HLDB_PING_TIMEOUT='1.5'\n"
        )
        self.assertEqual(data["HLDB_HOST"], "127.0.0.1")
        self.assertEqual(data["HLDB_PORT"], "8080")
        self.assertEqual(data["HLDB_ICON_REPO"], "https://example.test/icons")
        self.assertEqual(data["HLDB_PING_TIMEOUT"], "1.5")

    def test_settings_accept_env_style_keys(self) -> None:
        settings = Settings(
            {
                "HLDB_HOST": "127.0.0.1",
                "HLDB_PORT": "8088",
                "HLDB_SERVICE_NAME": "panel",
                "HLDB_PUBLIC_DIR": "/tmp/public",
                "HLDB_MAX_BACKGROUND_SIZE": "5242880",
            }
        )
        self.assertEqual(settings.host, "127.0.0.1")
        self.assertEqual(settings.port, 8088)
        self.assertEqual(settings.service_name, "panel")
        self.assertEqual(settings.public_dir, Path("/tmp/public"))
        self.assertEqual(settings.max_background_size, 5_242_880)

    def test_load_variables_env(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "variables.env"
            path.write_text(
                "HLDB_HOST=127.0.0.1\nHLDB_PORT=8081\nHLDB_SERVICE_NAME=demo\n",
                encoding="utf-8",
            )
            with patch.dict(os.environ, {"HLDB_CONFIG": str(path)}, clear=True):
                settings = Settings.load()
            self.assertEqual(settings.host, "127.0.0.1")
            self.assertEqual(settings.port, 8081)
            self.assertEqual(settings.service_name, "demo")

    def test_environment_overrides_file(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "variables.env"
            path.write_text("HLDB_PORT=8081\n", encoding="utf-8")
            with patch.dict(
                os.environ,
                {"HLDB_CONFIG": str(path), "HLDB_PORT": "9090"},
                clear=True,
            ):
                settings = Settings.load()
            self.assertEqual(settings.port, 9090)

    def test_legacy_server_json_is_read_as_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "server.json"
            path.write_text('{"host": "127.0.0.1", "port": 8082}', encoding="utf-8")
            with patch.dict(os.environ, {"HLDB_CONFIG": str(path)}, clear=True):
                settings = Settings.load()
            self.assertEqual(settings.host, "127.0.0.1")
            self.assertEqual(settings.port, 8082)


if __name__ == "__main__":
    unittest.main()
