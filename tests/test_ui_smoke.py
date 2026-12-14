"""Syntax and module smoke checks across app, ui, and scripts."""

import py_compile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class TestProjectCompileSmoke(unittest.TestCase):
    def test_all_python_files_compile(self):
        py_files = [
            path
            for path in PROJECT_ROOT.rglob("*.py")
            if ".venv" not in path.parts and "__pycache__" not in path.parts
        ]
        self.assertGreater(len(py_files), 15)
        for py_file in py_files:
            py_compile.compile(str(py_file), doraise=True)


if __name__ == "__main__":
    unittest.main()
