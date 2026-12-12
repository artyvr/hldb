import json
import tempfile
import unittest
from pathlib import Path

from hldb.storage import ServiceNotFoundError, ServiceStore


class StorageTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.path = Path(self.temporary.name) / "services.json"
        self.path.write_text(
            json.dumps({"refreshInterval": 60, "services": [{"name": "Old"}]}),
            encoding="utf-8",
        )
        self.store = ServiceStore(self.path)

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def test_add_and_update_preserve_order(self) -> None:
        self.store.add({"name": "New"})
        self.store.update(0, {"name": "Updated"})
        config = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(
            [item["name"] for item in config["services"]], ["Updated", "New"]
        )
        self.assertEqual(config["refreshInterval"], 60)

    def test_missing_index(self) -> None:
        with self.assertRaises(ServiceNotFoundError):
            self.store.update(9, {"name": "Missing"})

    def test_delete_removes_only_selected_service(self) -> None:
        self.store.add({"name": "New"})
        result = self.store.delete(0)
        self.assertEqual(result["removed"]["name"], "Old")
        config = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual([item["name"] for item in config["services"]], ["New"])
        self.assertEqual(config["refreshInterval"], 60)

    def test_delete_missing_index(self) -> None:
        with self.assertRaises(ServiceNotFoundError):
            self.store.delete(9)

    def test_no_temporary_files(self) -> None:
        self.store.add({"name": "New"})
        self.assertEqual(list(self.path.parent.glob(".services.*.tmp")), [])

    def test_seeds_from_example_when_missing(self) -> None:
        directory = Path(self.temporary.name) / "seed"
        directory.mkdir()
        path = directory / "services.json"
        seed = directory / "services.example.json"
        seed.write_text(
            json.dumps({"services": [{"name": "Demo"}]}, ensure_ascii=False),
            encoding="utf-8",
        )

        config = ServiceStore(path, seed).load()

        self.assertEqual([item["name"] for item in config["services"]], ["Demo"])
        self.assertTrue(path.is_file())

    def test_seed_keeps_existing_services(self) -> None:
        seed = Path(self.temporary.name) / "services.example.json"
        seed.write_text(
            json.dumps({"services": [{"name": "Demo"}]}, ensure_ascii=False),
            encoding="utf-8",
        )

        config = ServiceStore(self.path, seed).load()

        self.assertEqual([item["name"] for item in config["services"]], ["Old"])


if __name__ == "__main__":
    unittest.main()
