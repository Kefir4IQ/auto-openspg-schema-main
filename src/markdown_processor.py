#!/usr/bin/env python3

# -*- coding: utf-8 -*-

"""

Модуль обработки документов Markdown

Поддерживает интеллектуальное разделение на блоки на основе семантической структуры Markdown с особой оптимизацией для обработки таблиц.

"""

import re

from typing import List, Dict, Any, Optional, Tuple

from pathlib import Path

import chardet

# Импортировать логирование

from .logger import logger

# Библиотека обработки Markdown

try:

import markdown

from markdown.extensions import tables, toc

logger.success("Библиотека markdown успешно загружена")

except ImportError:

markdown = None

logger.warning("Библиотека markdown не установлена, функция обработки Markdown недоступна")

try:

from markdown_it import MarkdownIt

from markdown_it.tree import SyntaxTreeNode

logger.success("Библиотека markdown-it-py успешно загружена")

except ImportError:

MarkdownIt = None

logger.warning("Библиотека markdown-it-py не установлена, функция продвинутого разбора Markdown недоступна")

class MarkdownChunk:

"""Структура данных блока Markdown"""

def __init__(self, content: str, chunk_type: str, level: int = 0,

metadata: Optional[Dict[str, Any]] = None):

self.content = content.strip()

self.chunk_type = chunk_type # 'heading', 'paragraph', 'table', 'list', 'code', 'mixed'

self.level = level # уровень заголовка или уровень вложенности

self.metadata = metadata or {}

self.char_count = len(self.content)

def to_dict(self) -> Dict[str, Any]:

"""Преобразовать в формат словаря"""

return {

'content': self.content,

'chunk_type': self.chunk_type,

'level': self.level,

'char_count': self.char_count,

'metadata': self.metadata

}

class MarkdownProcessor:

"""Обработчик документов Markdown, поддерживающий семантическое разделение и оптимизацию таблиц"""

def __init__(self, chunk_size: int = 1500, chunk_overlap: int = 200,

preserve_tables: bool = True):

"""

Инициализировать обработчик Markdown

Args:

chunk_size: целевой размер блока

chunk_overlap: размер перекрытия блока

preserve_tables: сохранять ли целостность таблиц

"""

self.chunk_size = chunk_size

self.chunk_overlap = chunk_overlap

self.preserve_tables = preserve_tables

logger.info(f"Инициализация обработчика Markdown завершена - размер блока: {chunk_size}, сохранение целостности таблиц: {preserve_tables}")

def process_markdown_file(self, file_path: str) -> List[Dict[str, Any]]:

"""

Обработать файл Markdown, вернуть результаты семантического разделения

Args:

file_path: путь к файлу Markdown

Returns:

List[Dict]: список результатов разделения

"""

logger.info(f"Начало обработки файла Markdown: {file_path}")

try:

# Прочитать содержимое файла

content = self._read_markdown_file(file_path)

logger.success(f"Чтение файла завершено, исходная длина: {len(content)} символов")

# Разобрать структуру Markdown

chunks = self._parse_markdown_structure(content)

logger.success(f"Разбор структуры Markdown завершен, идентифицировано {len(chunks)} семантических блоков")

# Оптимизировать размеры блоков

optimized_chunks = self._optimize_chunk_sizes(chunks)

logger.success(f"Оптимизация блоков завершена, сгенерировано {len(optimized_chunks)} блоков")

# Преобразовать в стандартный формат

results = []

for i, chunk in enumerate(optimized_chunks):

result = chunk.to_dict()

result.update({

'chunk_id': i,

'source_file': Path(file_path).name,

'file_type': 'markdown'

})

results.append(result)

logger.debug(f"Блок {i+1} ({chunk.chunk_type}): {chunk.char_count} символов")

# Логирование статистики

self._log_chunk_statistics(optimized_chunks)

return results

except Exception as e:

logger.error(f"Ошибка при обработке файла Markdown: {str(e)}")

raise

def _read_markdown_file(self, file_path: str) -> str:

"""Прочитать содержимое файла Markdown"""

try:

# Определить кодировку файла

with open(file_path, 'rb') as f:

raw_data = f.read()

encoding_result = chardet.detect(raw_data)

encoding = encoding_result.get('encoding', 'utf-8')

logger.debug(f"Обнаружена кодировка файла: {encoding}")

# Прочитать содержимое файла

with open(file_path, 'r', encoding=encoding, errors='ignore') as f:

content = f.read()

return content

except Exception as e:

logger.error(f"Ошибка чтения файла Markdown: {str(e)}")

raise

def _parse_markdown_structure(self, content: str) -> List[MarkdownChunk]:

"""Разобрать структуру Markdown, идентифицировать различные типы блоков содержимого"""

logger.debug("Начало разбора структуры Markdown")

chunks = []

lines = content.split('\n')

current_block = []

current_type = None

current_level = 0

in_table = False

in_code_block = False

code_fence = None

i = 0

while i < len(lines):

line = lines[i]

stripped_line = line.strip()

# Обработка блоков кода

if stripped_line.startswith('```') or stripped_line.startswith('~~~'):

if not in_code_block:

# Начало блока кода

if current_block:

chunks.append(self._create_chunk(current_block, current_type, current_level))

current_block = []

in_code_block = True

code_fence = stripped_line[:3]

current_type = 'code'

current_block = [line]

else:

# Конец блока кода

if stripped_line.startswith(code_fence):

current_block.append(line)

chunks.append(self._create_chunk(current_block, current_type, current_level))

current_block = []

in_code_block = False

code_fence = None

current_type = None

else:

current_block.append(line)

i += 1

continue

# Внутри блока кода, прямое добавление строк

if in_code_block:

current_block.append(line)

i += 1

continue

# Обнаружение таблицы

if self._is_table_row(line) or (stripped_line and '|' in stripped_line):

if not in_table:

# Начало таблицы

if current_block:

chunks.append(self._create_chunk(current_block, current_type, current_level))

current_block = []

in_table = True

current_type = 'table'

# Проверить, есть ли заголовок таблицы (предыдущая строка)

if i > 0 and lines[i-1].strip() and not self._is_table_row(lines[i-1]):

# Возможный заголовок таблицы

table_title = lines[i-1].strip()

if not table_title.startswith('#'):

current_block = [lines[i-1], line]

else:

current_block = [line]

else:

current_block = [line]

else:

current_block.append(line)

i += 1

continue

# Обнаружение конца таблицы

if in_table and (not stripped_line or not ('|' in stripped_line)):

# Конец таблицы

if current_block:

chunks.append(self._create_chunk(current_block, current_type, current_level))

current_block = []

in_table = False

current_type = None

# Обработать текущую строку (если не пустая)

if stripped_line:

i -= 1 # Вернуться на одну строку, пересчитать

i += 1

continue

# Обнаружение заголовка

heading_match = re.match(r'^(#{1,6})\s+(.+)$', stripped_line)

if heading_match:

# Сохранить предыдущий блок

if current_block:

chunks.append(self._create_chunk(current_block, current_type, current_level))

current_block = []

# Создать блок заголовка

level = len(heading_match.group(1))

chunks.append(MarkdownChunk(

content=line,

chunk_type='heading',

level=level,

metadata={'title': heading_match.group(2)}

))

current_type = 'paragraph' # После заголовка обычно идет параграф

current_level = 0

i += 1

continue

# Обнаружение списка

if re.match(r'^\s*[-*+]\s+', line) or re.match(r'^\s*\d+\.\s+', line):

if current_type != 'list':

if current_block:

chunks.append(self._create_chunk(current_block, current_type, current_level))

current_block = []

current_type = 'list'

current_block.append(line)

i += 1

continue

# Обработка пустых строк

if not stripped_line:

if current_block and current_type:

# Пустая строка может означать конец блока

if current_type in ['paragraph', 'list']:

# Проверить следующую непустую строку

next_non_empty = self._find_next_non_empty_line(lines, i + 1)

if next_non_empty and (self._is_new_block_start(lines[next_non_empty])):

# Завершить текущий блок

chunks.append(self._create_chunk(current_block, current_type, current_level))

current_block = []

current_type = None

else:

# Сохранить пустую строку

current_block.append(line)

else:

current_block.append(line)

i += 1

continue

# Обычная текстовая строка

if current_type is None:

current_type = 'paragraph'

current_block.append(line)

i += 1

# Обработать последний блок

if current_block:

chunks.append(self._create_chunk(current_block, current_type, current_level))

logger.debug(f"Разбор завершен, идентифицировано {len(chunks)} семантических блоков")

return chunks

def _is_table_row(self, line: str) -> bool:

"""Обнаружить, является ли строка строкой таблицы"""

stripped = line.strip()

if not stripped:

return False

# Обнаружить строку разделителя таблицы (например: |---|---|---| или |:---|:---:|---:|)

if re.match(r'^\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?$', stripped):

return True

# Обнаружить обычную строку таблицы (содержит символ трубы)

if '|' in stripped and stripped.count('|') >= 2:

return True

return False

def _find_next_non_empty_line(self, lines: List[str], start_index: int) -> Optional[int]:

"""Найти индекс следующей непустой строки"""

for i in range(start_index, len(lines)):

if lines[i].strip():

return i

return None

def _is_new_block_start(self, line: str) -> bool:

"""Обнаружить, является ли это началом нового блока"""

stripped = line.strip()

# Заголовок

if re.match(r'^#{1,6}\s+', stripped):

return True

# Список

if re.match(r'^\s*[-*+]\s+', line) or re.match(r'^\s*\d+\.\s+', line):

return True

# Блок кода

if stripped.startswith('```') or stripped.startswith('~~~'):

return True

# Таблица

if self._is_table_row(line):

return True

return False

def _create_chunk(self, lines: List[str], chunk_type: str, level: int) -> MarkdownChunk:

"""Создать объект блока"""

content = '\n'.join(lines)

metadata = {}

if chunk_type == 'table':

metadata['table_info'] = self._analyze_table(lines)

elif chunk_type == 'list':

metadata['list_info'] = self._analyze_list(lines)

return MarkdownChunk(

content=content,

chunk_type=chunk_type or 'paragraph',

level=level,

metadata=metadata

)

def _analyze_table(self, lines: List[str]) -> Dict[str, Any]:

"""Анализировать структуру таблицы"""

table_lines = [line for line in lines if line.strip()]

if not table_lines:

return {}

# Найти заголовок и разделитель

header_row = None

separator_row = None

data_rows = []

for i, line in enumerate(table_lines):

if self._is_table_row(line):

if re.match(r'^\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?$', line.strip()):

separator_row = i

if i > 0:

header_row = i - 1

else:

if separator_row is not None and i > separator_row:

data_rows.append(i)

elif separator_row is None:

data_rows.append(i)

# Вычислить количество столбцов

column_count = 0

if header_row is not None:

column_count = table_lines[header_row].count('|') - 1

if not table_lines[header_row].strip().startswith('|'):

column_count += 1

return {

'row_count': len(data_rows) + (1 if header_row is not None else 0),

'column_count': column_count,

'has_header': header_row is not None,

'data_row_count': len(data_rows)

}

def _analyze_list(self, lines: List[str]) -> Dict[str, Any]:

"""Анализировать структуру списка"""

list_items = []

for line in lines:

if re.match(r'^\s*[-*+]\s+', line) or re.match(r'^\s*\d+\.\s+', line):

list_items.append(line.strip())

return {

'item_count': len(list_items),

'is_ordered': any(re.match(r'^\s*\d+\.\s+', line) for line in lines)

}

def _optimize_chunk_sizes(self, chunks: List[MarkdownChunk]) -> List[MarkdownChunk]:

"""Оптимизировать размеры блоков, реализовать умное разделение и объединение"""

logger.debug("Начало оптимизации размера блока")

optimized_chunks = []

current_group = []

current_size = 0

for chunk in chunks:

# Специальная обработка таблиц: если включена защита таблиц, таблицы не разделяются

if chunk.chunk_type == 'table' and self.preserve_tables:

# Сначала обработать текущую группу

if current_group:

optimized_chunks.extend(self._finalize_chunk_group(current_group))

current_group = []

current_size = 0

# Обработать таблицу отдельно

if chunk.char_count > self.chunk_size:

logger.info(f"Размер таблицы {chunk.char_count} превышает лимит {self.chunk_size}, но сохраняет целостность")

optimized_chunks.append(chunk)

continue

# Проверить, может ли быть добавлено в текущую группу

if current_size + chunk.char_count <= self.chunk_size:

current_group.append(chunk)

current_size += chunk.char_count

else:

# Текущая группа заполнена, обработать и начать новую группу

if current_group:

optimized_chunks.extend(self._finalize_chunk_group(current_group))

# Проверить, нужно ли разделить текущий блок

if chunk.char_count > self.chunk_size:

optimized_chunks.extend(self._split_large_chunk(chunk))

current_group = []

current_size = 0

else:

current_group = [chunk]

current_size = chunk.char_count

# Обработать последнюю группу

if current_group:

optimized_chunks.extend(self._finalize_chunk_group(current_group))

logger.debug(f"Оптимизация блока завершена, оптимизировано с {len(chunks)} блоков на {len(optimized_chunks)} блоков")

return optimized_chunks

def _finalize_chunk_group(self, group: List[MarkdownChunk]) -> List[MarkdownChunk]:

"""Завершить обработку группы блоков"""

if len(group) == 1:

return group

# Объединить несколько маленьких блоков

combined_content = '\n\n'.join(chunk.content for chunk in group)

combined_metadata = {

'combined_chunks': len(group),

'original_types': [chunk.chunk_type for chunk in group]

}

return [MarkdownChunk(

content=combined_content,

chunk_type='mixed',

level=0,

metadata=combined_metadata

)]

def _split_large_chunk(self, chunk: MarkdownChunk) -> List[MarkdownChunk]:

"""Разделить слишком большие блоки, используя стратегию среднего разделения"""

logger.debug(f"Разделение большого блока: {chunk.char_count} символов ({chunk.chunk_type})")

# Вычислить количество разделений

split_count = (chunk.char_count + self.chunk_size - 1) // self.chunk_size

target_size = chunk.char_count // split_count

logger.debug(f"Целевое разделение на {split_count} блоков, каждый примерно {target_size} символов")

# Разделить по строкам

lines = chunk.content.split('\n')

sub_chunks = []

current_lines = []

current_size = 0

for line in lines:

line_size = len(line) + 1 # +1 для символа новой строки

if current_size + line_size > target_size and current_lines:

# Создать подблок

sub_content = '\n'.join(current_lines)

sub_chunks.append(MarkdownChunk(

content=sub_content,

chunk_type=chunk.chunk_type,

level=chunk.level,

metadata={**chunk.metadata, 'split_part': len(sub_chunks) + 1}

))

current_lines = [line]

current_size = line_size

else:

current_lines.append(line)

current_size += line_size

# Обработать последние строки

if current_lines:

sub_content = '\n'.join(current_lines)

sub_chunks.append(MarkdownChunk(

content=sub_content,

chunk_type=chunk.chunk_type,

level=chunk.level,

metadata={**chunk.metadata, 'split_part': len(sub_chunks) + 1}

))

logger.debug(f"Большой блок разделен, сгенерировано {len(sub_chunks)} подблоков")

return sub_chunks

def _log_chunk_statistics(self, chunks: List[MarkdownChunk]):

"""Логирование статистики разделения"""

if not chunks:

return

# Статистика по типам

type_counts = {}

type_sizes = {}

for chunk in chunks:

chunk_type = chunk.chunk_type

type_counts[chunk_type] = type_counts.get(chunk_type, 0) + 1

if chunk_type not in type_sizes:

type_sizes[chunk_type] = []

type_sizes[chunk_type].append(chunk.char_count)

# Общая статистика

total_chars = sum(chunk.char_count for chunk in chunks)

avg_size = total_chars / len(chunks)

min_size = min(chunk.char_count for chunk in chunks)

max_size = max(chunk.char_count for chunk in chunks)

logger.info(f"Статистика разделения - Всего: {len(chunks)}, Средняя: {avg_size:.0f}, Минимум: {min_size}, Максимум: {max_size} символов")

# Статистика по типам

for chunk_type, count in type_counts.items():

sizes = type_sizes[chunk_type]

avg_type_size = sum(sizes) / len(sizes)

logger.info(f" {chunk_type}: {count} штук, средняя {avg_type_size:.0f} символов")

def get_supported_extensions(self) -> List[str]:

"""Получить поддерживаемые расширения файлов"""

return ['.md', '.markdown', '.mdown', '.mkd']

def is_markdown_file(self, file_path: str) -> bool:

"""Проверить, является ли файл файлом Markdown"""

ext = Path(file_path).suffix.lower()

return ext in self.get_supported_extensions()
