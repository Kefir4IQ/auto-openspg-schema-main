import openai

import requests

from typing import List, Dict, Any, Optional, Union

import json

import time

import re

from abc import ABC, abstractmethod

from .logger import logger

class BaseLLMClient(ABC):

"""Базовый класс клиента LLM"""

@abstractmethod

def chat_completion(self, messages: List[Dict[str, str]], **kwargs) -> str:

"""Интерфейс завершения чата"""

pass

@abstractmethod

def test_connection(self) -> bool:

"""Тестировать соединение"""

pass

class OpenAIClient(BaseLLMClient):

"""Клиент OpenAI"""

def __init__(self, api_key: str, model_name: str = "gpt-4", base_url: Optional[str] = None):

self.client = openai.OpenAI(api_key=api_key, base_url=base_url)

self.model_name = model_name

self.max_retries = 3

self.retry_delay = 1

def chat_completion(self, messages: List[Dict[str, str]], **kwargs) -> str:

"""Завершение чата OpenAI"""

# Записать полный запрос

logger.info(f"Начало вызова API OpenAI - Модель: {self.model_name}")

logger.debug(f"Параметры запроса: temperature={kwargs.get('temperature', 0.1)}, max_tokens={kwargs.get('max_tokens', 4000)}")

# Записать полное содержимое сообщения

for i, message in enumerate(messages):

role = message.get('role', 'unknown')

content = message.get('content', '')

logger.info(f"Сообщение {i+1} [{role}]: {content[:200]}{'...' if len(content) > 200 else ''}")

if len(content) > 200:

logger.debug(f"Полное содержимое сообщения {i+1}: {content}")

for attempt in range(self.max_retries):

try:

logger.debug(f"Отправка запроса в OpenAI (попытка {attempt + 1}/{self.max_retries})")

response = self.client.chat.completions.create(

model=self.model_name,

messages=messages,

temperature=kwargs.get('temperature', 0.1),

max_tokens=kwargs.get('max_tokens', 4000)

)

result = response.choices[0].message.content.strip()

logger.success(f"Вызов API OpenAI успешно выполнен, возвращено {len(result)} символов")

logger.info(f"Содержимое ответа: {result[:200]}{'...' if len(result) > 200 else ''}")

if len(result) > 200:

logger.debug(f"Полный ответ: {result}")

return result

except Exception as e:

error_msg = f"Ошибка вызова OpenAI (попытка {attempt + 1}/{self.max_retries}): {str(e)}"

logger.warning(error_msg)

if attempt < self.max_retries - 1:

sleep_time = self.retry_delay * (attempt + 1)

logger.debug(f"Ожидание {sleep_time} сек перед повтором")

time.sleep(sleep_time)

else:

logger.error(f"Окончательная ошибка вызова API OpenAI: {str(e)}")

raise e

def test_connection(self) -> bool:

"""Тестировать соединение OpenAI"""

try:

response = self.client.chat.completions.create(

model=self.model_name,

messages=[{"role": "user", "content": "Hello"}],

max_tokens=10

)

return True

except Exception:

return False

class OllamaClient(BaseLLMClient):

"""Клиент Ollama"""

def __init__(self, base_url: str = "http://localhost:11434", model_name: str = "llama2"):

self.base_url = base_url.rstrip('/')

self.model_name = model_name

self.max_retries = 3

self.retry_delay = 1

def chat_completion(self, messages: List[Dict[str, str]], **kwargs) -> str:

"""Завершение чата Ollama"""

# Записать полный запрос

logger.info(f"Начало вызова API Ollama - Модель: {self.model_name}")

logger.debug(f"Параметры запроса: temperature={kwargs.get('temperature', 0.1)}, max_tokens={kwargs.get('max_tokens', 4000)}")

# Записать исходные сообщения

for i, message in enumerate(messages):

role = message.get('role', 'unknown')

content = message.get('content', '')

logger.info(f"Сообщение {i+1} [{role}]: {content[:200]}{'...' if len(content) > 200 else ''}")

if len(content) > 200:

logger.debug(f"Полное содержимое сообщения {i+1}: {content}")

# Преобразовать формат сообщения в формат Ollama

prompt = self._convert_messages_to_prompt(messages)

logger.debug(f"Преобразованный запрос: {prompt[:300]}{'...' if len(prompt) > 300 else ''}")

if len(prompt) > 300:

logger.debug(f"Полный запрос: {prompt}")

for attempt in range(self.max_retries):

try:

logger.debug(f"Отправка запроса в Ollama (попытка {attempt + 1}/{self.max_retries})")

response = requests.post(

f"{self.base_url}/api/generate",

json={

"model": self.model_name,

"prompt": prompt,

"stream": False,

"options": {

"temperature": kwargs.get('temperature', 0.1),

"num_predict": kwargs.get('max_tokens', 4000)

}

},

timeout=300

)

response.raise_for_status()

result = response.json()

response_text = result.get('response', '').strip()

logger.success(f"Вызов API Ollama успешно выполнен, возвращено {len(response_text)} символов")

logger.info(f"Содержимое ответа: {response_text[:200]}{'...' if len(response_text) > 200 else ''}")

if len(response_text) > 200:

logger.debug(f"Полный ответ: {response_text}")

return response_text

except Exception as e:

error_msg = f"Ошибка вызова Ollama (попытка {attempt + 1}/{self.max_retries}): {str(e)}"

logger.warning(error_msg)

if attempt < self.max_retries - 1:

sleep_time = self.retry_delay * (attempt + 1)

logger.debug(f"Ожидание {sleep_time} сек перед повтором")

time.sleep(sleep_time)

else:

raise e

def _convert_messages_to_prompt(self, messages: List[Dict[str, str]]) -> str:

"""Преобразовать список сообщений в формат запроса Ollama"""

prompt_parts = []

for message in messages:

role = message.get('role', 'user')

content = message.get('content', '')

if role == 'system':

prompt_parts.append(f"System: {content}")

elif role == 'user':

prompt_parts.append(f"Human: {content}")

elif role == 'assistant':

prompt_parts.append(f"Assistant: {content}")

prompt_parts.append("Assistant:")

return "\n\n".join(prompt_parts)

def test_connection(self) -> bool:

"""Тестировать соединение Ollama"""

try:

response = requests.get(f"{self.base_url}/api/tags", timeout=10)

return response.status_code == 200

except Exception:

return False

class LLMClient:

"""Унифицированный интерфейс клиента LLM"""

def __init__(self,

provider: str = "openai",

api_key: Optional[str] = None,

model_name: str = "gpt-4",

base_url: Optional[str] = None,

domain_expertise: str = ""):

"""

Инициализировать клиент LLM

Args:

provider: поставщик LLM ('openai' или 'ollama')

api_key: ключ API (требуется для OpenAI)

model_name: название модели

base_url: базовый URL (опционально)

domain_expertise: область профессиональной экспертизы (опционально, для повышения способности распознавания Schema в области)

"""

self.provider = provider.lower()

self.domain_expertise = domain_expertise.strip() if domain_expertise else ""

if self.provider == "openai":

if not api_key:

raise ValueError("OpenAI требует предоставления ключа API")

self.client = OpenAIClient(api_key, model_name, base_url)

elif self.provider == "ollama":

ollama_url = base_url or "http://localhost:11434"

self.client = OllamaClient(ollama_url, model_name)

else:

raise ValueError(f"Неподдерживаемый поставщик LLM: {provider}")

self.model_name = model_name

def extract_entities_from_text(self, text: str, known_entities: Optional[List[str]] = None, is_excel_data: bool = False) -> str:

"""Извлечь информацию об объектах из текста, вернуть исходный текст формата Schema

Args:

text: текст для анализа

known_entities: список английских названий известных объектов, используется для уменьшения дублирования

Returns:

str: исходный текст формата OpenSPG Schema

"""

try:

logger.info(f"Начало извлечения объектов, длина текста: {len(text)} символов")

logger.debug(f"тип text: {type(text)}, тип known_entities: {type(known_entities)}")

# Убедиться, что text является строкой

if not isinstance(text, str):

logger.warning(f"text не является строкой, выполняется преобразование: {type(text)}")

text = str(text)

# Убедиться, что known_entities имеет правильный тип

if known_entities is not None and not isinstance(known_entities, list):

logger.warning(f"known_entities не является списком, выполняется преобразование: {type(known_entities)}")

known_entities = list(known_entities) if known_entities else []

if known_entities:

logger.info(f"Количество известных объектов: {len(known_entities)}")

logger.debug(f"Список известных объектов: {', '.join(str(e) for e in known_entities[:10])}{'...' if len(known_entities) > 10 else ''}")

logger.debug(f"Входной текст: {text[:300]}{'...' if len(text) > 300 else ''}")

messages = self._create_entity_extraction_messages(text, known_entities, is_excel_data)

logger.debug(f"Построено {len(messages)} сообщений для извлечения объектов")

logger.debug("Вызов LLM для извлечения объектов")

response = self.client.chat_completion(messages)

logger.debug(f"LLM вернул ответ: {response[:200]}{'...' if len(response) > 200 else ''}")

logger.success(f"Извлечение объектов завершено, длина возвращаемого текста Schema: {len(response)} символов")

return response.strip()

except Exception as e:

error_msg = f"Ошибка извлечения объектов: {str(e)}"

logger.error(error_msg, exc_info=True)

logger.error(f"Информация отладки - тип text: {type(text)}, тип known_entities: {type(known_entities)}")

return ""

def suggest_entity_deletions(self, existing_entities: List[Dict], document_chunks: List[str]) -> List[Dict[str, str]]:

"""Предложить удаляемые объекты на основе содержимого документа"""

if not existing_entities:

return []

# Построить сводку существующих объектов

entity_summary = "\n".join([

f"- {entity['name']}: {entity.get('description', 'нет описания')}"

for entity in existing_entities

])

# Построить сводку содержимого документа

content_summary = "\n".join(document_chunks[:5]) # Использовать только первые 5 блоков в качестве примера

messages = [

{

"role": "system",

"content": "Вы профессиональный эксперт в построении графов знаний, хорошо разбираетесь в анализе релевантности и важности объектов."

},

{

"role": "user",

"content": f"""

Вы эксперт в графе знаний. Пожалуйста, проанализируйте следующий список существующих объектов и, основываясь на предоставленном содержимом документа, предложите, какие объекты больше не актуальны или должны быть удалены.

Список существующих объектов:

{entity_summary}

Пример содержимого документа:

{content_summary}

Пожалуйста, вернитесь в формате JSON с предложенными для удаления объектами в следующем формате:

{{

"entity": "название объекта",

"reason": "причина удаления"

}}

Предлагайте только явно нерелевантные или повторяющиеся объекты. Если нет объектов, рекомендуемых для удаления, вернитесь пустым массивом [].

"""

}

]

try:

response = self.client.chat_completion(messages)

suggestions = json.loads(response)

return suggestions if isinstance(suggestions, list) else []

except Exception as e:

print(f"Ошибка генерирования предложения по удалению: {str(e)}")

return []

def _create_entity_extraction_messages(self, text: str, known_entities: Optional[List[str]] = None, is_excel_data: bool = False) -> List[Dict[str, str]]:

"""Создать список сообщений для извлечения объектов

Args:

text: текст для анализа

known_entities: список английских названий известных объектов

"""

# Сгенерировать определение роли на основе области профессиональной экспертизы

if self.domain_expertise:

system_content = f"Вы профессиональный эксперт в построении графа знаний OpenSPG, особенно специализирующийся на анализе технической документации в области {self.domain_expertise}. Вы глубоко понимаете профессиональную терминологию, концепции, технологические процессы, компоненты оборудования в области {self.domain_expertise} и можете точно создавать определения Schema, соответствующие синтаксису OpenSPG."

else:

system_content = "Вы профессиональный эксперт в построении графа знаний OpenSPG, хорошо разбираетесь в извлечении структурированной информации из технической документации и создании определений Schema, соответствующих синтаксису OpenSPG."

# Добавить конкретные инструкции для данных Excel

excel_instructions = ""

excel_requirements = "6. Убедиться, что извлеченные объекты имеют четкую семантику и практическое значение"

if is_excel_data:

excel_instructions = """Особое внимание - если документ содержит данные из таблицы Excel:

1. Имя файла обычно содержит информацию об имени таблицы, имя таблицы следует считать типом объекта, заголовки строк или столбцов таблицы представляют атрибуты объектов или измерения классификации

2. Данные строк в таблице содержат экземпляры объектов и значения атрибутов

3. Столбцы с числовыми значениями в таблице могут соответствовать атрибутам типов Integer или Float

"""

excel_requirements = """6. Для табличных данных особое внимание уделите полноте объектов и точности атрибутов

7. Убедиться, что извлеченные объекты способны полностью описать деловые концепции и структуру данных в таблице"""

return [

{

"role": "system",

"content": system_content

},

{

"role": "user",

"content": f"""

Вы профессиональный эксперт в построении графа знаний OpenSPG{f', особенно специализирующийся в области {self.domain_expertise}' if self.domain_expertise else ''}. Пожалуйста, извлеките информацию об объектах из следующего текста документа и вернитесь непосредственно в формате OpenSPG Schema.

{self._format_known_entities_section(known_entities)}

Текст документа:

{str(text)}

Примечание к формату возврата:

Shotcrete(喷射混凝土): EntityType

properties:

strengthGrade(强度等级): Text

applicationMethod(施作方法): Text

relations:

supports(支撑): WaterproofBoard

usedInInitialSupport(用于初期支护): InitialSupport

appliedTo(应用于): TunnelSection

{excel_instructions}

Требования:

1. Непосредственно возвращайте формат OpenSPG Schema без оборачивания JSON

2. Имя объекта используйте английский PascalCase, китайское имя указывайте в скобках

3. Имя атрибута используйте camelCase, тип - Text/Integer/Float

4. Отношение указывайте на другие типы объектов

5. Извлекайте только основные, значимые объекты

{excel_requirements}

"""

}

]

def _format_known_entities_section(self, known_entities: Optional[List[str]]) -> str:

"""Форматировать информацию об известных объектах в запрос"""

if not known_entities:

return ""

display_entities = known_entities

entities_text = "## Информация об известных объектах\n\n"

entities_text += "При извлечении новых объектов, пожалуйста, обратитесь к следующему списку известных объектов. Если концепция, упомянутая в документе, совпадает с этими известными объектами или связана с ними, пожалуйста, приоритетно используйте известные объекты, избегайте создания дублирующихся объектов:\n\n"

# Отсортировать по алфавиту для удобства поиска

sorted_entities = sorted(display_entities)

# Отображать группами, несколько объектов на строку

entities_per_line = 5

try:

for i in range(0, len(sorted_entities), entities_per_line):

line_entities = sorted_entities[i:i + entities_per_line]

entities_text += "- " + ", ".join(str(entity) for entity in line_entities) + "\n"

except Exception as e:

logger.error(f"Ошибка при форматировании известных объектов: {e}, тип sorted_entities: {type(sorted_entities)}")

# Обработка деградации: просто перечислить все объекты

for entity in sorted_entities:

entities_text += f"- {str(entity)}\n"

entities_text += "\n**Важное примечание:**\n"

entities_text += "1. Если концепция в документе совпадает с указанным выше известным объектом, не нужно снова его идентифицировать\n"

entities_text += "2. Если концепция в документе связана с известным объектом, но не полностью совпадает, пожалуйста, создайте новый объект и обратитесь к связанному известному объекту через отношение\n"

entities_text += "3. Только создавайте новый объект, если концепция в документе действительно является совершенно новой и не связана ни с каким известным объектом\n"

return entities_text

def _parse_entity_response(self, response: str) -> List[Dict[str, Any]]:

"""Разобрать информацию об объекте, возвращаемую LLM"""

try:

# Очистить маркеры кода markdown

cleaned_response = response.strip()

if cleaned_response.startswith('```json'):

cleaned_response = cleaned_response[7:] # Удалить ```json

if cleaned_response.startswith('```'):

cleaned_response = cleaned_response[3:] # Удалить ```

if cleaned_response.endswith('```'):

cleaned_response = cleaned_response[:-3] # Удалить конечный ```

cleaned_response = cleaned_response.strip()

# Попытка прямого разбора JSON

logger.info(f"Начало разбора содержимого JSON: {cleaned_response}")

try:

entities = json.loads(cleaned_response)

logger.info(f"Разбор JSON успешен, количество объектов: {len(entities) if isinstance(entities, list) else 1}")

except json.JSONDecodeError as json_error:

logger.error(f"Ошибка разбора JSON: {str(json_error)}")

logger.error(f"Содержимое JSON с ошибкой: {cleaned_response}")

raise json.JSONDecodeError(f"Невозможно разобрать возвращаемый JSON формат LLM: {str(json_error)}", cleaned_response, json_error.pos)

# Обработка различных форматов JSON

if isinstance(entities, dict):

# Проверить, является ли это словарем с несколькими объектами (ключ - имя объекта, значение - информация об объекте)

if all(isinstance(v, dict) and ('chinese_name' in v or 'entity_type' in v) for v in entities.values()):

# Преобразовать каждый объект в словаре в список и установить английское имя в качестве ключа

entity_list = []

for entity_key, entity_value in entities.items():

entity_value['name'] = entity_key # Установить английское имя в качестве ключа JSON

if 'english_name' not in entity_value:

entity_value['english_name'] = entity_key # Если нет english_name, использовать ключ в качестве английского имени

entity_list.append(entity_value)

entities = entity_list

logger.info(f"Обнаружен формат словаря объектов, преобразовано в список, содержит {len(entities)} объектов")

else:

# Одиночный объект, преобразовать в список

entities = [entities]

elif not isinstance(entities, list):

return []

# Валидация и стандартизация формата объектов

standardized_entities = []

for entity in entities:

if isinstance(entity, dict):

# Получить английское и китайское названия

english_name = entity.get('english_name', '').strip()

chinese_name = entity.get('chinese_name', '').strip()

# Если есть english_name, используйте english_name в качестве имени приоритета

# В противном случае используйте исходное поле name

if english_name:

entity_name = english_name

else:

entity_name = entity.get('name', '').strip()

# Должно быть имя объекта для продолжения обработки

if not entity_name:

continue

# Валидация правил именования

if not self._validate_entity_naming(entity_name, english_name):

continue

standardized_entity = {

'name': entity_name,

'english_name': english_name,

'chinese_name': chinese_name,

'description': entity.get('description', '').strip(),

'category': entity.get('category', 'Others').strip(),

'properties': entity.get('properties', {})

}

# Добавить информацию entity_type (если есть)

if 'entity_type' in entity:

standardized_entity['entity_type'] = entity['entity_type']

# Добавить информацию об отношениях (если есть)

if 'relations' in entity:

standardized_entity['relations'] = entity['relations']

# Добавить только валидные объекты

if standardized_entity['name']:

standardized_entities.append(standardized_entity)

# Обработать target объекты в отношениях, убедиться, что все упомянутые объекты существуют

all_entities = self._ensure_target_entities_exist(standardized_entities)

# Обработка дедупликации: убедиться, что нет объектов с повторяющимися именами

unique_entities = []

seen_names = set()

for entity in all_entities:

entity_name = entity['name']

if entity_name not in seen_names:

unique_entities.append(entity)

seen_names.add(entity_name)

else:

logger.warning(f"Обнаружено повторяющееся имя объекта '{entity_name}', пропуск дублирования")

return unique_entities

except json.JSONDecodeError:

# Если разбор JSON не удался, попытаться извлечь из текста

return self._extract_entities_from_text_fallback(response)

def _ensure_target_entities_exist(self, entities: List[Dict[str, Any]]) -> List[Dict[str, Any]]:

"""Убедиться, что все target объекты в отношениях существуют, если нет, то создать новые"""

# Собрать имена всех существующих объектов

existing_entity_names = {entity['name'] for entity in entities}

# Собрать target объекты, которые нужно создать

missing_entities = []

for entity in entities:

relations = entity.get('relations', {})

if not relations:

continue

for relation_key, relation_def in relations.items():

if isinstance(relation_def, dict):

target = relation_def.get('target', '').strip()

target_chinese_name = relation_def.get('target_chinese_name', '').strip()

# Проверить, существует ли target объект

if target and target not in existing_entity_names:

# Проверить, не в списке ли создаваемых объектов

if not any(missing_entity['name'] == target for missing_entity in missing_entities):

# Создать новый target объект

new_entity = {

'name': target,

'english_name': target,

'chinese_name': target_chinese_name or target,

'description': f"Автоматически создан объект, упомянутый в отношении",

'category': 'Others',

'properties': {},

'entity_type': 'EntityType' # По умолчанию EntityType

}

missing_entities.append(new_entity)

existing_entity_names.add(target)

logger.info(f"Автоматически создан target объект: {target} ({target_chinese_name or target})")

# Вернуть исходные объекты плюс новые созданные target объекты

return entities + missing_entities

def _validate_entity_naming(self, entity_name: str, english_name: str) -> bool:

"""Улучшенное правило валидации именования объектов, специально решает проблему неправильного распознавания полей атрибутов как объектов"""

# 1. Проверить, является ли это полем атрибута (наиболее строгая фильтрация)

property_field_patterns = [

r'^name\s*\([^)]*\)$', # name(名称)

r'^desc\s*\([^)]*\)$', # desc(描述)

r'^description\s*\([^)]*\)$', # description(描述)

r'^english_name\s*\([^)]*\)$', # english_name(英文名称)

r'^type\s*\([^)]*\)$', # type(类型)

r'^constraint\s*\([^)]*\)$', # constraint(约束)

r'^target\s*\([^)]*\)$', # target(目标)

r'^.*\s*\([^)]*\)$' # любой формат с скобками

]

for pattern in property_field_patterns:

if re.match(pattern, entity_name.strip(), re.IGNORECASE):

logger.warning(f"Фильтр поля атрибута: {entity_name}")

return False

# 2. Проверить, является ли это полем отношения

relation_field_patterns = [

r'^.*By\s*\([^)]*\)$', # triggeredBy(由...引发)

r'^.*To\s*\([^)]*\)$', # appliedTo(应用于)

r'^.*In\s*\([^)]*\)$', # usedIn(使用于)

r'^.*With\s*\([^)]*\)$', # coordinatedWith(与...协调)

r'^includes.*\s*\([^)]*\)$', # includesStep(包含步骤)

r'^uses.*\s*\([^)]*\)$', # usesMaterial(使用材料)

r'^has.*\s*\([^)]*\)$', # hasResponseMeasure(具有应急处置措施)

r'^follows.*\s*\([^)]*\)$', # followsPrinciple(遵循原则)

r'^comprises.*\s*\([^)]*\)$' # comprisesElement(包含要素)

]

for pattern in relation_field_patterns:

if re.match(pattern, entity_name.strip(), re.IGNORECASE):

logger.warning(f"Фильтр поля отношения: {entity_name}")

return False

# 3. Проверить, является ли это явно не-объект концепцией

non_entity_patterns = [

r'^[a-zA-Z]+\s*\([^)]*\)$', # English word + brackets format

r'^\\w{1,10}\s*\([^)]*\)$', # Short word + brackets format

]

for pattern in non_entity_patterns:

if re.match(pattern, entity_name.strip(), re.IGNORECASE):

logger.warning(f"Фильтр не-объект концепции: {entity_name}")

return False

# 4. Проверить, содержит ли китайское имя пробелы или специальные символы

if ' ' in entity_name or re.search(r'[^\w\u4e00-\u9fff\-]', entity_name):

logger.warning(f"Имя объекта содержит недопустимые символы: {entity_name}")

return False

# 5. Проверить формат английского имени

if english_name:

if not re.match(r'^[A-Z][a-zA-Z0-9]*$', english_name):

logger.warning(f"Ошибка формата английского имени: {english_name}")

return False

if len(english_name) > 50:

logger.warning(f"Английское имя слишком длинное: {english_name}")

return False

# 6. Проверить известные ошибочные отображения

known_error_mappings = {

"文明施工管理目标": "ReflectiveVest",

"隧道火灾": "WeakBlasting",

"name(名称)": "FrequentMonitoring",

"desc(描述)": "StrongSupport",

"name名称": "Name",

"desc描述": "Description"

}

if entity_name in known_error_mappings and english_name == known_error_mappings[entity_name]:

logger.warning(f"Фильтр известного ошибочного отображения: {entity_name} -> {english_name}")

return False

# 7. Проверить длину имени объекта (слишком короткое или слишком длинное)

if len(entity_name.strip()) < 2:

logger.warning(f"Имя объекта слишком короткое: {entity_name}")

return False

if len(entity_name.strip()) > 30:

logger.warning(f"Имя объекта слишком длинное: {entity_name}")

return False

# Проверить согласованность имени объекта и английского имени

# Если китайское имя является профессиональным термином, английское имя должно быть связано

inconsistent_mappings = [

('文明施工管理目标', 'ReflectiveVest'),

('施工告示牌', 'DustMask'),

('混凝土', 'SafetyHelmet'),

('钢筋', 'SafetyGloves'),

('隧道火灾', 'WeakBlasting'), # Новое: туннельный пожар не должен отображаться как слабый взрыв

('name(名称)', 'FrequentMonitoring'), # Новое: ошибочное отображение поля атрибута

('desc(描述)', 'StrongSupport') # Новое: ошибочное отображение поля атрибута

]

for chinese, english in inconsistent_mappings:

if entity_name == chinese and english_name == english:

self.logger.warning(f"Обнаружено явное ошибочное отображение объекта: '{entity_name}' -> '{english_name}', пропуск")

return False

return True

def _clean_entity_name(self, name: str) -> str:

"""Очистить имя объекта, удалить специальные символы"""

import re

if not name:

return ''

# Многократная очистка, убедиться в полном удалении специальных символов

cleaned = name.strip()

# Удалить кавычки в начале и конце, запятые, точки и т. д. (многократная очистка, убедиться в полном удалении)

for _ in range(3): # Многократная очистка, убедиться в полном удалении

cleaned = cleaned.strip('"\\',，。；：！？()（）[]【】{}')

cleaned = re.sub(r'^["\\\',，。；：！？()（）\[\]【】{}]+', '', cleaned)

cleaned = re.sub(r'["\\\',，。；：！？()（）\[\]【】{}]+$', '', cleaned)

if not re.search(r'["\\\',，。；：！？()（）\[\]【】{}]', cleaned):

break # Если нет специальных символов, выйти из цикла

# Удалить промежуточные специальные знаки пунктуации (сохранить китайские символы, английские символы, цифры, подчеркивание, дефис)

cleaned = re.sub(r'[^\w\u4e00-\u9fff\-]', '', cleaned)

# Удалить лишние пробелы и дефисы

cleaned = re.sub(r'\s+', '', cleaned)

cleaned = re.sub(r'-+', '-', cleaned).strip('-')

# Если очистка привела к пустоте, попытаться извлечь валидные символы

if not cleaned:

# Извлечь китайские символы

chinese_chars = re.findall(r'[\u4e00-\u9fff]', name)

if chinese_chars:

cleaned = ''.join(chinese_chars)

else:

# Извлечь английские символы и цифры

english_chars = re.findall(r'[a-zA-Z0-9]', name)

if english_chars:

cleaned = ''.join(english_chars)

else:

cleaned = 'Entity'

return cleaned.strip()

def _extract_entities_from_text_fallback(self, text: str) -> List[Dict[str, Any]]:

"""Резервный способ извлечения объектов из текста"""

import re

entities = []

# Попытка исправить формат JSON

try:

# Удалить символы, не являющиеся JSON, в начале

text = text.strip()

if text.startswith('},'):

text = text[2:].strip()

if text.startswith('{'):

text = '[' + text + ']'

elif not text.startswith('['):

# Найти первое вхождение {

start_pos = text.find('{')

if start_pos != -1:

text = '[' + text[start_pos:] + ']'

# Попытка разбора исправленного JSON

entities = json.loads(text)

if isinstance(entities, list):

# Стандартизировать формат объектов

standardized_entities = []

for entity in entities:

if isinstance(entity, dict) and 'name' in entity:

entity_name = entity.get('name', '').strip()

english_name = entity.get('english_name', '').strip()

standardized_entity = {

'name': entity_name,

'english_name': english_name,

'description': entity.get('description', '').strip(),

'category': entity.get('category', 'Others').strip(),

'properties': entity.get('properties', {})

}

if 'relations' in entity:

standardized_entity['relations'] = entity['relations']

if standardized_entity['name']:

standardized_entities.append(standardized_entity)

return standardized_entities

except:

pass

# Если исправление JSON не удается, использовать регулярные выражения для извлечения

name_pattern = r'"name"\s*:\s*"([^"]+)"'

english_name_pattern = r'"english_name"\s*:\s*"([^"]+)"'

description_pattern = r'"description"\s*:\s*"([^"]+)"'

names = re.findall(name_pattern, text)

english_names = re.findall(english_name_pattern, text)

descriptions = re.findall(description_pattern, text)

# Объединить извлеченную информацию

for i, name in enumerate(names):

entity = {

'name': name.strip(),

'english_name': english_names[i] if i < len(english_names) else '',

'description': descriptions[i] if i < len(descriptions) else '',

'category': 'Others',

'properties': {}

}

if entity['name']:

entities.append(entity)

return entities

def test_connection(self) -> bool:

"""Тестировать соединение LLM"""

return self.client.test_connection()

def get_provider_info(self) -> Dict[str, str]:

"""Получить информацию о поставщике"""

return {

'provider': self.provider,

'model': self.model_name,

'client_type': type(self.client).__name__

}

@classmethod

def create_openai_client(cls, api_key: str, model_name: str = "gpt-4", base_url: Optional[str] = None):

"""Удобный способ создания клиента OpenAI"""

return cls(provider="openai", api_key=api_key, model_name=model_name, base_url=base_url)

@classmethod

def create_ollama_client(cls, model_name: str = "llama2", base_url: str = "http://localhost:11434"):

"""Удобный способ создания клиента Ollama"""

return cls(provider="ollama", model_name=model_name, base_url=base_url)
