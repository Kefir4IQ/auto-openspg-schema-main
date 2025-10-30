#!/usr/bin/env python3

# -*- coding: utf-8 -*-

"""

Модуль конфигурации логирования

Используется loguru для предоставления цветного вывода журнала, поддерживающего отображение журналов разных уровней.

"""

import sys

from loguru import logger

from pathlib import Path

# Удалить обработчик журнала по умолчанию

logger.remove()

# Добавить обработчик журнала консоли с цветом

logger.add(

sys.stdout,

format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",

level="DEBUG",

colorize=True,

backtrace=True,

diagnose=True

)

# Добавить обработчик журнала файла (опционально)

log_dir = Path("logs")

log_dir.mkdir(exist_ok=True)

logger.add(

log_dir / "app_{time:YYYY-MM-DD}.log",

format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",

level="INFO",

rotation="1 day",

retention="7 days",

compression="zip",

encoding="utf-8"

)

# Экспортировать настроенный журнал

__all__ = ["logger"]
