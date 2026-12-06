"""Синтаксический разбор исходной конфигурации с помощью Lark."""

from pathlib import Path

from lark import Lark, UnexpectedInput


class ConfigError(ValueError):
    """Ошибка исходной конфигурации."""


GRAMMAR_PATH = Path(__file__).with_name("grammar.lark")
PARSER = Lark.open(str(GRAMMAR_PATH), parser="lalr", start="start",
                   maybe_placeholders=False, propagate_positions=True)


def parse(source):
    """Проверяет синтаксис и возвращает дерево разбора."""
    try:
        return PARSER.parse(source)
    except UnexpectedInput as exc:
        context = exc.get_context(source).rstrip()
        message = (f"Синтаксическая ошибка: строка {exc.line}, "
                   f"столбец {exc.column}.\n{context}")
        raise ConfigError(message) from exc
