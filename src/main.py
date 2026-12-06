"""Запуск конвертера из командной строки."""

import argparse
import sys
from pathlib import Path

from .translator import ConfigError, convert


def main():
    """Читает входной файл и выводит результат или ошибку."""
    parser = argparse.ArgumentParser(description="Конвертер в TOML")
    parser.add_argument("-i", "--input", required=True, help="Входной файл")
    args = parser.parse_args()

    try:
        source = Path(args.input).read_text(encoding="utf-8-sig")
        print(convert(source), end="")
    except (OSError, UnicodeError, ConfigError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
