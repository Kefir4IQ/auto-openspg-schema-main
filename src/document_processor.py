#!/usr/bin/env python3

# -*- coding: utf-8 -*-

"""

Модуль обработки документов

Поддерживает извлечение текста и разделение на блоки для документов множественных форматов.

"""

import os

import re

from typing import List, Dict, Any, Optional

from pathlib import Path

import chardet

# Импортировать журнал

from .logger import logger

# Импортировать обработчик Markdown

from .markdown_processor import MarkdownProcessor

# Библиотеки обработки документов

try:

import PyPDF2

logger.success("Библиотека PyPDF2 успешно загружена")

except ImportError:

PyPDF2 = None

logger.warning("Библиотека PyPDF2 не установлена, функция обработки PDF недоступна")

try:

from docx import Document

logger.success("Библиотека python-docx успешно загружена")

except ImportError:

Document = None

logger.warning("Библиотека python-docx не установлена, функция обработки DOCX недоступна")

try:

import pandas as pd

logger.success("Библиотека pandas успешно загружена")

except ImportError:

pd = None

logger.warning("Библиотека pandas не установлена, функция обработки Excel недоступна")

class DocumentProcessor:

"""Обработчик документов, поддерживающий чтение документов множественных форматов и разделение на блоки"""

def __init__(self, chunk_size: int = 1500, chunk_overlap: int = 200,

enable_markdown_semantic: bool = True):

"""

Инициализировать обработчик документов

Args:

chunk_size: размер блока документа

chunk_overlap: размер перекрытия блока

enable_markdown_semantic: включить ли семантическое разделение Markdown

"""

self.chunk_size = chunk_size

self.chunk_overlap = chunk_overlap

self.enable_markdown_semantic = enable_markdown_semantic

# Инициализировать обработчик Markdown

if enable_markdown_semantic:

self.markdown_processor = MarkdownProcessor(

chunk_size=chunk_size,

chunk_overlap=chunk_overlap,

preserve_tables=True

)

logger.info(f"Инициализация обработчика документов завершена - размер блока: {chunk_size}, размер перекрытия: {chunk_overlap}, семантическое разделение Markdown: включено")

else:

self.markdown_processor = None

logger.info(f"Инициализация обработчика документов завершена - размер блока: {chunk_size}, размер перекрытия: {chunk_overlap}, семантическое разделение Markdown: отключено")

def process_document(self, file_path: str) -> List[Dict[str, Any]]:

"""

Обработать один документ, извлечь текст и разделить на блоки

Args:

file_path: путь к файлу документа

Returns:

List[Dict]: список результатов разделения, каждый элемент содержит text, metadata и другую информацию

"""

logger.info(f"Начало обработки документа: {file_path}")

try:

# Выбрать метод обработки в зависимости от расширения файла

file_ext = os.path.splitext(file_path)[1].lower()

logger.debug(f"Обнаружен формат файла: {file_ext}")

# Проверить, является ли файл Markdown и включено ли семантическое разделение

if (self.enable_markdown_semantic and

self.markdown_processor and

self.markdown_processor.is_markdown_file(file_path)):

logger.info("Использование обработчика семантического разделения Markdown для обработки документа")

return self.markdown_processor.process_markdown_file(file_path)

# Для файлов DOCX, если включено семантическое разделение Markdown, преобразовать в Markdown и использовать семантическое разделение

if (file_ext == '.docx' and

self.enable_markdown_semantic and

self.markdown_processor):

logger.info("Преобразование DOCX в Markdown и использование семантического разделения для обработки")

markdown_text = self._convert_docx_to_markdown(file_path)

# Создать временный файл Markdown для обработки

import tempfile

with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False, encoding='utf-8') as temp_file:

temp_file.write(markdown_text)

temp_file_path = temp_file.name

try:

return self.markdown_processor.process_markdown_file(temp_file_path)

finally:

os.unlink(temp_file_path)

# Традиционный процесс обработки документов

if file_ext == '.pdf':

logger.info("Использование экстрактора PDF для обработки документа")

text = self._extract_text_from_pdf(file_path)

elif file_ext == '.docx':

logger.info("Использование экстрактора DOCX для обработки документа (традиционный режим)")

text = self._extract_text_from_docx(file_path)

elif file_ext == '.txt':

logger.info("Использование экстрактора TXT для обработки документа")

text = self._extract_text_from_txt(file_path)

elif file_ext in ['.md', '.markdown', '.mdown', '.mkd']:

logger.info("Использование экстрактора TXT для обработки документа Markdown (традиционный режим)")

text = self._extract_text_from_txt(file_path)

elif file_ext in ['.xlsx', '.xls']:

logger.info("Использование экстрактора Excel для обработки документа")

text = self._extract_text_from_excel(file_path)

else:

logger.error(f"Неподдерживаемый формат файла: {file_ext}")

raise ValueError(f"Неподдерживаемый формат файла: {file_ext}")

logger.success(f"Извлечение текста завершено, исходная длина: {len(text)} символов")

# Очистка и предварительная обработка текста

logger.debug("Начало очистки текста")

text = self._clean_text(text)

logger.info(f"Очистка текста завершена, длина после очистки: {len(text)} символов")

# Разделение на блоки

logger.debug("Начало разделения текста на блоки")

chunks = self._split_text_into_chunks(text)

logger.success(f"Разделение текста на блоки завершено, всего создано {len(chunks)} блоков")

# Возврат структурированных данных разделения

results = []

is_excel = file_ext in ['.xlsx', '.xls']

for i, chunk in enumerate(chunks):

results.append({

'content': chunk,

'chunk_id': i,

'source_file': os.path.basename(file_path),

'char_count': len(chunk),

'file_type': file_ext,

'is_excel_data': is_excel

})

logger.debug(f"Блок {i+1}: {len(chunk)} символов")

logger.success(f"Обработка документа завершена: {file_path}")

return results

except Exception as e:

logger.error(f"Ошибка при обработке документа {file_path}: {str(e)}")

raise Exception(f"Ошибка при обработке документа {file_path}: {str(e)}")

def _extract_text_from_pdf(self, file_path: str) -> str:

"""Извлечь текст из PDF файла"""

if PyPDF2 is None:

logger.error("Библиотека PyPDF2 не установлена, невозможно обработать PDF файл")

raise ImportError("Библиотека PyPDF2 не установлена, пожалуйста выполните: pip install PyPDF2")

logger.debug(f"Начало извлечения текста PDF: {file_path}")

text = ""

try:

with open(file_path, 'rb') as file:

pdf_reader = PyPDF2.PdfReader(file)

total_pages = len(pdf_reader.pages)

logger.info(f"PDF документ содержит {total_pages} страниц")

for i, page in enumerate(pdf_reader.pages):

logger.debug(f"Обработка страницы {i+1}/{total_pages}")

page_text = page.extract_text()

text += page_text + "\n"

logger.debug(f"Страница {i+1} извлекла {len(page_text)} символов")

logger.success(f"Извлечение текста PDF завершено, всего {len(text)} символов")

return text

except Exception as e:

logger.error(f"Ошибка извлечения текста PDF: {str(e)}")

raise Exception(f"Ошибка чтения PDF файла: {str(e)}")

def _extract_text_from_docx(self, file_path: str) -> str:

"""Извлечь текст из DOCX файла"""

if Document is None:

logger.error("Библиотека python-docx не установлена, невозможно обработать DOCX файл")

raise ImportError("Библиотека python-docx не установлена, пожалуйста выполните: pip install python-docx")

logger.debug(f"Начало извлечения текста DOCX: {file_path}")

try:

doc = Document(file_path)

text = ""

paragraph_count = len(doc.paragraphs)

logger.info(f"DOCX документ содержит {paragraph_count} абзацев")

for i, paragraph in enumerate(doc.paragraphs):

if i % 50 == 0: # Записывать прогресс каждые 50 абзацев

logger.debug(f"Обработка абзаца {i+1}/{paragraph_count}")

text += paragraph.text + "\n"

# Извлечь текст из таблиц

table_count = len(doc.tables)

if table_count > 0:

logger.info(f"DOCX документ содержит {table_count} таблиц")

for i, table in enumerate(doc.tables):

logger.debug(f"Обработка таблицы {i+1}/{table_count}")

for row in table.rows:

for cell in row.cells:

text += cell.text + " "

text += "\n"

logger.success(f"Извлечение текста DOCX завершено, всего {len(text)} символов")

return text

except Exception as e:

logger.error(f"Ошибка извлечения текста DOCX: {str(e)}")

raise Exception(f"Ошибка чтения DOCX файла: {str(e)}")

def _convert_docx_to_markdown(self, file_path: str) -> str:

"""Преобразовать DOCX файл в формат Markdown"""

if Document is None:

logger.error("Библиотека python-docx не установлена, невозможно обработать DOCX файл")

raise ImportError("Библиотека python-docx не установлена, пожалуйста выполните: pip install python-docx")

logger.debug(f"Начало преобразования DOCX в Markdown: {file_path}")

try:

doc = Document(file_path)

markdown_lines = []

# Обработать абзацы

for paragraph in doc.paragraphs:

if not paragraph.text.strip():

continue

# Проверить, является ли заголовком

if paragraph.style.name.startswith('Heading'):

# Извлечь уровень заголовка

try:

level = int(paragraph.style.name.split()[-1])

level = min(level, 6) # Markdown поддерживает максимум 6 уровней заголовков

except (ValueError, IndexError):

level = 1

markdown_lines.append(f"{'#' * level} {paragraph.text.strip()}")

markdown_lines.append("") # Добавить пустую строку после заголовка

else:

# Обычный абзац

text = paragraph.text.strip()

if text:

# Проверить, является ли элементом списка (простая проверка)

if text.startswith(('•', '·', '-', '*')) or re.match(r'^\d+\.', text):

# Преобразовать в формат списка Markdown

if text.startswith(('•', '·')):

text = text[1:].strip()

markdown_lines.append(f"- {text}")

elif text.startswith(('-', '*')):

text = text[1:].strip()

markdown_lines.append(f"- {text}")

else:

# Нумерованный список

markdown_lines.append(text)

else:

markdown_lines.append(text)

markdown_lines.append("") # Добавить пустую строку после абзаца

# Обработать таблицы

for table_idx, table in enumerate(doc.tables):

markdown_lines.append("") # Добавить пустую строку перед таблицей

# Обработать строки таблицы

for row_idx, row in enumerate(table.rows):

row_cells = []

for cell in row.cells:

# Очистить текст ячейки

cell_text = cell.text.strip().replace('\n', ' ').replace('|', '\|')

row_cells.append(cell_text)

# Создать строку таблицы Markdown

markdown_lines.append(f"| {' | '.join(row_cells)} |")

# Если это первая строка, добавить разделитель

if row_idx == 0:

separator = ['---'] * len(row_cells)

markdown_lines.append(f"| {' | '.join(separator)} |")

markdown_lines.append("") # Добавить пустую строку после таблицы

markdown_text = "\n".join(markdown_lines)

logger.success(f"Преобразование DOCX в Markdown завершено, создано {len(markdown_text)} символов")

return markdown_text

except Exception as e:

logger.error(f"Ошибка преобразования DOCX в Markdown: {str(e)}")

# Если преобразование не удалось, вернуться к традиционному извлечению текста

logger.warning("Возврат к традиционному режиму извлечения текста")

return self._extract_text_from_docx(file_path)

def _extract_text_from_txt(self, file_path: str) -> str:

"""Извлечь текст из TXT файла"""

logger.debug(f"Начало извлечения текста TXT: {file_path}")

try:

# Определить кодировку файла

logger.debug("Определение кодировки файла")

with open(file_path, 'rb') as file:

raw_data = file.read()

encoding_result = chardet.detect(raw_data)

encoding = encoding_result['encoding']

confidence = encoding_result['confidence']

logger.info(f"Определена кодировка файла: {encoding} (уверенность: {confidence:.2f})")

# Использовать определенную кодировку для чтения файла

final_encoding = encoding or 'utf-8'

logger.debug(f"Чтение файла с кодировкой {final_encoding}")

with open(file_path, 'r', encoding=final_encoding) as file:

text = file.read()

logger.success(f"Извлечение текста TXT завершено, всего {len(text)} символов")

return text

except Exception as e:

logger.error(f"Ошибка извлечения текста TXT: {str(e)}")

raise Exception(f"Ошибка чтения TXT файла: {str(e)}")

def _extract_text_from_excel(self, file_path: str) -> str:

"""Извлечь текст из файла Excel"""

if pd is None:

logger.error("Библиотека pandas не установлена, невозможно обработать файл Excel")

raise ImportError("Библиотека pandas не установлена, пожалуйста выполните: pip install pandas")

logger.debug(f"Начало извлечения текста Excel: {file_path}")

try:

# Использовать конструкцию with для обеспечения правильного закрытия дескриптора файла

with pd.ExcelFile(file_path) as excel_file:

sheet_names = excel_file.sheet_names

logger.info(f"Файл Excel содержит {len(sheet_names)} листов: {sheet_names}")

all_text = []

for sheet_name in sheet_names:

logger.debug(f"Обработка листа: {sheet_name}")

# Чтение данных листа

df = excel_file.parse(sheet_name)

# Добавить заголовок листа

all_text.append(f"\n=== Лист: {sheet_name} ===\n")

# Проверить, не пустой ли лист

if df.empty:

logger.warning(f"Лист {sheet_name} пустой")

all_text.append("(этот лист пустой)\n")

continue

logger.info(f"Лист {sheet_name}: {df.shape[0]} строк x {df.shape[1]} столбцов")

# Ограничить количество обрабатываемых строк, избежать излишнего содержимого

max_rows = 100 # Ограничить максимум 100 строк для каждого листа

if df.shape[0] > max_rows:

logger.warning(f"Лист {sheet_name} содержит {df.shape[0]} строк, обработано первые {max_rows} строк")

df = df.head(max_rows)

all_text.append(f"(примечание: этот лист содержит {df.shape[0]} строк, показаны только первые {max_rows} строк)\n")

# Преобразовать DataFrame в структурированный текст

# 1. Добавить заголовки столбцов

headers = df.columns.tolist()

all_text.append(f"Заголовки столбцов: {' | '.join(str(h) for h in headers)}\n")

# 2. Добавить строки данных

for idx, row in df.iterrows():

row_data = []

for col in df.columns:

cell_value = row[col]

# Обработать значения NaN

if pd.isna(cell_value):

cell_value = ""

else:

cell_value = str(cell_value).strip()

# Ограничить длину содержимого ячейки

if len(cell_value) > 50:

cell_value = cell_value[:50] + "..."

row_data.append(cell_value)

# Создать структурированный текст строки

row_text = " | ".join(row_data)

all_text.append(f"Строка{idx+1}: {row_text}\n")

# Добавить разделитель листа

all_text.append("\n" + "="*50 + "\n")

# Объединить все текст

final_text = "".join(all_text)

logger.success(f"Извлечение текста Excel завершено, всего {len(final_text)} символов")

return final_text

except Exception as e:

logger.error(f"Ошибка извлечения текста Excel: {str(e)}")

raise Exception(f"Ошибка чтения файла Excel: {str(e)}")

def _clean_text(self, text: str) -> str:

"""Очистить и предварительно обработать текст"""

logger.debug("Начало очистки текста")

original_length = len(text)

# Удалить лишние пробельные символы

logger.debug("Удаление лишних пробельных символов")

text = re.sub(r'\s+', ' ', text)

# Удалить специальные символы (сохранить китайские, английские, цифры и основную пунктуацию)

logger.debug("Удаление специальных символов, сохранение китайских, английских символов, цифр и основной пунктуации")

text = re.sub(r'[^\u4e00-\u9fff\w\s.,;:!?()[\]{}\"\''-]', ' ', text)

# Удалить лишние пустые строки

logger.debug("Удаление лишних пустых строк")

text = re.sub(r'\n\s*\n', '\n', text)

final_length = len(text.strip())

logger.info(f"Очистка текста завершена: {original_length} -> {final_length} символов")

return text.strip()

def _split_text_into_chunks(self, text: str) -> List[str]:

"""Разделить текст на блоки"""

logger.debug(f"Начало разделения текста, целевой размер: {self.chunk_size}, перекрытие: {self.chunk_overlap}")

if len(text) <= self.chunk_size:

logger.info(f"Длина текста {len(text)} меньше размера блока, возвращается один блок")

return [text]

chunks = []

start = 0

chunk_count = 0

while start < len(text):

# Определить позицию окончания текущего блока

end = start + self.chunk_size

if end >= len(text):

# Последний блок

final_chunk = text[start:]

chunks.append(final_chunk)

chunk_count += 1

logger.debug(f"Создан последний блок {chunk_count}: {len(final_chunk)} символов")

break

# Попытаться разделить на точке, восклицательном знаке или вопросительном знаке

chunk_text = text[start:end]

# Поиск оптимальной точки разделения

split_point = self._find_best_split_point(chunk_text)

logger.debug(f"Поиск точки разделения в блоке {chunk_count + 1}, результат: {split_point}")

if split_point > 0:

actual_end = start + split_point

current_chunk = text[start:actual_end]

chunks.append(current_chunk)

chunk_count += 1

logger.debug(f"Создан блок {chunk_count}: {len(current_chunk)} символов (позиция {start}-{actual_end})")

start = actual_end - self.chunk_overlap

else:

# Если не найдена хорошая точка разделения, выполнить принудительное разделение в указанной позиции

current_chunk = text[start:end]

chunks.append(current_chunk)

chunk_count += 1

logger.debug(f"Принудительное разделение создало блок {chunk_count}: {len(current_chunk)} символов (позиция {start}-{end})")

start = end - self.chunk_overlap

# Убедиться, что start не будет отрицательным

if start < 0:

start = 0

logger.warning("Корректировка начальной позиции, чтобы избежать отрицательного значения")

final_chunks = [chunk.strip() for chunk in chunks if chunk.strip()]

logger.success(f"Разделение текста завершено, всего создано {len(final_chunks)} блоков")

# Записать статистику разделения

if final_chunks:

chunk_sizes = [len(chunk) for chunk in final_chunks]

avg_size = sum(chunk_sizes) / len(chunk_sizes)

min_size = min(chunk_sizes)

max_size = max(chunk_sizes)

logger.info(f"Статистика разделения - средняя: {avg_size:.0f}, минимум: {min_size}, максимум: {max_size} символов")

return final_chunks

def _find_best_split_point(self, text: str) -> int:

"""Найти оптимальную точку разделения в тексте"""

logger.debug(f"Поиск оптимальной точки разделения в {len(text)} символов текста")

# Приоритет: точка > переновая строка > другая пунктуация > пробел

split_chars = ['.', '。', '\n', '!', '！', '?', '？', ';', '；', ',', '，', ' ']

min_position = int(len(text) * 0.7) # Убедиться, что точка разделения находится в последних 70% текста

logger.debug(f"Минимальная позиция разделения: {min_position} (70% from {len(text)})")

# Поиск от конца до начала, найти оптимальную точку разделения

for char in split_chars:

pos = text.rfind(char)

logger.debug(f"Последнее вхождение символа '{char}': {pos}")

if pos > min_position:

logger.debug(f"Найдена подходящая точка разделения: позиция {pos + 1}, символ '{char}'")

return pos + 1

logger.warning("Подходящая точка разделения не найдена, будет выполнено принудительное разделение")

return 0 # Подходящая точка разделения не найдена

def get_document_info(self, file_path: str) -> Dict[str, Any]:

"""Получить основную информацию о документе"""

file_size = os.path.getsize(file_path)

file_ext = os.path.splitext(file_path)[1].lower()

# Поддерживаемые форматы файлов

supported_formats = ['.pdf', '.docx', '.txt', '.md', '.markdown', '.mdown', '.mkd', '.xlsx', '.xls']

# Проверить, поддерживается ли семантическое разделение Markdown

markdown_semantic = (self.enable_markdown_semantic and

self.markdown_processor and

self.markdown_processor.is_markdown_file(file_path))

return {

'filename': os.path.basename(file_path),

'file_size': file_size,

'file_type': file_ext,

'supported': file_ext in supported_formats,

'markdown_semantic': markdown_semantic

}
