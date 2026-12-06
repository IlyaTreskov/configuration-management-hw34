"""Интерфейс командной строки конвертера."""

import argparse
import sys
from pathlib import Path

from .converter import convert
from .parser import ConfigError


def build_parser():
    """Создаёт интерфейс командной строки с обязательным входным файлом."""
    parser = argparse.ArgumentParser(
        description="Конвертер учебного языка в TOML (вариант 34)")
    parser.add_argument("-i", "--input", type=Path, required=True,
                        help="путь к входной конфигурации в UTF-8")
    return parser


def main(argv=None):
    """Читает файл, печатает TOML или сообщение об ошибке в stderr."""
    args = build_parser().parse_args(argv)
    try:
        source = args.input.read_text(encoding="utf-8-sig")
        result = convert(source)
    except (OSError, UnicodeError, ConfigError) as exc:
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 1
    print(result, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
