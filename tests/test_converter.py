"""Проверка конструкций учебного языка."""

import subprocess
import sys
import tomllib
import unittest
from pathlib import Path

from src.translator import ConfigError, convert


class ConverterTests(unittest.TestCase):
    def test_numbers(self):
        self.assertEqual(convert("0xFF"), "result = 255\n")
        self.assertEqual(convert("0Xab"), "result = 171\n")

    def test_comment(self):
        self.assertEqual(convert("{# текст\n комментария #} 0xA"),
                         "result = 10\n")

    def test_array(self):
        self.assertEqual(convert("list(0x1, 0x2)"), "result = [1, 2]\n")

    def test_nested_array(self):
        self.assertEqual(convert("list(0x1, list(0x2, list()))"),
                         "result = [1, [2, []]]\n")

    def test_constant(self):
        self.assertEqual(convert("base <- 0xA; ![base]"), "result = 10\n")
        self.assertEqual(convert("a <- list(0x1); ![a]"), "result = [1]\n")
        self.assertEqual(convert("len <- 0x1; ![len]"), "result = 1\n")

    def test_add(self):
        self.assertEqual(convert("![0xA + 2]"), "result = 12\n")

    def test_subtract(self):
        self.assertEqual(convert("![0xA - 2]"), "result = 8\n")
        self.assertEqual(convert("![2 - 3 - 4]"), "result = -5\n")

    def test_mod(self):
        self.assertEqual(convert("![mod(0xA, 3)]"), "result = 1\n")

    def test_len(self):
        self.assertEqual(convert("![len(list(0xA, 0xB))]"), "result = 2\n")
        self.assertEqual(convert("![len(list())]"), "result = 0\n")

    def test_nested_expressions(self):
        source = "a <- list(0x1, ![2 + 3]); ![mod(len(a) + 2, 3)]"
        self.assertEqual(convert(source), "result = 1\n")
        self.assertEqual(convert("![10 - (3 - 2)]"), "result = 9\n")

    def test_syntax_errors(self):
        sources = ["42", "0xG", "list(0x1 0x2)", "{# текст",
                   "A <- 0x1; ![A]", "a1 <- 0x1; ![a1]",
                   "a <- 0x1 ![a]", "![1 * 2]", "list(0x1,)"]
        for source in sources:
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, "строка"):
                    convert(source)

    def test_calculation_errors(self):
        sources = ["![unknown]", "![mod(1, 0)]", "![len(1)]",
                   "![list() + 1]", "a <- 0x1; a <- 0x2; ![a]"]
        for source in sources:
            with self.subTest(source=source):
                with self.assertRaises(ConfigError):
                    convert(source)

    def test_examples(self):
        examples = {
            "network": [8080, 8081, [10, 20, 30], 3],
            "warehouse": [120, 4, [32, 12]],
            "sensors": [[[20, 21], [22, 23]], 2, 28, 1],
        }
        for name, expected in examples.items():
            path = Path("examples") / f"{name}.cfg"
            source = path.read_text(encoding="utf-8")
            self.assertEqual(tomllib.loads(convert(source))["result"],
                             expected)

    def test_cli(self):
        proc = subprocess.run(
            [sys.executable, "-m", "src.main", "-i", "examples/network.cfg"],
            capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stderr, "")
        self.assertEqual(tomllib.loads(proc.stdout)["result"][0], 8080)


if __name__ == "__main__":
    unittest.main()
