"""Проверки всех конструкций языка варианта 34."""

import os
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

from src.converter import convert
from src.parser import ConfigError

ROOT = Path(__file__).resolve().parents[1]


def result(source):
    """Проверяет валидность TOML и извлекает итоговое значение."""
    return tomllib.loads(convert(source))["result"]


class ConverterTests(unittest.TestCase):
    """Положительные и отрицательные тесты синтаксиса и вычислений."""

    def test_hex_numbers(self):
        """Поддерживаются оба регистра префикса и цифр."""
        self.assertEqual(result("list(0x0, 0XfF, 0xAb)"), [0, 255, 171])

    def test_scalar(self):
        """Одиночное число также является конфигурацией."""
        self.assertEqual(result("0x2a"), 42)

    def test_array(self):
        """Массивы могут быть пустыми и вложенными."""
        self.assertEqual(result("list(0x1, list(0x2, list()),)"),
                         [1, [2, []]])

    def test_comment(self):
        """Комментарии игнорируются, в том числе внутри массива."""
        source = "{# a\n b #} list(0xA, {# 0xZ #} 0xB) {# end #}"
        self.assertEqual(result(source), [10, 11])

    def test_constants(self):
        """Константы могут ссылаться на ранее объявленные значения."""
        source = "base <- 0xA; next <- ![base + 1]; ![next]"
        self.assertEqual(result(source), 11)

    def test_keyword_names(self):
        """Все имена из строчных букв допустимы, даже имена функций."""
        source = "list <- 0x1; mod <- 0x2; len <- 0x3; ![list + mod + len]"
        self.assertEqual(result(source), 6)

    def test_array_constant(self):
        """Подстановка массива сохраняет вложенность."""
        source = "a <- list(0xA, list(0xB)); list(![a], ![len(a)])"
        self.assertEqual(result(source), [[10, [11]], 2])

    def test_add(self):
        """Сложение поддерживает десятичные и HEX операнды."""
        self.assertEqual(result("![0xA + 2 + 0x3]"), 15)

    def test_subtract(self):
        """Вычитание выполняется слева направо."""
        self.assertEqual(result("![2 - 3 - 4]"), -5)

    def test_parentheses(self):
        """Скобки изменяют порядок вычислений."""
        self.assertEqual(result("![10 - (3 - 2)]"), 9)

    def test_mod(self):
        """mod вычисляет остаток от деления двух чисел."""
        self.assertEqual(result("![mod(0x11 + 1, 5)]"), 3)

    def test_len(self):
        """len считает элементы массива верхнего уровня."""
        self.assertEqual(result("![len(list(0xA, list(0x1, 0x2)))]"), 2)
        self.assertEqual(result("![len(list())]"), 0)

    def test_nested_expressions(self):
        """Функции и выражения могут быть вложенными."""
        self.assertEqual(result("![mod(len(list(![1 + 1], 0x2)), 3)]"), 2)

    def test_bad_syntax(self):
        """Неверные литералы, имена и разделители отклоняются."""
        invalid = ["42", "0xG", "0x", "A <- 0x1; ![A]",
                   "a1 <- 0x1; ![a1]", "a_b <- 0x1; ![a_b]",
                   "list(0x1 0x2)", "list(0x1", "a <- 0x1 ![a]",
                   "{# unfinished", "![1 * 2]", "", "0x1 0x2",
                   "![mod(1)]", "![len()]", "'string'"]
        for source in invalid:
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, "строка"):
                    convert(source)

    def test_semantic_errors(self):
        """Ошибки констант и типов не приводят к аварийному выводу."""
        invalid = ["![unknown]", "a <- 0x1; a <- 0x2; ![a]",
                   "![mod(3, 0)]", "![len(1)]", "![list() + 1]",
                   "a <- ![b]; b <- 0x1; ![a]", "![mod(list(), 1)]"]
        for source in invalid:
            with self.subTest(source=source):
                with self.assertRaises(ConfigError):
                    convert(source)

    def test_constant_scope(self):
        """Новый вызов не наследует таблицу предыдущего вызова."""
        result("a <- 0x1; ![a]")
        with self.assertRaisesRegex(ConfigError, "Неизвестная"):
            result("![a]")

    def test_examples(self):
        """Все три предметные области имеют ожидаемые результаты."""
        expected = {
            "network": [8080, 8081, [10, 20, 30], 3],
            "warehouse": [120, 4, [32, 12]],
            "sensors": [[[20, 21], [22, 23]], 2, 28, 1],
        }
        for name, value in expected.items():
            path = ROOT / "examples" / f"{name}.cfg"
            self.assertEqual(result(path.read_text(encoding="utf-8")),
                             value)


class CliTests(unittest.TestCase):
    """Проверки консольного запуска, stdout и stderr."""

    def invoke(self, *args):
        """Запускает CLI в отдельном процессе."""
        return subprocess.run(
            [sys.executable, "-m", "src.main", *args], cwd=ROOT,
            capture_output=True, encoding="utf-8", check=False,
            env={**os.environ, "PYTHONIOENCODING": "utf-8"})

    def test_cli_success(self):
        """Успешный запуск печатает только TOML."""
        proc = self.invoke("--input", "examples/network.cfg")
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stderr, "")
        self.assertEqual(tomllib.loads(proc.stdout)["result"][0], 8080)

    def test_cli_invalid(self):
        """Синтаксическая ошибка печатается в stderr."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bad.cfg"
            path.write_text("list(0x1,", encoding="utf-8")
            proc = self.invoke("-i", str(path))
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout, "")
        self.assertIn("Синтаксическая ошибка", proc.stderr)

    def test_cli_missing_file(self):
        """Несуществующий файл даёт ненулевой код возврата."""
        with tempfile.TemporaryDirectory() as folder:
            proc = self.invoke("-i", str(Path(folder) / "missing.cfg"))
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout, "")
        self.assertIn("Ошибка", proc.stderr)

    def test_cli_required_option(self):
        """Без обязательного аргумента программа сообщает об ошибке."""
        proc = self.invoke()
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("--input", proc.stderr)


if __name__ == "__main__":
    unittest.main()
