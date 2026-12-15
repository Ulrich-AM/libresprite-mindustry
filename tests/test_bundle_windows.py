#!/usr/bin/env python3
import sys
from pathlib import Path
import tempfile
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bundle_windows import IMPORT, bundle, resolve_dir


class BundleTests(unittest.TestCase):
    def test_import_lines(self):
        raw = "\tDLL Name: libpixman-1-0.dll\r\n\tDLL Name: api-ms-win-core-file-l1-1-0.dll\r\n"
        self.assertEqual(IMPORT.findall(raw), [
            "libpixman-1-0.dll", "api-ms-win-core-file-l1-1-0.dll"])

    def test_msys_native_path_conversion(self):
        with tempfile.TemporaryDirectory() as d:
            target = Path(d)
            def convert(value, flag):
                self.assertEqual(value, "/ucrt64/bin")
                return str(target)
            self.assertEqual(resolve_dir("/ucrt64/bin", convert), target.resolve())

    def test_complete_import_lines(self):
        raw = "DLL Name: libpixman-1-0.dll\n\n    DLL Name: SDL2.dll\n"
        self.assertEqual(IMPORT.findall(raw), ["libpixman-1-0.dll", "SDL2.dll"])

    def test_recursive_and_missing(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            app, runtime, system = (root / n for n in ("app", "runtime", "Windows"))
            for p in (app, runtime, system / "System32"):
                p.mkdir(parents=True)
            (app / "libresprite.exe").touch()
            for name in ("SDL3.dll", "libpixman-1-0.dll", "transitive.dll"):
                (runtime / name).touch()
            (system / "System32" / "kernel32.dll").touch()
            imports = {
                "libresprite.exe": ["libpixman-1-0.dll", "kernel32.dll"],
                "SDL3.dll": ["transitive.dll"],
                "libpixman-1-0.dll": ["transitive.dll"],
                "transitive.dll": ["libpixman-1-0.dll", "api-ms-win-core-file-l1-1-0.dll"]
            }
            bundle(app, runtime, system, lambda p: imports[p.name])
            self.assertTrue((app / "libpixman-1-0.dll").is_file())
            self.assertTrue((app / "transitive.dll").is_file())
            self.assertFalse((app / "kernel32.dll").exists())
            imports["libresprite.exe"].append("missing.dll")
            with self.assertRaisesRegex(RuntimeError, "missing.dll"):
                bundle(app, runtime, system, lambda p: imports[p.name])


if __name__ == "__main__":
    unittest.main()
