import threading
import unittest

from hldb import i18n


class I18nTests(unittest.TestCase):
    def tearDown(self) -> None:
        i18n.set_request_language(i18n.DEFAULT_LANGUAGE)

    def test_clean_language(self) -> None:
        self.assertEqual(i18n.clean_language("en"), "en")
        self.assertEqual(i18n.clean_language("EN_us"), "en-us")
        self.assertEqual(i18n.clean_language(" ru "), "ru")
        for value in ("", None, "english", "e", "ru-RU-extra", "ru!"):
            self.assertEqual(i18n.clean_language(value), i18n.DEFAULT_LANGUAGE)

    def test_normalize_language(self) -> None:
        self.assertEqual(i18n.normalize_language("en"), "en")
        self.assertEqual(i18n.normalize_language("en-GB"), "en")
        self.assertEqual(i18n.normalize_language("ru-RU"), "ru")
        self.assertEqual(i18n.normalize_language("de"), i18n.DEFAULT_LANGUAGE)
        self.assertEqual(i18n.normalize_language(None), i18n.DEFAULT_LANGUAGE)

    def test_language_from_header(self) -> None:
        self.assertEqual(i18n.language_from_header("en-US,en;q=0.9"), "en")
        self.assertEqual(i18n.language_from_header("ru-RU,ru;q=0.9"), "ru")
        self.assertEqual(i18n.language_from_header("de-DE,de;q=0.9"), "ru")
        self.assertEqual(i18n.language_from_header("de, en;q=0.5"), "en")
        self.assertEqual(i18n.language_from_header(""), "ru")

    def test_translate(self) -> None:
        self.assertEqual(i18n.translate("ru", "errors.not_found"), "Не найдено")
        self.assertEqual(i18n.translate("en", "errors.not_found"), "Not found")
        self.assertEqual(i18n.translate("de", "errors.not_found"), "Не найдено")
        self.assertEqual(
            i18n.translate("en", "errors.read_settings", error="oops"),
            "Failed to read settings: oops",
        )
        self.assertEqual(i18n.translate("en", "missing.key"), "missing.key")

    def test_request_language_is_per_thread(self) -> None:
        i18n.set_request_language("ru")
        results = {}

        def worker() -> None:
            i18n.set_request_language("en")
            results["worker"] = i18n.tr("errors.not_found")

        thread = threading.Thread(target=worker)
        thread.start()
        thread.join()

        self.assertEqual(results["worker"], "Not found")
        self.assertEqual(i18n.tr("errors.not_found"), "Не найдено")


if __name__ == "__main__":
    unittest.main()
