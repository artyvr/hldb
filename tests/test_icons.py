import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from hldb.config import Settings
from hldb.icons import IconResolver


class IconTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        root = Path(self.temporary.name)
        self.icons = root / "icons"
        self.icons.mkdir()
        (self.icons / "nginx.svg").write_text("<svg></svg>", encoding="utf-8")
        self.settings = Settings(
            {
                "host": "127.0.0.1",
                "port": 0,
                "public_dir": root / "public",
                "services_path": root / "services.json",
                "icons_dir": self.icons,
            }
        )
        self.resolver = IconResolver(self.settings)

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def test_list_icons(self) -> None:
        self.assertEqual(self.resolver.list(), {"icons": ["nginx.svg"]})

    def test_existing_icon(self) -> None:
        with patch.object(self.resolver, "_download", return_value=False) as download:
            path, downloaded = self.resolver.resolve("icons/nginx.svg", "Nginx")
        self.assertEqual(path, "icons/nginx.svg")
        self.assertFalse(downloaded)
        download.assert_not_called()

    def test_download_by_name(self) -> None:
        with patch.object(self.resolver, "_download", return_value=True) as download:
            path, downloaded = self.resolver.resolve("", "Future Service")
        self.assertEqual(path, "icons/future-service.svg")
        self.assertTrue(downloaded)
        download.assert_called_once_with("future-service.svg")

    def test_external_url_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self.resolver.resolve("http://127.0.0.1/evil.svg", "Evil")

    def test_default_repo_uses_dashboard_icon_layout(self) -> None:
        self.assertEqual(
            self.resolver._repo_urls("nginx.svg"),
            [self.settings.icon_repo.rstrip("/") + "/svg/nginx.svg"],
        )

    def test_configured_repo_urls(self) -> None:
        app_settings = Mock()
        app_settings.load.return_value = {
            "iconRepo": "https://icons.example.test/base/"
        }
        resolver = IconResolver(self.settings, app_settings)

        self.assertEqual(
            resolver._repo_urls("future-service.svg"),
            [
                "https://icons.example.test/base/svg/future-service.svg",
                "https://icons.example.test/base/future-service.svg",
            ],
        )
        self.assertIn("icons.example.test", resolver._allowed_hosts())

    def test_configured_repo_template(self) -> None:
        app_settings = Mock()
        app_settings.load.return_value = {
            "iconRepo": "https://icons.example.test/{folder}/{name}.{ext}"
        }
        resolver = IconResolver(self.settings, app_settings)

        self.assertEqual(
            resolver._repo_urls("future-service.png"),
            ["https://icons.example.test/png/future-service.png"],
        )

    def test_external_url_from_configured_repo_host(self) -> None:
        app_settings = Mock()
        app_settings.load.return_value = {"iconRepo": "https://icons.example.test/base"}
        resolver = IconResolver(self.settings, app_settings)

        with patch.object(resolver, "_download", return_value=True) as download:
            path, downloaded = resolver.resolve(
                "https://icons.example.test/icons/foo.svg", "Foo"
            )
        self.assertEqual(path, "icons/foo.svg")
        self.assertTrue(downloaded)
        download.assert_called_once_with(
            "foo.svg", "https://icons.example.test/icons/foo.svg"
        )


if __name__ == "__main__":
    unittest.main()
