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

    def test_smoke_and_upgrade_use_isolated_data(self):
        for name in ("smoke_windows.py", "upgrade_windows.py"):
            with self.subTest(script=name):
                source = (ROOT / "packaging" / name).read_text(encoding="utf-8")
                self.assertIn("--data-dir", source)
                self.assertIn("--smoke-test", source)


if __name__ == "__main__":
    unittest.main()
