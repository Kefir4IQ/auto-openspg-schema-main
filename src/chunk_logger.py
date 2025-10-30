#!/usr/bin/env python3

# -*- coding: utf-8 -*-

"""

Специализированный регистратор для блоков и ответов LLM

"""

import os

import logging

from datetime import datetime

from pathlib import Path

class ChunkLogger:

"""Регистратор, специализирующийся на записи содержимого блоков и ответов LLM"""

def __init__(self, log_dir: str = "chunk_logs"):

self.log_dir = Path(log_dir)

self.log_dir.mkdir(exist_ok=True)

# Создать имя файла журнала (по дате)

today = datetime.now().strftime('%Y%m%d')

self.log_file = self.log_dir / f"chunk_processing_{today}.log"

# Конфигурировать регистратор

self.logger = logging.getLogger('chunk_processor')

self.logger.setLevel(logging.INFO)

# Избежать повторного добавления обработчика

if not self.logger.handlers:

# Обработчик файла

file_handler = logging.FileHandler(self.log_file, encoding='utf-8')

file_handler.setLevel(logging.INFO)

# Форматизатор

formatter = logging.Formatter(

'%(asctime)s | %(levelname)s | %(message)s',

datefmt='%Y-%m-%d %H:%M:%S'

)

file_handler.setFormatter(formatter)

self.logger.addHandler(file_handler)

def log_chunk_start(self, filename: str, chunk_index: int, total_chunks: int):

"""Записать начало обработки блока"""

separator = "=" * 80

self.logger.info(f"\n{separator}")

self.logger.info(f"Начало обработки блока - Файл: {filename} | Блок: {chunk_index + 1}/{total_chunks}")

self.logger.info(f"{separator}")

def log_chunk_content(self, chunk_content: str, chunk_index: int):

"""Записать содержимое блока"""

self.logger.info(f"\n【Содержимое блока {chunk_index + 1}】")

self.logger.info(f"Длина: {len(chunk_content)} символов")

self.logger.info(f"Содержимое:\n{chunk_content}")

self.logger.info(f"{'─' * 60}")

def log_llm_response(self, llm_response: str, chunk_index: int):

"""Записать содержимое ответа LLM"""

self.logger.info(f"\n【Ответ LLM для блока {chunk_index + 1}】")

self.logger.info(f"Длина: {len(llm_response)} символов")

self.logger.info(f"Ответ:\n{llm_response}")

self.logger.info(f"{'─' * 60}")

def log_chunk_complete(self, chunk_index: int, processing_time: float = None):

"""Записать завершение обработки блока"""

if processing_time:

self.logger.info(f"Блок {chunk_index + 1} обработан - Затраченное время: {processing_time:.2f} сек")

else:

self.logger.info(f"Блок {chunk_index + 1} обработан")

self.logger.info(f"{'=' * 80}\n")

def log_file_complete(self, filename: str, total_chunks: int, total_time: float = None):

"""Записать завершение обработки файла"""

separator = "*" * 100

self.logger.info(f"\n{separator}")

if total_time:

self.logger.info(f"Обработка файла завершена - {filename} | Всего блоков: {total_chunks} | Общее затраченное время: {total_time:.2f} сек")

else:

self.logger.info(f"Обработка файла завершена - {filename} | Всего блоков: {total_chunks}")

self.logger.info(f"{separator}\n")

def get_log_file_path(self) -> str:

"""Получить путь файла журнала"""

return str(self.log_file)
