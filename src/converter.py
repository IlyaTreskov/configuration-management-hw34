"""Преобразование вычисленных значений в текст TOML."""

from .evaluator import evaluate


def format_value(value):
    """Рекурсивно сериализует числа и массивы в синтаксис TOML."""
    if isinstance(value, list):
        return "[" + ", ".join(map(format_value, value)) + "]"
    return str(value)


def convert(source):
    """Преобразует входную конфигурацию в документ TOML."""
    return f"result = {format_value(evaluate(source))}\n"
