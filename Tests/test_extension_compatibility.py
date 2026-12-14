import plistlib
import tempfile
import unittest
from pathlib import Path

from scripts.check_extension_compatibility import audit, version


class ExtensionCompatibilityTests(unittest.TestCase):
    def build_app(self, root: Path, app_os: str, extension_os: str | None) -> Path:
        app = root / "Facet.app"
        app.mkdir()
        (app / "Info.plist").write_bytes(plistlib.dumps({"MinimumOSVersion": app_os}))
        if extension_os is not None:
            extension = app / "PlugIns" / "FacetWidgets.appex"
            extension.mkdir(parents=True)
            (extension / "Info.plist").write_bytes(
                plistlib.dumps({"MinimumOSVersion": extension_os})
            )
        return app

    def test_iOS_18_extension_in_iOS_16_app_is_incompatible(self):
        with tempfile.TemporaryDirectory() as temp:
            findings = audit(self.build_app(Path(temp), "16.0", "18.0"))
            self.assertTrue(any(line.startswith("INCOMPATIBLE ") for line in findings))

    def test_supported_extension(self):
        with tempfile.TemporaryDirectory() as temp:
            findings = audit(self.build_app(Path(temp), "16.1.1", "16.0"))
            self.assertTrue(any(line.startswith("OK ") for line in findings))

    def test_no_extension(self):
        with tempfile.TemporaryDirectory() as temp:
            findings = audit(self.build_app(Path(temp), "16.0", None))
            self.assertFalse(any(line.startswith("INCOMPATIBLE ") for line in findings))

    def test_version_comparison_is_numeric(self):
        self.assertGreater(version("18.0"), version("16.1.1"))
        self.assertGreater(version("16.10"), version("16.2"))


if __name__ == "__main__":
    unittest.main()
