import unittest
from esim_tool_manager import version as v
from esim_tool_manager.registry import load_registry
from esim_tool_manager.backends import _clean


class CoreTests(unittest.TestCase):
    def test_compare(self):
        self.assertEqual(v.compare("42", "36"), 1)
        self.assertEqual(v.compare("9.0", "9.0.0"), 0)
        self.assertEqual(v.compare("3.8", "3.12"), -1)

    def test_parse(self):
        self.assertEqual(v.parse_version("ngspice-42 something", r"ngspice-(\d+(?:\.\d+)*)"), "42")
        self.assertEqual(v.parse_version("Python 3.12.3", r"Python (\d+\.\d+(?:\.\d+)?)"), "3.12.3")
        self.assertIsNone(v.parse_version("nothing", r"(\d+\.\d+)"))

    def test_clean(self):
        self.assertEqual(_clean("1:42-1ubuntu2"), "42")
        self.assertEqual(_clean("9.0.1+dfsg-1"), "9.0.1")

    def test_registry(self):
        reg = load_registry()
        self.assertIn("ngspice", reg)
        self.assertIn("kicad", reg)
        for t in reg.values():
            self.assertTrue(t.binaries and t.version_regex)


if __name__ == "__main__":
    unittest.main()
