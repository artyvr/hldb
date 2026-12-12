import unittest

from hldb.validation import build_service, parse_service


class ValidationTests(unittest.TestCase):
    def test_basic_service(self) -> None:
        service = parse_service(
            {
                "name": "Proxmox",
                "description": "Виртуализация",
                "category": "virtualization",
                "host": "192.0.2.10",
                "port": "8006",
                "scheme": "https",
                "path": "ui",
                "icon": "icons/proxmox.svg",
            }
        )
        self.assertEqual(service["host"], "192.0.2.10")
        self.assertEqual(service["port"], 8006)
        self.assertEqual(service["scheme"], "https")
        self.assertEqual(service["path"], "/ui")
        self.assertEqual(service["category"], "virtualization")
        self.assertEqual(service["_icon"], "icons/proxmox.svg")

    def test_url_is_parsed_and_preserved(self) -> None:
        service = parse_service(
            {
                "name": "Web",
                "url": "https://example.local:8443/app",
                "checkUrl": "http://example.local:8080/health",
            }
        )
        self.assertEqual(service["host"], "example.local")
        self.assertEqual(service["port"], 8443)
        self.assertEqual(service["scheme"], "https")
        self.assertEqual(service["path"], "/app")
        self.assertEqual(service["url"], "https://example.local:8443/app")
        self.assertEqual(service["checkUrl"], "http://example.local:8080/health")
        self.assertEqual(service["category"], "other")

    def test_invalid_values(self) -> None:
        with self.assertRaises(ValueError):
            parse_service({"name": "Bad", "host": "wrong..host"})
        with self.assertRaises(ValueError):
            parse_service({"name": "Bad", "host": "192.0.2.10", "port": 70000})

    def test_build_service(self) -> None:
        parsed = parse_service({"name": "Test", "host": "192.0.2.1", "icon": "test"})
        service, downloaded = build_service(parsed, "icons/test.svg", True)
        self.assertNotIn("_icon", service)
        self.assertEqual(service["icon"], "icons/test.svg")
        self.assertTrue(downloaded)


if __name__ == "__main__":
    unittest.main()
