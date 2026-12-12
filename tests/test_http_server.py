import json
import shutil
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from hldb.config import Settings
from hldb.http_server import make_server

TEMPLATE = Path(__file__).resolve().parents[1] / "config" / "theme.template.json"


class HttpServerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        root = Path(self.temporary.name)
        public = root / "public"
        icons = public / "icons"
        images = public / "assets" / "images"
        icons.mkdir(parents=True)
        images.mkdir(parents=True)
        (public / "index.html").write_text("<html><body>HLDB test</body></html>", encoding="utf-8")
        (icons / "nginx.svg").write_text("<svg></svg>", encoding="utf-8")
        (images / "background.jpg").write_bytes(b"jpg")
        template_path = root / "theme.template.json"
        shutil.copy2(TEMPLATE, template_path)
        (root / "services.json").write_text(
            json.dumps(
                {"refreshInterval": 60, "services": [{"name": "Old", "host": "192.0.2.1"}]}
            ),
            encoding="utf-8",
        )

        self.settings = Settings(
            {
                "host": "127.0.0.1",
                "port": 0,
                "public_dir": public,
                "services_path": root / "services.json",
                "settings_path": root / "settings.json",
                "theme_template_path": template_path,
                "backgrounds_dir": images,
                "icons_dir": icons,
                "max_background_size": 512,
            }
        )
        self.server = make_server(self.settings)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.server.shutdown)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.thread.join, 2)

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def request(self, path, method="GET", payload=None, headers=None):
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        content_type = "application/json" if data else None
        return self.send(path, method, data, content_type, headers)

    def request_raw(self, path, data, content_type, method="POST", headers=None):
        return self.send(path, method, data, content_type, headers)

    def send(self, path, method, data, content_type, headers=None):
        request_headers = {"Content-Type": content_type} if content_type else {}
        if headers:
            request_headers.update(headers)
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            data=data,
            headers=request_headers,
            method=method,
        )
        try:
            with urllib.request.urlopen(request, timeout=3) as response:
                return response.status, response.read(), response.headers
        except urllib.error.HTTPError as error:
            return error.code, error.read(), error.headers

    def test_static_index(self) -> None:
        status, body, headers = self.request("/")
        self.assertEqual(status, 200)
        self.assertIn(b"HLDB test", body)
        self.assertTrue(headers.get("Content-Type", "").startswith("text/html"))

    def test_health(self) -> None:
        status, body, _ = self.request("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["status"], "ok")

    def test_head_has_no_body(self) -> None:
        status, body, headers = self.request("/api/health", method="HEAD")
        self.assertEqual(status, 200)
        self.assertEqual(body, b"")
        self.assertGreater(int(headers["Content-Length"]), 0)

    def test_services_and_ping(self) -> None:
        status, body, _ = self.request("/api/services")
        self.assertEqual(status, 200)
        self.assertEqual(len(json.loads(body)["services"]), 1)

        status, body, _ = self.request("/api/ping?host=wrong..host")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["error"], "invalid host")

    def test_settings_endpoints(self) -> None:
        status, body, _ = self.request("/api/settings")
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertEqual(data["language"], "ru")
        self.assertEqual(data["background"], "assets/images/background.jpg")
        self.assertEqual(data["backgroundBlur"], 14)
        self.assertEqual(data["theme"]["accent"], "#b59790")
        self.assertFalse(data["showHeading"])
        self.assertEqual(data["iconRepo"], self.settings.icon_repo)

        status, body, _ = self.request("/api/theme-template")
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(body)["colors"])

        status, body, _ = self.request("/api/backgrounds")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["default"], "assets/images/background.jpg")

        status, body, _ = self.request(
            "/api/settings",
            method="POST",
            payload={
                "title": "Новый заголовок",
                "refreshInterval": 45,
                "language": "en",
                "background": "assets/images/background.jpg",
                "backgroundBlur": 22,
                "theme": {"accent": "#112233"},
            },
        )
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["theme"]["accent"], "#112233")
        self.assertEqual(json.loads(body)["backgroundBlur"], 22)
        self.assertEqual(json.loads(body)["language"], "en")

        status, _, _ = self.request(
            "/api/settings", method="POST", payload={"theme": {"accent": "zzz"}}
        )
        self.assertEqual(status, 400)

    def test_upload_background(self) -> None:
        image = b"\x89PNG\r\n\x1a\n" + b"hldb-test-image"
        status, body, _ = self.request_raw("/api/backgrounds", image, "image/png")
        self.assertEqual(status, 201)
        uploaded = json.loads(body)
        self.assertTrue(uploaded["path"].startswith("assets/images/upload-"))
        self.assertTrue(uploaded["path"].endswith(".png"))
        self.assertTrue((self.settings.backgrounds_dir / uploaded["name"]).is_file())

        status, body, headers = self.request("/" + uploaded["path"])
        self.assertEqual(status, 200)
        self.assertEqual(body, image)
        self.assertEqual(headers.get("Content-Type"), "image/png")

        status, body, _ = self.request("/api/backgrounds")
        self.assertEqual(status, 200)
        info = json.loads(body)
        self.assertIn(uploaded["path"], [item["path"] for item in info["backgrounds"]])
        self.assertEqual(info["maxSize"], 512)
        self.assertIn("image/png", info["formats"])

        status, body, _ = self.request(
            "/api/settings", method="POST", payload={"background": uploaded["path"]}
        )
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["background"], uploaded["path"])

    def test_upload_background_validation(self) -> None:
        status, body, _ = self.request_raw(
            "/api/backgrounds", b"<svg></svg>", "image/svg+xml"
        )
        self.assertEqual(status, 400)
        self.assertEqual(
            json.loads(body)["error"],
            "Поддерживаются только изображения JPG, PNG и WebP",
        )

        status, body, _ = self.request_raw(
            "/api/backgrounds",
            b"<svg></svg>",
            "image/svg+xml",
            headers={"Accept-Language": "en"},
        )
        self.assertEqual(status, 400)
        self.assertEqual(
            json.loads(body)["error"],
            "Only JPG, PNG and WebP images are supported",
        )

        status, body, _ = self.request_raw(
            "/api/backgrounds", b"x" * 1024, "image/png"
        )
        self.assertEqual(status, 413)
        self.assertEqual(json.loads(body)["error"], "Файл изображения слишком большой")

        status, body, _ = self.request_raw("/api/backgrounds", b"", "image/png")
        self.assertEqual(status, 400)

    def test_reset_settings(self) -> None:
        status, _, _ = self.request(
            "/api/settings",
            method="POST",
            payload={
                "title": "Мой дашборд",
                "language": "en",
                "background": "assets/images/background.jpg",
                "backgroundBlur": 33,
                "theme": {"accent": "#112233"},
            },
        )
        self.assertEqual(status, 200)

        status, body, _ = self.request("/api/settings/reset", method="POST")
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertEqual(data["title"], "Локальные сервисы")
        self.assertEqual(data["language"], "ru")
        self.assertEqual(data["background"], "assets/images/background.jpg")
        self.assertEqual(data["backgroundBlur"], 14)
        self.assertEqual(data["theme"]["accent"], "#b59790")
        self.assertFalse(data["showHeading"])

        saved = json.loads(self.settings.settings_path.read_text(encoding="utf-8"))
        self.assertEqual(saved, data)

        status, body, _ = self.request("/api/services")
        self.assertEqual(status, 200)
        self.assertEqual(len(json.loads(body)["services"]), 1)

    def test_post_and_put(self) -> None:
        status, body, _ = self.request(
            "/api/services",
            method="POST",
            payload={
                "name": "Nginx",
                "host": "192.0.2.10",
                "port": 80,
                "category": "web",
                "icon": "nginx",
            },
        )
        self.assertEqual(status, 201)
        self.assertEqual(json.loads(body)["index"], 1)
        self.assertEqual(json.loads(body)["service"]["category"], "web")

        status, body, _ = self.request(
            "/api/services/1",
            method="PUT",
            payload={"name": "Nginx 2", "host": "192.0.2.11", "icon": "nginx"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["service"]["name"], "Nginx 2")

        status, _, _ = self.request("/api/services/9")
        self.assertEqual(status, 404)

    def test_delete_service(self) -> None:
        status, body, _ = self.request("/api/services/0", method="DELETE")
        self.assertEqual(status, 200)
        payload = json.loads(body)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["service"]["name"], "Old")
        self.assertEqual(payload["count"], 0)

        status, body, _ = self.request("/api/services")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["services"], [])

        status, _, _ = self.request("/api/services/0", method="DELETE")
        self.assertEqual(status, 404)

    def test_delete_requires_valid_index(self) -> None:
        status, _, _ = self.request("/api/services/not-a-number", method="DELETE")
        self.assertEqual(status, 404)

    def test_not_found(self) -> None:
        status, _, _ = self.request("/missing.css")
        self.assertEqual(status, 404)
        status, body, _ = self.request("/api/missing")
        self.assertEqual(status, 404)
        self.assertIn("error", json.loads(body))

    def test_localized_responses(self) -> None:
        status, body, _ = self.request(
            "/api/missing", headers={"Accept-Language": "en-US,en;q=0.9"}
        )
        self.assertEqual(status, 404)
        self.assertEqual(json.loads(body)["error"], "Route not found")

        status, body, _ = self.request(
            "/missing.css", headers={"Accept-Language": "en-US,en;q=0.9"}
        )
        self.assertEqual(status, 404)
        self.assertEqual(body, b"File not found\n")

        status, body, _ = self.request(
            "/api/services",
            method="POST",
            payload={"name": "", "host": ""},
            headers={"Accept-Language": "en"},
        )
        self.assertEqual(status, 400)
        self.assertEqual(json.loads(body)["error"], "Enter a name and address")

        status, body, _ = self.request(
            "/api/services", method="POST", payload={"name": "", "host": ""}
        )
        self.assertEqual(status, 400)
        self.assertEqual(json.loads(body)["error"], "Укажите название и адрес")


if __name__ == "__main__":
    unittest.main()
