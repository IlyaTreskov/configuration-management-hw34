"""Вычисление значений и констант при трансляции."""

from lark import Transformer, v_args
from lark.exceptions import VisitError

from .parser import ConfigError, parse

HEX_BASE = 16
DECIMAL_BASE = 10
ZERO = 0


def require_number(value):
    """Проверяет, что операнд является целым числом."""
    if not isinstance(value, int):
        raise ConfigError("Арифметическая операция требует числа")
    return value


@v_args(inline=True)
class Evaluator(Transformer):
    """Обходит дерево Lark и хранит таблицу объявленных констант."""

    def __init__(self):
        """Создаёт независимую таблицу констант для каждого файла."""
        super().__init__()
        self.constants = {}

    def start(self, *items):
        """Возвращает последнее значение, не включая объявления."""
        return items[-1]

    def name(self, token):
        """Возвращает имя, включая совпадающее с названием функции."""
        return str(token)

    def declaration(self, name, value):
        """Запоминает константу, запрещая повторное объявление."""
        name = str(name)
        if name in self.constants:
            raise ConfigError(f"Константа уже объявлена: {name}")
        self.constants[name] = value

    def reference(self, name):
        """Подставляет ранее вычисленное значение константы."""
        name = str(name)
        if name not in self.constants:
            raise ConfigError(f"Неизвестная константа: {name}")
        return self.constants[name]

    def hex_number(self, token):
        """Преобразует шестнадцатеричный литерал в целое число."""
        return int(token, HEX_BASE)

    def decimal_number(self, token):
        """Преобразует десятичный литерал внутри выражения."""
        return int(token, DECIMAL_BASE)

    def array(self, _keyword, *values):
        """Формирует массив, сохраняя вложенные значения."""
        return list(values)

    def expression(self, value):
        """Возвращает результат вычисления выражения ![...]."""
        return value

    def add(self, left, right):
        """Складывает два целых числа."""
        return require_number(left) + require_number(right)

    def subtract(self, left, right):
        """Вычитает правый операнд из левого."""
        return require_number(left) - require_number(right)

    def modulo(self, _keyword, left, right):
        """Вычисляет остаток от деления, проверяя делитель."""
        left = require_number(left)
        right = require_number(right)
        if right == ZERO:
            raise ConfigError("mod(): деление на ноль")
        return left % right

    def length(self, _keyword, value):
        """Возвращает количество элементов массива."""
        if not isinstance(value, list):
            raise ConfigError("len() принимает массив")
        return len(value)


def evaluate(source):
    """Разбирает исходный текст и вычисляет итоговое значение."""
    tree = parse(source)
    try:
        return Evaluator().transform(tree)
    except VisitError as exc:
        if isinstance(exc.orig_exc, ConfigError):
            raise exc.orig_exc from exc
        if isinstance(exc.orig_exc, ValueError):
            raise ConfigError(str(exc.orig_exc)) from exc
        raise
