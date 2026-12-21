"""Guard Playlist Studio's dedicated Windows packaging against cross-app regressions."""
import ast
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ("build_windows.py", "smoke_windows.py", "upgrade_windows.py")


class PackagingIsolationTests(unittest.TestCase):
    def test_scripts_parse(self):
        for name in SCRIPTS:
            with self.subTest(script=name):
                ast.parse((ROOT / "packaging" / name).read_text(encoding="utf-8"))

    def test_no_other_application_branches(self):
        for name in SCRIPTS:
            with self.subTest(script=name):
                source = (ROOT / "packaging" / name).read_text(encoding="utf-8")
                for other in ("MediAsist", "Mizansen", "Kanal-i-zasyon", "kanal_editor_v046.py"):
                    self.assertNotIn(other, source)

    def test_packaging_fails_closed_for_wrong_identity(self):
        source = (ROOT / "packaging" / "build_windows.py").read_text(encoding="utf-8")
        self.assertIn("if app!='PlaylistStudio':", source)

    def test_freeze_only_entrypoint_separates_installer(self):
        script = (ROOT / "build-windows.ps1").read_text(encoding="utf-8")
        helper = (ROOT / "packaging" / "build_runtime.py").read_text(encoding="utf-8")
        descriptor = __import__("json").loads(
            (ROOT / "windows-build.json").read_text(encoding="utf-8"))
        self.assertIn("param([string]$Version)", script)
        self.assertIn("packaging/build_runtime.py", script)
        self.assertIn("test-local-windows.ps1", script)
        self.assertNotIn("ISCC", script)
        self.assertNotIn("setup.iss", script)
        self.assertNotIn("ISCC", helper)
        self.assertNotIn("setup.iss", helper)
        self.assertIn("smoke_frozen(bundle, value, scratch)", helper)
        self.assertLess(helper.index("smoke_frozen(bundle, value, scratch)"),
                        helper.index("shutil.rmtree(destination)"))
        self.assertEqual(descriptor["executable"], "PlaylistStudio.exe")
        self.assertFalse(descriptor["installer"])

    def test_freeze_version_validation_and_windows_metadata(self):
        import importlib.util
        filename = ROOT / "packaging" / "build_runtime.py"
        spec = importlib.util.spec_from_file_location("playlist_freeze_test", filename)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertEqual(module.parsed_version("1.0.0"), (1, 0, 0, 0))
        self.assertEqual(module.parsed_version("4.3.4.7"), (4, 3, 4, 7))
        for invalid in ("", "1", "1.0", "1.0-beta", "../1.2.3", "65536.0.0"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                module.parsed_version(invalid)
        metadata = module.version_resource("7.8.9")
        self.assertIn("prodvers=(7, 8, 9, 0)", metadata)
        self.assertIn("ProductVersion','7.8.9'", metadata)
        self.assertIn("FileVersion','7.8.9'", metadata)

    def test_smoke_and_upgrade_use_isolated_data(self):
        for name in ("smoke_windows.py", "upgrade_windows.py"):
            with self.subTest(script=name):
                source = (ROOT / "packaging" / name).read_text(encoding="utf-8")
                self.assertIn("--data-dir", source)
                self.assertIn("--smoke-test", source)


if __name__ == "__main__":
    unittest.main()
