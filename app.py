import streamlit as st

import os

from typing import List, Dict, Any

import json

from datetime import datetime

import time

import zipfile

import shutil

from src.document_processor import DocumentProcessor

from src.schema_generator import SchemaGenerator

from src.schema_manager import SchemaManager

from src.llm_client import LLMClient

from src.logger import logger

from src.chunk_logger import ChunkLogger

import gc

import subprocess

import platform

def _safe_remove_file(file_path: str, max_retries: int = 3) -> bool:

"""Безопасно удалить файл с механизмом повтора"""

for attempt in range(max_retries):

try:

# Принудительная сборка мусора, освобождение возможных дескрипторов файлов

gc.collect()

time.sleep(0.1) # Короткая пауза

if os.path.exists(file_path):

os.remove(file_path)

logger.debug(f"Успешно удален временный файл: {file_path}")

return True

else:

logger.debug(f"Файл не существует, удаление не требуется: {file_path}")

return True

except PermissionError as e:

logger.warning(f"Ошибка удаления файла (попытка {attempt + 1}/{max_retries}): {str(e)}")

if attempt < max_retries - 1:

time.sleep(0.5) # Более длительная пауза

else:

# Последняя попытка: использование системной команды для принудительного удаления на Windows

if platform.system() == "Windows":

try:

subprocess.run(["del", "/f", file_path], shell=True, check=True, capture_output=True)

logger.info(f"Файл принудительно удален системной командой: {file_path}")

return True

except subprocess.CalledProcessError:

logger.error(f"Невозможно удалить временный файл: {file_path}, удалите вручную")

return False

else:

logger.error(f"Невозможно удалить временный файл: {file_path}, удалите вручную")

return False

except Exception as e:

logger.error(f"Неизвестная ошибка при удалении файла: {str(e)}")

return False

return False

def collect_all_chunks_text(source_dirs: List[str]) -> str:

"""Собрать весь текст блоков из всех каталогов и объединить в содержимое одного файла

Аргументы:

source_dirs: список каталогов, содержащих файлы блоков

Возвращает:

str: объединённое содержимое всех текстов блоков

"""

all_chunks_content = []

for source_dir in source_dirs:

chunks_dir = os.path.join(source_dir, 'chunks')

if os.path.exists(chunks_dir):

# Получить название документа

doc_name = os.path.basename(source_dir)

all_chunks_content.append(f"\n{'='*80}\nДокумент: {doc_name}\n{'='*80}\n")

# Получить все файлы chunk и отсортировать

chunk_files = [f for f in os.listdir(chunks_dir) if f.startswith('chunk_') and f.endswith('.txt')]

chunk_files.sort()

for chunk_file in chunk_files:

chunk_path = os.path.join(chunks_dir, chunk_file)

try:

with open(chunk_path, 'r', encoding='utf-8') as f:

chunk_content = f.read().strip()

all_chunks_content.append(f"\n--- {chunk_file} ---\n")

all_chunks_content.append(chunk_content)

all_chunks_content.append("\n")

except Exception as e:

logger.error(f"Ошибка чтения файла блока {chunk_path}: {str(e)}")

all_chunks_content.append(f"\n--- {chunk_file} (ошибка чтения) ---\n")

all_chunks_content.append(f"Ошибка: {str(e)}\n")

return ''.join(all_chunks_content)

def collect_all_schemas_text(source_dirs: List[str]) -> str:

"""Собрать весь текст schema из всех каталогов и объединить в содержимое одного файла

Аргументы:

source_dirs: список каталогов, содержащих файлы schema

Возвращает:

str: объединённое содержимое всех текстов schema

"""

all_schemas_content = []

for source_dir in source_dirs:

schemas_dir = os.path.join(source_dir, 'schemas')

if os.path.exists(schemas_dir):

# Получить название документа

doc_name = os.path.basename(source_dir)

all_schemas_content.append(f"\n{'='*80}\nДокумент: {doc_name}\n{'='*80}\n")

# Получить все файлы schema и отсортировать

schema_files = [f for f in os.listdir(schemas_dir) if f.startswith('schema_') and f.endswith('.txt')]

schema_files.sort()

for schema_file in schema_files:

schema_path = os.path.join(schemas_dir, schema_file)

try:

with open(schema_path, 'r', encoding='utf-8') as f:

schema_content = f.read().strip()

all_schemas_content.append(f"\n--- {schema_file} ---\n")

all_schemas_content.append(schema_content)

all_schemas_content.append("\n")

except Exception as e:

logger.error(f"Ошибка чтения файла schema {schema_path}: {str(e)}")

all_schemas_content.append(f"\n--- {schema_file} (ошибка чтения) ---\n")

all_schemas_content.append(f"Ошибка: {str(e)}\n")

return ''.join(all_schemas_content)

def create_zip_archive(source_dirs: List[str], zip_filename: str) -> str:

"""Создать zip-архив, содержащий основные файлы, содержащий только содержимое папок chunks и schemas

Аргументы:

source_dirs: список каталогов для сжатия

zip_filename: имя выходного zip-файла

Возвращает:

str: путь к созданному zip-файлу

"""

try:

with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:

# Добавлять только основные файлы, не включая внешнюю структуру каталогов

for i, source_dir in enumerate(source_dirs):

if os.path.exists(source_dir):

doc_name = os.path.basename(source_dir)

# Добавить отчет о сводке обработки

summary_file = os.path.join(source_dir, 'processing_summary.txt')

if os.path.exists(summary_file):

zipf.write(summary_file, f'{doc_name}_processing_summary.txt')

# Добавить файлы из папки chunks

chunks_dir = os.path.join(source_dir, 'chunks')

if os.path.exists(chunks_dir):

for file in os.listdir(chunks_dir):

if file.endswith('.txt'):

file_path = os.path.join(chunks_dir, file)

# Использовать префикс имена документа, чтобы избежать конфликтов имён файлов

arcname = f'chunks/{doc_name}_{file}'

zipf.write(file_path, arcname)

# Добавить файлы из папки schemas

schemas_dir = os.path.join(source_dir, 'schemas')

if os.path.exists(schemas_dir):

for file in os.listdir(schemas_dir):

if file.endswith('.txt'):

file_path = os.path.join(schemas_dir, file)

# Использовать префикс имена документа, чтобы избежать конфликтов имён файлов

arcname = f'schemas/{doc_name}_{file}'

zipf.write(file_path, arcname)

# Добавить объединённый текстовый файл блоков

all_chunks_text = collect_all_chunks_text(source_dirs)

if all_chunks_text.strip():

zipf.writestr('Все_текст_блоков.txt', all_chunks_text)

logger.info("Добавлен объединённый текстовый файл блоков в zip-архив")

# Добавить объединённый текстовый файл schema

all_schemas_text = collect_all_schemas_text(source_dirs)

if all_schemas_text.strip():

zipf.writestr('Все_текст_Schema.txt', all_schemas_text)

logger.info("Добавлен объединённый текстовый файл schema в zip-архив")

logger.info(f"Успешно создан zip-файл: {zip_filename}")

return zip_filename

except Exception as e:

logger.error(f"Ошибка при создании zip-файла: {str(e)}")

raise

def main():

st.set_page_config(

page_title="Автогенератор OpenSPG Schema",

page_icon="🔗",

layout="wide"

)

st.title("🔗 Автогенератор OpenSPG Schema")

st.markdown("---")

# Конфигурация боковой панели

with st.sidebar:

st.header("⚙️ Конфигурация")

# Конфигурация LLM

st.subheader("Параметры LLM")

# Параметры профессиональной области

domain_expertise = st.text_input(

"Профессиональная область",

value="",

placeholder="Например: техника предотвращения утечек туннелей, проектирование строительных конструкций, механическое производство и т. д.",

help="Укажите область экспертизы для повышения способности распознавания Schema области, оставьте пустым для использования универсальных параметров"

)

# Выбор поставщика LLM

provider = st.selectbox(

"Поставщик LLM",

["OpenAI", "Ollama"],

help="Выберите поставщика услуги LLM для использования"

)

if provider == "OpenAI":

api_key = st.text_input("OpenAI API Key", type="password")

base_url = st.text_input(

"Base URL (опционально)",

placeholder="https://api.openai.com/v1",

help="Пользовательский URL интерфейса, совместимого с OpenAI"

)

model_name = st.text_input(

"Название модели",

value="deepseek-chat",

help="Введите название модели, такие как gpt-4, gpt-3.5-turbo, claude-3-sonnet и т. д."

)

else: # Ollama

api_key = None

base_url = st.text_input(

"URL Ollama",

value="http://localhost:11434",

help="Адрес URL сервиса Ollama"

)

model_name = st.text_input(

"Название модели",

value="llama2",

help="Название модели в Ollama, такие как llama2, mistral и т. д."

)

# Конфигурация обработки документов

st.subheader("Параметры обработки документов")

chunk_size = st.slider("Размер блока документа", 200, 2000, 500)

chunk_overlap = st.slider("Размер перекрытия блока", 0, 100, 0)

# Опции обработки Markdown

enable_markdown_semantic = st.checkbox(

"Включить семантическое разделение Markdown",

value=True,

help="Выполнить семантическое разделение документов Markdown, сохранить целостность таблиц, повысить качество извлечения отношений объектов"

)

# Конфигурация Schema

st.subheader("Параметры Schema")

namespace = st.text_input("Пространство имён", value="Engineering")

# Инициализация session state

if 'schema_manager' not in st.session_state:

st.session_state.schema_manager = SchemaManager(namespace)

# Инициализировать processing_results только когда действительно необходимо, избежать случайного очищения

if 'processing_results' not in st.session_state:

st.session_state.processing_results = []

logger.debug("Инициализировать processing_results как пустой список")

else:

logger.debug(f"processing_results уже существует, содержит {len(st.session_state.processing_results)} результатов")

if 'document_chunks' not in st.session_state:

st.session_state.document_chunks = []

# Интерфейс обработки документов

show_document_processing_tab(provider, api_key, model_name, base_url, chunk_size, chunk_overlap, namespace, domain_expertise, enable_markdown_semantic)

def show_document_processing_tab(provider, api_key, model_name, base_url, chunk_size, chunk_overlap, namespace, domain_expertise, enable_markdown_semantic):

"""Отобразить содержимое вкладки обработки документов"""

st.header("📄 Загрузка документов")

uploaded_files = st.file_uploader(

"Выберите файлы документов",

type=["pdf", "docx", "txt", "md", "markdown", "xlsx", "xls"],

accept_multiple_files=True,

help="Поддерживается массовая загрузка, можно обрабатывать разные наборы документов несколько раз. Поддерживаемые форматы: PDF, документы Word, текстовые файлы, документы Markdown, таблицы Excel"

)

# TODO: Добавить опцию пропуска обработки документов (функция временно отключена)

# skip_document_processing = st.checkbox(

# "🔧 Пропустить обработку документов, перейти непосредственно к проверке отношений",

# value=False,

# help="При выборе этого параметра будет пропущен анализ документов и извлечение объектов, выполнена проверка отношений и оптимизация текущего Schema"

# )

skip_document_processing = False # Временно отключена эта функция

if uploaded_files:

st.success(f"Загружено {len(uploaded_files)} файлов")

for file in uploaded_files:

st.write(f"- {file.name} ({file.size} байт)")

# Отобразить предложение по обработке

if len(uploaded_files) > 5:

st.warning(

f"⚠️ В настоящее время загружено {len(uploaded_files)} файлов, рекомендуется обрабатывать партиями для лучшей производительности. "

"Вы можете сначала обработать некоторые файлы, сохранить Schema, а затем продолжить обработку оставшихся файлов."

)

# Кнопка обработки

st.markdown("---")

# Проверить необходимые условия

can_process = uploaded_files and (provider == "Ollama" or api_key)

can_validate_only = skip_document_processing and 'schema_manager' in st.session_state and st.session_state.schema_manager.entities

# Логика кнопки обработки

if skip_document_processing:

# Режим пропуска обработки документов

if st.button("🔧 Выполнить проверку отношений", type="primary", disabled=not can_validate_only):

if not can_validate_only:

st.error("Пожалуйста, сначала загрузите или создайте Schema перед проверкой отношений")

else:

# Непосредственно выполнить проверку отношений

with st.spinner("Выполняется проверка отношений..."):

try:

validation_result = st.session_state.schema_manager.validate_and_update_relations()

# Проверить полноту результатов возврата

required_keys = ['updated_entities', 'invalid_relations', 'created_entities', 'merged_relations', 'warnings']

missing_keys = [key for key in required_keys if key not in validation_result]

if missing_keys:

error_msg = f"Результат проверки отсутствует необходимые поля: {', '.join(missing_keys)}"

logger.error(error_msg)

st.error(error_msg)

else:

# Отобразить результаты проверки

display_validation_results(validation_result)

st.success("✅ Проверка отношений завершена!")

except Exception as e:

logger.error(f"Ошибка проверки отношений: {str(e)}", exc_info=True)

st.error(f"❌ Ошибка проверки отношений: {str(e)}")

else:

# Режим обработки документов в обычном режиме

if st.button("🚀 Начать обработку документов", type="primary", disabled=not can_process):

if provider == "OpenAI" and not api_key:

st.error("Пожалуйста, предоставьте OpenAI API Key")

elif not uploaded_files:

st.error("Пожалуйста, загрузите как минимум один документ")

else:

process_documents(

uploaded_files, provider.lower(), api_key, model_name, base_url,

chunk_size, chunk_overlap, namespace, domain_expertise, enable_markdown_semantic

)

# Отобразить результаты обработки

if st.session_state.processing_results:

st.header("📊 Результаты обработки")

for i, result in enumerate(st.session_state.processing_results):

with st.expander(f"Документ {i+1}: {result['filename']} - {result['timestamp']}"):

col_r1, col_r2, col_r3 = st.columns(3)

with col_r1:

st.metric("Обработано блоков", result['stats']['chunks_processed'])

with col_r2:

st.metric("Размер файла", f"{result.get('file_size', 'N/A')}")

with col_r3:

st.metric("Время обработки", result['timestamp'])

def process_documents(uploaded_files, provider, api_key, model_name, base_url, chunk_size, chunk_overlap, namespace, domain_expertise="", enable_markdown_semantic=True):

"""Обработать загруженные документы"""

logger.info(f"Начало обработки партии документов, всего {len(uploaded_files)} файлов")

logger.info(f"Параметры конфигурации - Поставщик: {provider}, Модель: {model_name}, Размер блока: {chunk_size}, Перекрытие: {chunk_overlap}")

# Очистить предыдущие данные блоков

st.session_state.document_chunks = []

# Инициализировать компоненты

try:

logger.debug("Инициализировать клиент LLM")

llm_client = LLMClient(

provider=provider,

api_key=api_key,

model_name=model_name,

base_url=base_url if base_url else None,

domain_expertise=domain_expertise

)

# Проверить соединение

logger.debug(f"Проверить соединение {provider}")

if not llm_client.test_connection():

error_msg = f"Невозможно подключиться к сервису {provider}, пожалуйста, проверьте конфигурацию"

logger.error(error_msg)

st.error(error_msg)

return

success_msg = f"✅ Успешно подключено к {provider} ({model_name})"

logger.success(success_msg)

st.success(success_msg)

except Exception as e:

error_msg = f"Ошибка инициализации клиента LLM: {str(e)}"

logger.error(error_msg)

st.error(error_msg)

return

logger.debug("Инициализировать обработчик документов и генератор Schema")

doc_processor = DocumentProcessor(

chunk_size=chunk_size,

chunk_overlap=chunk_overlap,

enable_markdown_semantic=enable_markdown_semantic

)

schema_generator = SchemaGenerator(llm_client)

# Создать специализированный регистратор

chunk_logger = ChunkLogger()

# Убедиться, что выходной каталог существует

os.makedirs("extracted_entities", exist_ok=True)

progress_bar = st.progress(0)

status_text = st.empty()

# Создать контейнер отображения в реальном времени

realtime_container = st.container()

with realtime_container:

st.subheader("🔄 Прогресс обработки в реальном времени")

current_file_text = st.empty()

current_chunk_text = st.empty()

# Область отображения содержимого блока

chunk_expander = st.expander("📄 Содержимое текущего блока", expanded=False)

with chunk_expander:

chunk_content_area = st.empty()

# Область отображения LLM ответа

llm_expander = st.expander("🤖 Содержимое ответа LLM", expanded=False)

with llm_expander:

llm_response_area = st.empty()

for i, uploaded_file in enumerate(uploaded_files):

file_progress = (i + 1) / len(uploaded_files)

logger.info(f"Обработка файла {i+1}/{len(uploaded_files)}: {uploaded_file.name} ({uploaded_file.size} байт)")

status_text.text(f"Обработка: {uploaded_file.name}")

current_file_text.text(f"📁 Текущий файл: {uploaded_file.name} ({i + 1}/{len(uploaded_files)})")

temp_path = None

try:

# Сохранить временный файл

temp_path = f"temp_{uploaded_file.name}"

logger.debug(f"Сохранить временный файл: {temp_path}")

with open(temp_path, "wb") as f:

f.write(uploaded_file.getbuffer())

# Обработать документ

logger.info(f"Начало обработки документа: {uploaded_file.name}")

chunks = doc_processor.process_document(temp_path)

logger.success(f"Обработка документа завершена, создано {len(chunks)} блоков")

# Создать schema

logger.info(f"Начало извлечения Schema объектов из {len(chunks)} блоков")

# Запишите время начала обработки файла

import time

file_start_time = time.time()

# Создать специальный каталог для текущего документа

timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

safe_filename = "".join(c for c in uploaded_file.name if c.isalnum() or c in (' ', '-', '_')).rstrip()

doc_dir = f"extracted_entities/{safe_filename}_{timestamp}"

os.makedirs(doc_dir, exist_ok=True)

# Создать подкаталоги

chunks_dir = os.path.join(doc_dir, "chunks")

schemas_dir = os.path.join(doc_dir, "schemas")

os.makedirs(chunks_dir, exist_ok=True)

os.makedirs(schemas_dir, exist_ok=True)

logger.info(f"Создан каталог для документа {uploaded_file.name}: {doc_dir}")

for chunk_idx, chunk in enumerate(chunks):

chunk_start_time = time.time()

logger.debug(f"Обработка блока {chunk_idx + 1}/{len(chunks)} ({len(chunk)} символов)")

# Обновить отображение состояния при обработке текущего блока

status_text.text(f"Обработка блока {uploaded_file.name} {chunk_idx + 1}/{len(chunks)}...")

current_chunk_text.text(f"📄 Текущий блок: {chunk_idx + 1}/{len(chunks)} (длина: {len(chunk)} символов)")

# Отобразить содержимое блока

try:

chunk_preview = chunk[:500] + "..." if len(chunk) > 500 else chunk

except Exception as e:

logger.error(f"Ошибка при создании chunk_preview: {str(e)}, тип chunk: {type(chunk)}")

chunk_preview = str(chunk)[:500] + "..." if len(str(chunk)) > 500 else str(chunk)

chunk_content_area.text_area(

f"Предпросмотр блока {chunk_idx + 1}",

value=chunk_preview,

height=200,

disabled=True

)

# Запишите в специализированный журнал

chunk_logger.log_chunk_start(uploaded_file.name, chunk_idx, len(chunks))

chunk_logger.log_chunk_content(chunk, chunk_idx)

# Извлечь текст Schema

schema_text = schema_generator.extract_entities_from_chunk(chunk, [])

logger.debug(f"Из блока {chunk_idx + 1} извлечено Schema текст длины: {len(schema_text)} символов")

# Отобразить ответ LLM

try:

llm_preview = schema_text[:500] + "..." if len(schema_text) > 500 else schema_text

except Exception as e:

logger.error(f"Ошибка при создании llm_preview: {str(e)}, тип schema_text: {type(schema_text)}")

llm_preview = str(schema_text)[:500] + "..." if len(str(schema_text)) > 500 else str(schema_text)

llm_response_area.text_area(

f"Предпросмотр ответа LLM блока {chunk_idx + 1}",

value=llm_preview,

height=200,

disabled=True

)

# Запишите ответ LLM в специализированный журнал

chunk_logger.log_llm_response(schema_text, chunk_idx)

# Сохранить содержимое блока в файл

chunk_filename = f"chunk_{chunk_idx + 1:03d}.txt"

chunk_filepath = os.path.join(chunks_dir, chunk_filename)

try:

with open(chunk_filepath, 'w', encoding='utf-8') as f:

f.write(f"Название файла: {uploaded_file.name}\n")

f.write(f"Номер блока: {chunk_idx + 1}/{len(chunks)}\n")

f.write(f"Размер блока: {len(chunk)} символов\n")

f.write(f"Время обработки: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

f.write("=" * 50 + "\n")

f.write(str(chunk)) # Убедиться, что это строка

except Exception as e:

logger.error(f"Ошибка при сохранении файла блока: {str(e)}, тип chunk: {type(chunk)}")

raise

# Сохранить содержимое Schema в файл

schema_filename = f"schema_{chunk_idx + 1:03d}.txt"

schema_filepath = os.path.join(schemas_dir, schema_filename)

try:

with open(schema_filepath, 'w', encoding='utf-8') as f:

f.write(f"Название файла: {uploaded_file.name}\n")

f.write(f"Номер блока: {chunk_idx + 1}/{len(chunks)}\n")

f.write(f"Длина Schema: {len(schema_text)} символов\n")

f.write(f"Время создания: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

f.write("=" * 50 + "\n")

f.write(str(schema_text)) # Убедиться, что это строка

except Exception as e:

logger.error(f"Ошибка при сохранении файла Schema: {str(e)}, тип schema_text: {type(schema_text)}")

raise

logger.debug(f"Сохранен файл блока: {chunk_filepath}")

logger.debug(f"Сохранен файл Schema: {schema_filepath}")

chunk_end_time = time.time()

chunk_processing_time = chunk_end_time - chunk_start_time

chunk_logger.log_chunk_complete(chunk_idx, chunk_processing_time)

# Сохранить информацию о блоке и соответствующий Schema в session state

try:

chunk_info = {

'filename': str(uploaded_file.name),

'chunk_index': int(chunk_idx),

'total_chunks': int(len(chunks)),

'content': str(chunk),

'schema_text': str(schema_text),

'chunk_file': str(chunk_filepath),

'schema_file': str(schema_filepath)

}

st.session_state.document_chunks.append(chunk_info)

except Exception as e:

logger.error(f"Ошибка при создании chunk_info: {str(e)}")

logger.error(f"Тип chunk: {type(chunk)}, тип schema_text: {type(schema_text)}")

raise

# Обновить прогресс

chunk_progress = (chunk_idx + 1) / len(chunks)

overall_progress = (i + chunk_progress) / len(uploaded_files)

progress_bar.progress(overall_progress)

# Запишите время завершения обработки файла

file_end_time = time.time()

file_processing_time = file_end_time - file_start_time

chunk_logger.log_file_complete(uploaded_file.name, len(chunks), file_processing_time)

# Создать итоговый отчет обработки документов

summary_file = os.path.join(doc_dir, "processing_summary.txt")

with open(summary_file, 'w', encoding='utf-8') as f:

f.write(f"Итоговый отчет обработки документов\n")

f.write(f"{'=' * 50}\n")

f.write(f"Исходное имя файла: {uploaded_file.name}\n")

f.write(f"Размер файла: {uploaded_file.size} байт\n")

f.write(f"Время обработки: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

f.write(f"Затраченное время: {file_processing_time:.2f} секунд\n")

f.write(f"Общее количество блоков: {len(chunks)}\n")

f.write(f"Выходной каталог: {doc_dir}\n")

f.write(f"\nСписок файлов блоков:\n")

f.write(f"{'-' * 30}\n")

for idx in range(len(chunks)):

f.write(f"Блок {idx + 1:03d}: chunks/chunk_{idx + 1:03d}.txt\n")

f.write(f"\nСписок файлов Schema:\n")

f.write(f"{'-' * 30}\n")

for idx in range(len(chunks)):

f.write(f"Schema {idx + 1:03d}: schemas/schema_{idx + 1:03d}.txt\n")

logger.info(f"Создан итоговый отчет: {summary_file}")

# Записать результаты обработки

result = {

'filename': uploaded_file.name,

'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),

'output_dir': doc_dir,

'stats': {

'chunks_processed': len(chunks)

}

}

st.session_state.processing_results.append(result)

logger.success(f"Обработка файла {uploaded_file.name} завершена, создана Schema из {len(chunks)} блоков")

# Убедиться, что session state правильно обновлён

logger.debug(f"Текущий processing_results содержит {len(st.session_state.processing_results)} результатов")

# Очистить временный файл

if temp_path and os.path.exists(temp_path):

logger.debug(f"Очистить временный файл: {temp_path}")

_safe_remove_file(temp_path)

except Exception as e:

error_msg = f"Ошибка при обработке документа {uploaded_file.name}: {str(e)}"

logger.error(error_msg, exc_info=True)

st.error(error_msg)

# Очистить возможно существующий временный файл

if temp_path and os.path.exists(temp_path):

logger.debug(f"Очистить временный файл при обработке ошибки: {temp_path}")

_safe_remove_file(temp_path)

# Обновить прогресс

progress_bar.progress((i + 1) / len(uploaded_files))

# Отобразить статистику обработки

total_files = len(uploaded_files)

successful_files = len([r for r in st.session_state.processing_results if 'stats' in r])

failed_files = total_files - successful_files

logger.success(f"Обработка партии документов завершена - Всего: {total_files}, Успешно: {successful_files}, Неудачно: {failed_files}")

if st.session_state.processing_results:

total_chunks = sum(r.get('stats', {}).get('chunks_processed', 0) for r in st.session_state.processing_results)

logger.info(f"Статистика блоков - Всего блоков: {total_chunks}")

progress_bar.progress(1.0)

status_text.text("✅ Все документы успешно обработаны!")

# Отобразить информацию о завершении обработки и местоположение файла журнала

st.success(f"Успешно обработано {len(uploaded_files)} документов")

# Отобразить информацию о сохранении файлов

if st.session_state.processing_results:

st.subheader("📁 Место сохранения файлов")

for result in st.session_state.processing_results:

if 'output_dir' in result:

st.info(f"📄 Файлы блоков и Schema документа **{result['filename']}** сохранены в: `{result['output_dir']}`")

# Отобразить структуру каталога

with st.expander(f"Просмотреть структуру выходного каталога {result['filename']}", expanded=False):

if os.path.exists(result['output_dir']):

st.text(f"{result['output_dir']}/")

st.text(f"├── processing_summary.txt (итоговый отчет обработки)")

st.text(f"├── chunks/ (каталог файлов блоков)")

chunks_count = result.get('stats', {}).get('chunks_processed', 0)

for i in range(chunks_count):

st.text(f"│ ├── chunk_{i+1:03d}.txt")

st.text(f"└── schemas/ (каталог файлов Schema)")

for i in range(chunks_count):

st.text(f" ├── schema_{i+1:03d}.txt")

# Отобразить информацию о файле журнала

log_file_path = chunk_logger.get_log_file_path()

st.info(f"📝 Подробные журналы обработки записаны в: `{log_file_path}`")

# Предоставить опцию загрузки файла журнала

if os.path.exists(log_file_path):

with open(log_file_path, 'r', encoding='utf-8') as f:

log_content = f.read()

st.download_button(

label="📥 Загрузить журнал обработки",

data=log_content,

file_name=f"chunk_processing_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log",

mime="text/plain"

)

# Создать и предоставить опцию загрузки zip-файла - всегда отображать область загрузки

st.subheader("📦 Упакованная загрузка")

if st.session_state.processing_results:

logger.debug(f"Подготовка к отображению области загрузки, processing_results содержит {len(st.session_state.processing_results)} результатов")

# Собрать все выходные каталоги

output_dirs = []

for result in st.session_state.processing_results:

if 'output_dir' in result:

if os.path.exists(result['output_dir']):

output_dirs.append(result['output_dir'])

logger.debug(f"Добавить выходной каталог: {result['output_dir']}")

else:

logger.warning(f"Выходной каталог не существует: {result['output_dir']}")

else:

logger.warning(f"Результат обработки отсутствует output_dir: {result}")

logger.debug(f"Собрано {len(output_dirs)} валидных выходных каталогов")

if output_dirs:

# Создать имя zip-файла

timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

zip_filename = f"extracted_entities_{timestamp}.zip"

try:

# Отобразить прогресс упаковки

with st.spinner("Упаковка файлов..."):

zip_path = create_zip_archive(output_dirs, zip_filename)

# Чтение содержимого zip-файла для загрузки

with open(zip_path, 'rb') as f:

zip_data = f.read()

# Предоставить опцию загрузки отдельных текстовых файлов

st.subheader("📄 Загрузка отдельных текстовых файлов")

# Создать объединённый текст всех блоков

all_chunks_text = collect_all_chunks_text(output_dirs)

if all_chunks_text.strip():

st.download_button(

label="📥 Загрузить все текст блоков",

data=all_chunks_text,

file_name=f"Все_текст_блоков_{timestamp}.txt",

mime="text/plain",

help="Содержит содержимое всех блоков всех документов, расположенные по документам и в порядке блоков"

)

# Создать объединённый текст всех schema

all_schemas_text = collect_all_schemas_text(output_dirs)

if all_schemas_text.strip():

st.download_button(

label="📥 Загрузить все текст Schema",

data=all_schemas_text,

file_name=f"Все_текст_Schema_{timestamp}.txt",

mime="text/plain",

help="Содержит определения Schema всех документов, расположенные по документам и в порядке блоков"

)

st.markdown("---")

# Предоставить опцию загрузки полного сжатого пакета

st.subheader("📦 Загрузка полного сжатого пакета")

st.success(f"✅ Упаковка завершена! Размер файла: {len(zip_data) / 1024 / 1024:.2f} МБ")

st.download_button(

label="📥 Загрузить полный сжатый пакет",

data=zip_data,

file_name=zip_filename,

mime="application/zip",

help="Содержит файлы блоков всех документов, определения Schema, а также объединённые текст блоков и текст Schema"

)

# Отобразить предпросмотр содержимого zip-файла

with st.expander("📋 Предпросмотр содержимого сжатого пакета", expanded=False):

st.text("Сжатый пакет содержит следующие файлы:")

# Отобразить объединённые текстовые файлы

st.text("📄 Все_текст_блоков.txt (объединённое содержимое блоков всех документов)")

st.text("📄 Все_текст_Schema.txt (объединённые определения Schema всех документов)")

st.text("")

# Отобразить итоговый отчет

for output_dir in output_dirs:

doc_name = os.path.basename(output_dir)

st.text(f"📄 {doc_name}_processing_summary.txt (итоговый отчет обработки)")

st.text("")

# Отобразить каталог chunks

st.text("📁 chunks/")

for output_dir in output_dirs:

doc_name = os.path.basename(output_dir)

chunks_dir = os.path.join(output_dir, 'chunks')

if os.path.exists(chunks_dir):

chunk_files = [f for f in os.listdir(chunks_dir) if f.endswith('.txt')]

for chunk_file in sorted(chunk_files):

st.text(f" 📄 {doc_name}_{chunk_file}")

st.text("")

# Отобразить каталог schemas

st.text("📁 schemas/")

for output_dir in output_dirs:

doc_name = os.path.basename(output_dir)

schemas_dir = os.path.join(output_dir, 'schemas')

if os.path.exists(schemas_dir):

schema_files = [f for f in os.listdir(schemas_dir) if f.endswith('.txt')]

for schema_file in sorted(schema_files):

st.text(f" 📄 {doc_name}_{schema_file}")

# Очистить временный zip-файл (опционально, можно также сохранить для последующего использования)

# os.remove(zip_path)

except Exception as e:

st.error(f"Ошибка при упаковке файлов: {str(e)}")

logger.error(f"Ошибка при создании zip-файла: {str(e)}", exc_info=True)

else:

st.warning("⚠️ Не найдены валидные выходные каталоги, невозможно создать пакет загрузки. Пожалуйста, проверьте, корректно ли обработаны файлы.")

logger.warning("Отсутствуют валидные выходные каталоги для создания пакета загрузки")

else:

st.info("📝 Пожалуйста, сначала загрузите и обработайте документы, затем вы сможете загрузить результаты обработки здесь.")

logger.debug("processing_results пуст, отображается подсказка")

def display_validation_results(validation_result):

"""Отобразить результаты проверки отношений"""

if validation_result.get('updated_entities'):

logger.info(f"Обновлены relations для {len(validation_result['updated_entities'])} объектов")

st.success(f"✅ Успешно обновлены ссылки отношений для {len(validation_result['updated_entities'])} объектов")

# Отобразить детали обновления

with st.expander("Просмотреть детали обновления отношений"):

for update in validation_result['updated_entities']:

st.write(f"**{update['entity']}** - {update['relation']}: {update['old_target']} → {update['new_target']}")

if validation_result.get('created_entities'):

logger.info(f"Автоматически создано {len(validation_result['created_entities'])} отсутствующих объектов")

st.success(f"🆕 Автоматически созданы {len(validation_result['created_entities'])} отсутствующих объектов")

# Отобразить детали создания

with st.expander("Просмотреть детали автоматически созданных объектов"):

for created in validation_result['created_entities']:

st.write(f"**{created['entity']}** - {created['reason']}")

if validation_result.get('merged_relations'):

logger.info(f"Объединены {len(validation_result['merged_relations'])} групп дублирующихся отношений")

st.success(f"🔗 Объединены {len(validation_result['merged_relations'])} групп дублирующихся отношений")

# Отобразить детали объединения

with st.expander("Просмотреть детали объединения отношений"):

for merged in validation_result['merged_relations']:

st.write(f"**{merged['entity']}** → **{merged['target']}**:")

st.write(f" Основное отношение: {merged['primary_relation']}")

st.write(f" Объединённые отношения: {', '.join(merged['merged_relations'])}")

st.write(f" Все названия: {', '.join(merged['all_names'])}")

if validation_result.get('invalid_relations'):

logger.warning(f"Обнаружены {len(validation_result['invalid_relations'])} недействительных ссылок отношений")

st.warning(f"⚠️ Обнаружены {len(validation_result['invalid_relations'])} недействительных ссылок отношений")

# Отобразить детали недействительных отношений

with st.expander("Просмотреть детали недействительных отношений"):

for invalid in validation_result['invalid_relations']:

st.write(f"**{invalid['entity']}** - {invalid['relation']}: {invalid['target']} ({invalid['reason']})")

if (not validation_result.get('updated_entities') and

not validation_result.get('created_entities') and

not validation_result.get('merged_relations') and

not validation_result.get('invalid_relations')):

st.info("✅ Все ссылки отношений действительны, обновление не требуется")

if __name__ == "__main__":

main()
