import json
import shutil
import tempfile
import unittest
from pathlib import Path

from hldb.app_settings import AppSettings
from hldb.config import Settings
from hldb.i18n import set_request_language

TEMPLATE = Path(__file__).resolve().parents[1] / "config" / "theme.template.json"


class AppSettingsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        root = Path(self.temporary.name)
        self.public = root / "public"
        images = self.public / "assets" / "images"
        images.mkdir(parents=True)
        (images / "background.jpg").write_bytes(b"jpg")
        (images / "aurora.svg").write_text("<svg></svg>", encoding="utf-8")

        self.template_path = root / "theme.template.json"
        shutil.copy2(TEMPLATE, self.template_path)

        self.services_path = root / "services.json"
        self.services_path.write_text(
            json.dumps(
                {
                    "title": "Старый заголовок",
                    "subtitle": "Старый подзаголовок",
                    "refreshInterval": 120,
                    "services": [{"name": "Old", "host": "192.0.2.1"}],
                }
            ),
            encoding="utf-8",
        )

        self.settings = Settings(
            {
                "host": "127.0.0.1",
                "port": 0,
                "public_dir": self.public,
                "services_path": self.services_path,
                "settings_path": root / "settings.json",
                "theme_template_path": self.template_path,
                "backgrounds_dir": images,
                "icons_dir": self.public / "icons",
            }
        )
        self.store = AppSettings(self.settings)

    def tearDown(self) -> None:
        set_request_language("ru")
        self.temporary.cleanup()

    def test_migration_from_services_json(self) -> None:
        data = self.store.load()
        self.assertEqual(data["title"], "Старый заголовок")
        self.assertEqual(data["refreshInterval"], 120)
        self.assertEqual(data["language"], "ru")
        self.assertEqual(data["background"], "assets/images/background.jpg")
        self.assertEqual(data["backgroundBlur"], 14)
        self.assertEqual(data["theme"]["accent"], "#b59790")
        self.assertFalse(data["showHeading"])
        self.assertEqual(data["iconRepo"], self.settings.icon_repo)

        services = json.loads(self.services_path.read_text(encoding="utf-8"))
        self.assertNotIn("title", services)
        self.assertNotIn("refreshInterval", services)
        self.assertEqual(len(services["services"]), 1)

        saved = json.loads(self.settings.settings_path.read_text(encoding="utf-8"))
        self.assertEqual(saved["title"], "Старый заголовок")

    def test_save_and_validate(self) -> None:
        self.store.load()
        payload = {
            "title": "Мой дашборд",
            "subtitle": "Новый",
            "showHeading": True,
            "refreshInterval": 30,
            "language": "en",
            "iconRepo": "https://icons.example.test/dashboard/",
            "background": "assets/images/aurora.svg",
            "backgroundBlur": 24,
            "themeName": "aurora",
            "theme": {"accent": "#123abc", "bg": "101"},
        }
        saved = self.store.save(payload)
        self.assertEqual(saved["theme"]["accent"], "#123abc")
        self.assertEqual(saved["theme"]["bg"], "#110011")
        self.assertEqual(saved["background"], "assets/images/aurora.svg")
        self.assertEqual(saved["backgroundBlur"], 24)
        self.assertTrue(saved["showHeading"])
        self.assertEqual(saved["language"], "en")
        self.assertEqual(saved["iconRepo"], "https://icons.example.test/dashboard")

        again = self.store.load()
        self.assertEqual(again["title"], "Мой дашборд")
        self.assertTrue(again["showHeading"])
        self.assertEqual(again["language"], "en")
        self.assertEqual(again["iconRepo"], "https://icons.example.test/dashboard")
        self.assertEqual(again["backgroundBlur"], 24)

        self.assertEqual(self.store.save({"language": "de"})["language"], "de")
        self.assertEqual(self.store.save({"language": "EN_us"})["language"], "en-us")
        self.assertEqual(self.store.save({"language": "not-a-language"})["language"], "ru")

        self.assertEqual(self.store.save({"backgroundBlur": 999})["backgroundBlur"], 40)
        self.assertEqual(self.store.save({"backgroundBlur": -5})["backgroundBlur"], 0)
        self.assertEqual(self.store.save({"backgroundBlur": "abc"})["backgroundBlur"], 14)

        with self.assertRaises(ValueError):
            self.store.save({"background": "assets/images/../../etc/passwd"})
        with self.assertRaises(ValueError):
            self.store.save({"theme": {"accent": "not-a-color"}})
        for invalid_repo in (
            "ftp://example.test/icons",
            "https://user:secret@example.test/icons",
            "https://example.test/icons?token=1",
            "not-a-url",
        ):
            with self.assertRaises(ValueError):
                self.store.save({"iconRepo": invalid_repo})

        template_data = json.loads(self.template_path.read_text(encoding="utf-8"))
        template_data["colors"].append(
            {"key": "accent3", "label": "Третий акцент", "default": "#445566"}
        )
        self.template_path.write_text(
            json.dumps(template_data, ensure_ascii=False), encoding="utf-8"
        )
        saved = self.store.save({"theme": {"accent3": "#778899"}})
        self.assertEqual(saved["theme"]["accent3"], "#778899")

    def test_backgrounds(self) -> None:
        result = self.store.backgrounds()
        paths = [item["path"] for item in result["backgrounds"]]
        self.assertEqual(
            paths,
            ["assets/images/aurora.svg", "assets/images/background.jpg"],
        )
        self.assertEqual(result["default"], "assets/images/background.jpg")
        self.assertEqual(result["maxSize"], self.settings.max_background_size)
        self.assertEqual(result["formats"], ["image/jpeg", "image/png", "image/webp"])

    def test_background_upload(self) -> None:
        png = b"\x89PNG\r\n\x1a\n" + b"hldb-png"
        first = self.store.save_background(png, "image/png")
        self.assertTrue(first["path"].startswith("assets/images/upload-"))
        self.assertTrue(first["path"].endswith(".png"))
        self.assertTrue((self.settings.backgrounds_dir / first["name"]).is_file())
        self.assertEqual(first["size"], len(png))

        # Повторная загрузка того же содержимого переиспользует файл.
        second = self.store.save_background(png, "image/png")
        self.assertEqual(first, second)

        jpeg = self.store.save_background(b"\xff\xd8\xff\xe0jpeg-data", "image/jpeg")
        self.assertTrue(jpeg["path"].endswith(".jpg"))
        webp = self.store.save_background(
            b"RIFF\x10\x00\x00\x00WEBPwebp-data", "image/webp"
        )
        self.assertTrue(webp["path"].endswith(".webp"))

        paths = [item["path"] for item in self.store.backgrounds()["backgrounds"]]
        for uploaded in (first, jpeg, webp):
            self.assertIn(uploaded["path"], paths)

        saved = self.store.save({"background": first["path"]})
        self.assertEqual(saved["background"], first["path"])

        with self.assertRaisesRegex(ValueError, "JPG, PNG и WebP"):
            self.store.save_background(b"<html></html>", "text/html")
        with self.assertRaisesRegex(ValueError, "Пустой"):
            self.store.save_background(b"", "image/png")

        original_limit = self.settings.max_background_size
        self.settings.max_background_size = 4
        try:
            with self.assertRaisesRegex(ValueError, "слишком большой"):
                self.store.save_background(png, "image/png")
        finally:
            self.settings.max_background_size = original_limit

    def test_reset_returns_defaults_and_keeps_services(self) -> None:
        self.store.save(
            {
                "title": "Мой дашборд",
                "subtitle": "Описание",
                "showHeading": True,
                "refreshInterval": 120,
                "language": "en",
                "backgroundBlur": 35,
                "themeName": "custom",
                "theme": {"accent": "#112233"},
            }
        )

        reset = self.store.reset()
        self.assertEqual(reset["title"], "Локальные сервисы")
        self.assertEqual(reset["subtitle"], "Панель доступа к сервисам домашней сети")
        self.assertFalse(reset["showHeading"])
        self.assertEqual(reset["refreshInterval"], 60)
        self.assertEqual(reset["language"], "ru")
        self.assertEqual(reset["background"], "assets/images/background.jpg")
        self.assertEqual(reset["backgroundBlur"], 14)
        self.assertEqual(reset["themeName"], "lasthorizon")
        self.assertEqual(reset["theme"]["accent"], "#b59790")

        saved = json.loads(self.settings.settings_path.read_text(encoding="utf-8"))
        self.assertEqual(saved, reset)

        services = json.loads(self.services_path.read_text(encoding="utf-8"))
        self.assertEqual(len(services["services"]), 1)
        self.assertEqual(services["services"][0]["name"], "Old")

    def test_template_exposes_heading_and_icon_defaults(self) -> None:
        template = self.store.template()
        self.assertFalse(template["defaults"]["showHeading"])
        self.assertEqual(template["defaults"]["backgroundBlur"], 14)
        self.assertEqual(template["defaults"]["language"], "ru")
        self.assertEqual(template["defaults"]["iconRepo"], self.settings.icon_repo)

    def test_localized_validation_errors(self) -> None:
        set_request_language("en")
        with self.assertRaisesRegex(ValueError, "Invalid color"):
            self.store.save({"theme": {"accent": "not-a-color"}})
        with self.assertRaisesRegex(ValueError, "Icon source must be an http"):
            self.store.save({"iconRepo": "ftp://example.test/icons"})

        set_request_language("ru")
        with self.assertRaisesRegex(ValueError, "Некорректный цвет"):
            self.store.save({"theme": {"accent": "not-a-color"}})


if __name__ == "__main__":
    unittest.main()
