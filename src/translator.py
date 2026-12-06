"""Разбор учебного языка и перевод в TOML."""

from pathlib import Path

from lark import Lark, Transformer, UnexpectedInput, v_args
from lark.exceptions import VisitError


class ConfigError(ValueError):
    """Ошибка в конфигурации."""


parser = Lark.open(str(Path(__file__).with_name("grammar.lark")),
                   parser="lalr", maybe_placeholders=False)


def number(value):
    """Проверяет числовой операнд."""
    if not isinstance(value, int):
        raise ConfigError("Ожидалось число")
    return value


@v_args(inline=True)
class Calculator(Transformer):
    """Вычисляет значения в дереве разбора."""

    def __init__(self):
        """Создаёт таблицу констант."""
        super().__init__()
        self.constants = {}

    def start(self, *values):
        """Возвращает итоговое значение."""
        return values[-1]

    def name(self, token):
        """Получает имя константы."""
        return str(token)

    def declaration(self, name, value):
        """Сохраняет константу."""
        if name in self.constants:
            raise ConfigError(f"Константа {name} уже объявлена")
        self.constants[name] = value

    def reference(self, name):
        """Получает значение константы."""
        if name not in self.constants:
            raise ConfigError(f"Неизвестная константа: {name}")
        return self.constants[name]

    def hex_number(self, token):
        """Переводит HEX-число в целое."""
        return int(token, 16)

    def decimal_number(self, token):
        """Читает число внутри выражения."""
        return int(token)

    def array(self, _keyword, *values):
        """Создаёт массив."""
        return list(values)

    def add(self, left, right):
        """Складывает числа."""
        return number(left) + number(right)

    def subtract(self, left, right):
        """Вычитает числа."""
        return number(left) - number(right)

    def modulo(self, _keyword, left, right):
        """Вычисляет остаток от деления."""
        return number(left) % number(right)

    def length(self, _keyword, value):
        """Считает элементы массива."""
        if not isinstance(value, list):
            raise ConfigError("len() принимает массив")
        return len(value)


def convert(source):
    """Разбирает текст, вычисляет значения и формирует TOML."""
    try:
        tree = parser.parse(source)
        value = Calculator().transform(tree)
    except UnexpectedInput as error:
        raise ConfigError(
            f"Синтаксическая ошибка: строка {error.line}, "
            f"столбец {error.column}\n{error.get_context(source)}"
        ) from error
    except VisitError as error:
        if isinstance(error.orig_exc, ZeroDivisionError):
            raise ConfigError("Деление на ноль") from error
        raise ConfigError(str(error.orig_exc)) from error
    return f"result = {value}\n"
