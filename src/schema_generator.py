from typing import List, Dict, Any

import re

from .llm_client import LLMClient

from .logger import logger

class SchemaGenerator:

"""Генератор Schema, используется для извлечения объектов из блоков документов и создания OpenSPG Schema"""

def __init__(self, llm_client: LLMClient):

self.llm_client = llm_client

# Отображение стандартных типов объектов OpenSPG

self.entity_type_mapping = {

'Инженерные концепции и термины': 'Concept',

'Оборудование и компоненты': 'ArtificialObject',

'Материалы и вещества': 'ArtificialObject',

'Процессы и технологии': 'Concept',

'Стандарты и спецификации': 'Works',

'Сотрудники и организации': 'Organization',

'Географические местоположения': 'GeographicLocation',

'Время и даты': 'Date',

'Числовые значения и параметры': 'Concept',

'Естествознание': 'NaturalScience',

'Здания': 'Building',

'Лекарства': 'Medicine',

'Произведения': 'Works',

'События': 'Event',

'Люди': 'Person',

'Транспорт': 'Transport',

'Организации': 'Organization',

'Искусственные объекты': 'ArtificialObject',

'Живые организмы': 'Creature',

'Ключевые слова': 'Keyword',

'Астрономия': 'Astronomy',

'Семантические концепции': 'SemanticConcept',

'Концепции': 'Concept',

'Прочее': 'Others'

}

# Определение стандартных свойств

self.standard_properties = {

'description': {

'name': 'description(Описание)',

'type': 'Text'

},

'name': {

'name': 'name(Имя)',

'type': 'Text'

}

}

# Удалить атрибут semanticType, так как это не требуемый стандартный атрибут

def extract_entities_from_chunk(self, chunk: Dict[str, Any], known_entities: List[str] = None) -> str:

"""Извлечь объекты из блока документа, вернуть исходный текст формата Schema

Args:

chunk: словарь блока документа, содержит поле content

known_entities: список английских названий известных объектов, используется для снижения дублирования

Returns:

str: исходный текст формата OpenSPG Schema

"""

chunk_content = chunk.get('content', '')

source_file = chunk.get('source_file', '')

logger.info(f"Начало извлечения объектов из блока документа, длина содержимого: {len(chunk_content)} символов")

if known_entities:

logger.info(f"Переданное количество известных объектов: {len(known_entities)}")

logger.debug(f"Список известных объектов: {', '.join(known_entities[:10])}{'...' if len(known_entities) > 10 else ''}")

logger.debug(f"Предпросмотр содержимого блока: {chunk_content[:200]}{'...' if len(chunk_content) > 200 else ''}")

# Проверить, являются ли это данные Excel

is_excel_data = chunk.get('is_excel_data', False)

if is_excel_data:

logger.debug("Обнаружены данные Excel, будут использованы подсказки специфические для Excel")

# Построить контекст с названием файла

context_with_filename = chunk_content

if source_file:

context_with_filename = f"Название файла: {source_file}\n\n{chunk_content}"

logger.debug(f"Добавлен контекст названия файла: {source_file}")

# Использовать LLM для извлечения объектов (передать контекст с названием файла, список известных объектов и флаг данных Excel)

logger.debug("Вызов клиента LLM для извлечения объектов Schema")

schema_text = self.llm_client.extract_entities_from_text(context_with_filename, known_entities, is_excel_data)

logger.info(f"LLM вернул текст Schema длины: {len(schema_text)} символов")

logger.debug(f"Предпросмотр текста Schema: {schema_text[:200]}{'...' if len(schema_text) > 200 else ''}")

logger.success(f"Извлечение объектов из блока документа завершено")

return schema_text

def _clean_name_for_display(self, name: str) -> str:

"""Очистить имя объекта для отображения в журнале"""

import re

# Сначала удалить кавычки, запятые и другие символы в начале и конце строки

cleaned = name.strip().strip('"\'，。')

# Удалить распространенные специальные символы и знаки пунктуации

cleaned = re.sub(r'["\',，。！？；：()（）\[\]{}【】]', '', cleaned)

# Удалить лишние пробелы

cleaned = re.sub(r'\s+', '', cleaned)

# Если после очистки это пусто, попытаться вернуть упрощенную версию исходного имени

if not cleaned.strip():

# Попытаться извлечь китайские символы

chinese_chars = re.findall(r'[\u4e00-\u9fff]', name)

if chinese_chars:

cleaned = ''.join(chinese_chars)

else:

cleaned = 'Unknown'

return cleaned.strip()

def suggest_entity_deletions(self, existing_entities: List[Dict], document_chunks: List[Dict]) -> List[Dict[str, str]]:

"""Предложить удаляемые объекты"""

logger.info(f"Начало анализа предложений по удалению объектов, существующих объектов: {len(existing_entities)}, блоков документа: {len(document_chunks)}")

# Записать имена существующих объектов

if existing_entities:

entity_names = [entity.get('name', 'Unknown') for entity in existing_entities]

logger.debug(f"Список существующих объектов: {', '.join(entity_names)}")

# Извлечь содержимое документа

logger.debug("Извлечение содержимого блока документа")

chunk_contents = [chunk.get('content', '') if isinstance(chunk, dict) else str(chunk) for chunk in document_chunks]

total_content_length = sum(len(content) for content in chunk_contents)

logger.debug(f"Общая длина содержимого документа: {total_content_length} символов")

# Использовать LLM для анализа и предложения удаления

logger.debug("Вызов LLM для анализа предложений по удалению объектов")

suggestions = self.llm_client.suggest_entity_deletions(existing_entities, chunk_contents)

logger.success(f"Анализ предложений по удалению объектов завершен, рекомендуется удалить {len(suggestions)} объектов")

# Записать предлагаемые для удаления объекты

if suggestions:

suggested_names = [suggestion.get('name', 'Unknown') for suggestion in suggestions]

logger.info(f"Предлагаемые для удаления объекты: {', '.join(suggested_names)}")

return suggestions

def _standardize_entity(self, entity: Dict[str, Any]) -> Dict[str, Any]:

"""Стандартизировать формат объекта (соответствовать стандарту OpenSPG)"""

try:

# Получить основную информацию

entity_name = entity.get('english_name', entity.get('name', '')).strip()

chinese_name = entity.get('chinese_name', '').strip()

description = entity.get('description', '').strip()

entity_type = entity.get('entity_type', 'EntityType').strip()

# Если поле name содержит китайское имя (формат: englishName(китайское имя)), то извлечь отдельно

if not chinese_name and '(' in entity_name and ')' in entity_name:

match = re.match(r'^([^()]+)\(([^()]+)\)$', entity_name)

if match:

entity_name = match.group(1).strip()

chinese_name = match.group(2).strip()

logger.debug(f"Извлечено из поля name: английское имя='{entity_name}', китайское имя='{chinese_name}'")

# Проверить необходимые поля

if not entity_name:

logger.warning(f"Объект недостает английское имя, пропуск")

return None

if not chinese_name:

# Если нет китайского имени, использовать английское имя

chinese_name = entity_name

logger.debug(f"Объект '{entity_name}' недостает китайское имя, использовать английское имя")

# Исправить формат английского имени

fixed_english_name = self._fix_english_name(entity_name)

if fixed_english_name != entity_name:

logger.info(f"Исправить английское имя объекта: {entity_name} -> {fixed_english_name}")

entity_name = fixed_english_name

# Установить openspg_type на основе entity_type

openspg_type = self._map_entity_type_to_openspg(entity_type)

# Построить стандартизированный объект

standardized_entity = {

'name': entity_name,

'chinese_name': chinese_name,

'english_name': entity_name, # Сохранить для обратной совместимости

'description': description,

'entity_type': entity_type, # Новое: сохранить исходный entity_type

'openspg_type': openspg_type,

'traditional_type': entity.get('type', 'Объект'),

'category': entity.get('category', 'Прочее'), # Обратная совместимость

'type': entity.get('type', 'Объект'), # Обратная совместимость

'properties': {},

'relations': {}

}

# Обработать свойства

if entity.get('properties'):

standardized_entity['properties'] = self._build_entity_properties(entity)

# Обработать отношения

if entity.get('relations'):

standardized_entity['relations'] = self._build_entity_relations(entity)

logger.debug(f"Стандартизация объекта завершена: {entity_name}")

return standardized_entity

except Exception as e:

logger.error(f"Ошибка при стандартизации объекта: {e}")

return None

def _validate_english_name(self, name: str) -> bool:

"""Проверить, соответствует ли английское имя стандарту OpenSPG"""

if not name:

return False

# Проверить, начинается ли с заглавной буквы

if not name[0].isupper():

return False

# Проверить, содержит ли только буквы и цифры

if not name.replace('_', '').replace('-', '').isalnum():

return False

# Проверить, содержит ли недопустимые символы

if '_' in name or '-' in name or any(c.isspace() for c in name):

return False

return True

def _fix_english_name(self, name: str) -> str:

"""Попытаться исправить формат английского имени"""

if not name:

return ''

# Удалить специальные символы и пробелы

fixed = re.sub(r'[^a-zA-Z0-9]', '', name)

# Убедиться, что первая буква заглавная

if fixed and fixed[0].islower():

fixed = fixed[0].upper() + fixed[1:]

# Проверить, начинается ли с цифры

if fixed and fixed[0].isdigit():

return ''

return fixed if self._validate_english_name(fixed) else ''

def _map_category_to_type(self, category: str) -> str:

"""Отобразить категорию на тип объекта OpenSPG"""

# Прямое соответствие

if category in self.entity_type_mapping:

return self.entity_type_mapping[category]

# Нечеткое соответствие

for key, value in self.entity_type_mapping.items():

if key in category or category in key:

return value

# Тип по умолчанию

return 'Others'

def _map_entity_type_to_openspg(self, entity_type: str) -> str:

"""Отобразить entity_type, возвращаемый LLM, на тип OpenSPG"""

entity_type_mapping = {

'ConceptType': 'ConceptType',

'EntityType': 'EntityType',

'EventType': 'EventType'

}

openspg_type = entity_type_mapping.get(entity_type, 'EntityType')

logger.debug(f"Отображение типа объекта: {entity_type} -> {openspg_type}")

return openspg_type

def _build_entity_properties(self, entity: Dict[str, Any]) -> Dict[str, Any]:

"""Построить свойства объекта (соответствовать стандарту OpenSPG)"""

properties = {}

# Обработать пользовательские свойства

if entity.get('properties'):

for prop_key, prop_value in entity['properties'].items():

if isinstance(prop_value, dict):

# Стандартизировать имя свойства (первая буква в нижнем регистре)

standardized_key = self._standardize_property_name(prop_key)

# Получить информацию о свойстве

prop_name_full = prop_value.get('name', f'{prop_key}({prop_key})')

prop_type = prop_value.get('type', 'Text')

constraint = prop_value.get('constraint', '')

description = prop_value.get('description', '')

# Проверить, соответствует ли тип свойства стандарту OpenSPG

if not self._validate_property_type(prop_type):

logger.warning(f"Тип свойства {prop_key} {prop_type} не соответствует стандарту OpenSPG, использовать тип Text")

prop_type = 'Text'

# Извлечь китайское имя

chinese_name = self._extract_chinese_name_from_property(prop_name_full)

# Если не удалось извлечь китайское имя, использовать исходный key в качестве китайского имени

if not chinese_name or chinese_name == prop_name_full:

chinese_name = prop_key

# Построить определение свойства - использовать формат key(name), где key - это английское имя, name - это китайское имя

chinese_name = prop_value.get('name', prop_key) # Поле name, возвращаемое LLM, на самом деле является китайским именем

prop_def = {

'name': f'{prop_key}({chinese_name})', # Формат: английский key(китайское name)

'type': prop_type,

'chinese_name': chinese_name

}

if description:

prop_def['description'] = description

if constraint:

prop_def['constraint'] = constraint

# Обработать подсвойства

if prop_value.get('properties'):

prop_def['properties'] = {}

for sub_prop_key, sub_prop_value in prop_value['properties'].items():

if isinstance(sub_prop_value, dict):

sub_standardized_key = self._standardize_property_name(sub_prop_key)

sub_prop_name_full = sub_prop_value.get('name', f'{sub_prop_key}({sub_prop_key})')

sub_chinese_name = self._extract_chinese_name_from_property(sub_prop_name_full)

if not sub_chinese_name or sub_chinese_name == sub_prop_name_full:

sub_chinese_name = sub_prop_key

sub_prop_def = {

'name': f'{sub_standardized_key}({sub_chinese_name})',

'type': sub_prop_value.get('type', 'Text'),

'chinese_name': sub_chinese_name

}

if sub_prop_value.get('description'):

sub_prop_def['description'] = sub_prop_value['description']

if sub_prop_value.get('constraint'):

sub_prop_def['constraint'] = sub_prop_value['constraint']

prop_def['properties'][sub_standardized_key] = sub_prop_def

properties[standardized_key] = prop_def

elif isinstance(prop_value, str):

# Простой формат строки (обратная совместимость)

standardized_key = self._standardize_property_name(prop_key)

properties[standardized_key] = {

'name': f'{standardized_key}({prop_value})',

'type': 'Text',

'chinese_name': prop_value

}

return properties

def _validate_property_type(self, prop_type: str) -> bool:

"""Проверить, соответствует ли тип свойства стандарту OpenSPG"""

# Базовые типы

basic_types = ['Text', 'Integer', 'Float']

# Стандартные типы

standard_types = [

'STD.ChinaMobile', 'STD.Email', 'STD.IdCardNo',

'STD.MacAddress', 'STD.Date', 'STD.ChinaTelCode', 'STD.Timestamp'

]

# Проверить, является ли это базовым типом или стандартным типом

if prop_type in basic_types or prop_type in standard_types:

return True

# Проверить, является ли это ссылкой на тип объекта (идентификатор с первой заглавной буквой)

if prop_type and prop_type[0].isupper() and prop_type.replace('_', '').isalnum():

return True

return False

def _extract_chinese_name_from_property(self, prop_name: str) -> str:

"""Извлечь китайское имя из названия свойства"""

# Соответствие формату: propertyName(китайское имя)

import re

match = re.search(r'\(([^)]+)\)', prop_name)

if match:

return match.group(1)

return prop_name

def _standardize_property_name(self, prop_name: str) -> str:

"""Стандартизировать имя свойства"""

# Удалить специальные символы, сохранить буквы, цифры и подчеркивание

import re

standardized = re.sub(r'[^\w\u4e00-\u9fff]', '', prop_name)

# Если это чистое китайское имя, преобразовать в пиньинь или использовать английское описание

if standardized and all('\u4e00' <= c <= '\u9fff' for c in standardized):

# Для китайских имен свойств используйте упрощенное английское имя

chinese_to_english = {

'名称': 'name',

'描述': 'description',

'类型': 'type',

'值': 'value',

'属性': 'property',

'参数': 'parameter',

'配置': 'config',

'设置': 'setting'

}

standardized = chinese_to_english.get(standardized, f'prop_{len(standardized)}')

# Убедиться, что начинается с буквы

if standardized and not standardized[0].isalpha():

standardized = 'prop_' + standardized

# Убедиться, что первая буква в нижнем регистре (соответствует соглашению camelCase)

if standardized and standardized[0].isupper():

standardized = standardized[0].lower() + standardized[1:]

return standardized or 'customProperty'

def _build_entity_relations(self, entity: Dict[str, Any]) -> Dict[str, Any]:

"""Построить отношения объекта (соответствовать стандарту OpenSPG)"""

relations = {}

# Обработать информацию об отношениях

if entity.get('relations'):

for rel_key, rel_value in entity['relations'].items():

if isinstance(rel_value, dict):

# Стандартизировать имя отношения (первая буква в нижнем регистре)

standardized_key = self._standardize_relation_name(rel_key)

# Получить информацию об отношении

rel_name_full = rel_value.get('name', f'{rel_key}({rel_key})')

target = rel_value.get('target', 'Entity')

constraint = rel_value.get('constraint', '')

description = rel_value.get('description', '')

# Извлечь китайское имя

chinese_name = self._extract_chinese_name_from_property(rel_name_full)

if not chinese_name or chinese_name == rel_name_full:

chinese_name = rel_key

# Построить определение отношения - использовать формат key(name), где key - это английское имя, name - это китайское имя

chinese_name = rel_value.get('name', rel_key) # Поле name, возвращаемое LLM, на самом деле является китайским именем

rel_def = {

'name': f'{rel_key}({chinese_name})', # Формат: английский key(китайское name)

'target': target,

'chinese_name': chinese_name

}

if description:

rel_def['description'] = description

if constraint:

rel_def['constraint'] = constraint

# Обработать свойства отношения (поддерживаются только базовые типы)

if rel_value.get('properties'):

rel_def['properties'] = {}

for rel_prop_key, rel_prop_value in rel_value['properties'].items():

if isinstance(rel_prop_value, dict):

rel_prop_standardized_key = self._standardize_property_name(rel_prop_key)

# Проверить тип свойства отношения (поддерживаются только базовые типы)

rel_prop_type = rel_prop_value.get('type', 'Text')

if rel_prop_type not in ['Text', 'Integer', 'Float']:

logger.warning(f"Тип свойства отношения {rel_prop_key} {rel_prop_type} не соответствует стандарту OpenSPG (свойства отношения поддерживают только базовые типы), использовать тип Text")

rel_prop_type = 'Text'

# Обработать имя свойства отношения

rel_prop_name_full = rel_prop_value.get('name', f'{rel_prop_key}({rel_prop_key})')

rel_prop_chinese_name = self._extract_chinese_name_from_property(rel_prop_name_full)

if not rel_prop_chinese_name or rel_prop_chinese_name == rel_prop_name_full:

rel_prop_chinese_name = rel_prop_key

# Использовать формат key(name), где key - это английское имя, name - это китайское имя

rel_prop_chinese_name = rel_prop_value.get('name', rel_prop_key) # Поле name, возвращаемое LLM, на самом деле является китайским именем

rel_prop_def = {

'name': f'{rel_prop_key}({rel_prop_chinese_name})', # Формат: английский key(китайское name)

'type': rel_prop_type,

'chinese_name': rel_prop_chinese_name

}

if rel_prop_value.get('description'):

rel_prop_def['description'] = rel_prop_value['description']

if rel_prop_value.get('constraint'):

rel_prop_def['constraint'] = rel_prop_value['constraint']

rel_def['properties'][rel_prop_standardized_key] = rel_prop_def

relations[standardized_key] = rel_def

elif isinstance(rel_value, str):

# Простой формат строки (обратная совместимость)

standardized_key = self._standardize_relation_name(rel_key)

relations[standardized_key] = {

'name': f'{standardized_key}({rel_value})',

'target': 'Entity',

'chinese_name': rel_value

}

return relations

def _standardize_relation_name(self, relation_name: str) -> str:

"""Стандартизировать имя отношения"""

# Удалить специальные символы

cleaned = re.sub(r'[^\w\u4e00-\u9fff]', '', relation_name)

# Напрямую использовать очищенное имя отношения, если на английском, то первая буква в нижнем регистре

if cleaned:

# Если на английском, первая буква в нижнем регистре

if re.match(r'^[a-zA-Z]', cleaned):

return cleaned[0].lower() + cleaned[1:] if len(cleaned) > 1 else cleaned.lower()

# Если на китайском или другом, вернуть напрямую

return cleaned

return 'relatesTo'

def generate_entity_schema_string(self, entity: Dict[str, Any]) -> str:

"""Сгенерировать строку Schema для одного объекта (соответствовать стандарту OpenSPG)"""

lines = []

# Строка определения объекта (использовать тип OpenSPG)

openspg_type = entity.get('openspg_type', 'EntityType')

entity_type = entity.get('entity_type', 'EntityType')

entity_line = f"{entity['name']}({entity['chinese_name']}): {openspg_type}"

lines.append(entity_line)

# Добавить описание

if entity.get('description'):

lines.append(f" desc: {entity['description']}")

# Обработать разные форматы в зависимости от entity_type

if entity_type == 'ConceptType':

# ConceptType использует упрощенный формат, не требует properties и relations

return '\n'.join(lines)

# Для EntityType и EventType, обработать свойства и отношения

properties = entity.get('properties', {})

# Обработать специальный случай EventType: атрибут subject

if entity_type == 'EventType':

# Для EventType, напрямую использовать свойства, возвращаемые LLM, не добавлять стандартные свойства

all_properties = properties

else:

# Для EntityType, убедиться, что включены стандартные свойства

standard_props = {}

# Проверить, есть ли уже свойство desc

has_desc = any('desc' in key.lower() or 'description' in key.lower() for key in properties.keys())

if not has_desc:

standard_props['desc'] = {

'name': 'desc(Описание)',

'type': 'Text',

'constraint': 'NotNull'

}

# Проверить, есть ли уже свойство name

has_name = any('name' in key.lower() and 'chinese' not in key.lower() for key in properties.keys())

if not has_name:

standard_props['name'] = {

'name': 'name(Имя)',

'type': 'Text',

'constraint': 'NotNull'

}

# Объединить стандартные и пользовательские свойства

all_properties = {**standard_props, **properties}

if all_properties:

lines.append(" properties:")

for prop_key, prop_def in all_properties.items():

# Обработать специальный формат атрибута subject для EventType

if entity_type == 'EventType' and prop_key == 'subject':

# Атрибут subject использовать значение target как тип

target_type = prop_def.get('target', prop_def.get('type', 'Text'))

prop_line = f" subject: {target_type}"

lines.append(prop_line)

continue

# Обработка обычного свойства

if isinstance(prop_def, dict):

prop_name = prop_def.get('name', f"{prop_key}({prop_def.get('chinese_name', prop_key)})")

prop_type = prop_def.get('type', 'Text')

else:

prop_name = f"{prop_key}"

prop_type = str(prop_def)

prop_line = f" {prop_name}: {prop_type}"

lines.append(prop_line)

# Описание свойства (четвёртый уровень отступа)

if isinstance(prop_def, dict) and prop_def.get('description'):

lines.append(f" desc: {prop_def['description']}")

# Добавить ограничения (четвёртый уровень отступа)

if isinstance(prop_def, dict) and 'constraint' in prop_def and prop_def['constraint']:

lines.append(f" constraint: {prop_def['constraint']}")

# Часть отношений (опционально, ConceptType не обрабатывает отношения)

if entity_type != 'ConceptType' and entity.get('relations'):

lines.append(" relations:")

for relation_key, relation_def in entity['relations'].items():

# Имя отношения и целевой тип (третий уровень отступа)

relation_name = relation_def.get('name', f"{relation_key}({relation_def.get('chinese_name', relation_key)})")

relation_line = f" {relation_name}: {relation_def['target']}"

lines.append(relation_line)

# Описание отношения (четвёртый уровень отступа)

if relation_def.get('description'):

lines.append(f" desc: {relation_def['description']}")

return '\n'.join(lines)

def generate_complete_schema(self, entities: List[Dict[str, Any]], namespace: str = "DEFAULT") -> str:

"""Сгенерировать полный скрипт OpenSPG Schema"""

lines = []

# Добавить объявление пространства имен

lines.append(f"namespace {namespace}")

lines.append("")

# Отсортировать объекты по порядку зависимостей

sorted_entities = self._sort_entities_by_dependency(entities)

# Сгенерировать определение Schema для каждого объекта

for i, entity in enumerate(sorted_entities):

entity_schema = self.generate_entity_schema_string(entity)

lines.append(entity_schema)

# Добавить пустую строку между объектами (кроме последнего)

if i < len(sorted_entities) - 1:

lines.append("")

return '\n'.join(lines)

def _sort_entities_by_dependency(self, entities: List[Dict[str, Any]]) -> List[Dict[str, Any]]:

"""Отсортировать объекты по отношениям зависимостей, убедиться, что на объекты, на которые ссылаются, определены перед объектами, которые их ссылают"""

# Создать отображение имени объекта на объект

entity_map = {entity['name']: entity for entity in entities}

# Построить граф зависимостей

dependencies = {}

for entity in entities:

entity_name = entity['name']

dependencies[entity_name] = set()

# Проверить зависимости в свойствах

if entity.get('properties'):

for prop_def in entity['properties'].values():

prop_type = prop_def.get('type', '')

# Если тип свойства - это пользовательский тип объекта

if prop_type in entity_map and prop_type != entity_name:

dependencies[entity_name].add(prop_type)

# Проверить зависимости в отношениях

if entity.get('relations'):

for rel_def in entity['relations'].values():

target = rel_def.get('target', '')

if target in entity_map and target != entity_name:

dependencies[entity_name].add(target)

# Топологическая сортировка

sorted_entities = []

visited = set()

temp_visited = set()

def dfs(entity_name):

if entity_name in temp_visited:

# Обнаружена циклическая зависимость, записать предупреждение, но продолжить обработку

logger.warning(f"Обнаружена циклическая зависимость, затронутый объект: {entity_name}")

return

if entity_name in visited:

return

temp_visited.add(entity_name)

# Сначала посетить объекты зависимостей

for dep in dependencies.get(entity_name, set()):

if dep in entity_map:

dfs(dep)

temp_visited.remove(entity_name)

visited.add(entity_name)

if entity_name in entity_map:

sorted_entities.append(entity_map[entity_name])

# Выполнить DFS для всех объектов

for entity_name in entity_map.keys():

if entity_name not in visited:

dfs(entity_name)

logger.info(f"Сортировка зависимостей объекта завершена, порядок после сортировки: {[e['name'] for e in sorted_entities]}")

return sorted_entities

def validate_entity(self, entity: Dict[str, Any]) -> bool:

"""Проверить, соответствует ли формат объекта стандарту OpenSPG"""

try:

# Проверить необходимые поля

if not entity.get('name'):

logger.error(f"Объект недостает имя: {entity}")

return False

if not entity.get('chinese_name'):

logger.error(f"Объект недостает китайское имя: {entity}")

return False

# Проверить формат английского имени (первая буква заглавная)

english_name = entity['name']

if not self._validate_english_name(english_name):

logger.error(f"Неправильный формат английского имена: {english_name}")

return False

# Проверить тип объекта OpenSPG

openspg_type = entity.get('openspg_type')

if openspg_type not in ['EntityType', 'ConceptType', 'EventType']:

logger.error(f"Неправильный тип объекта OpenSPG: {openspg_type}")

return False

# Проверить традиционный тип объекта (разрешить более свободную проверку)

traditional_type = entity.get('type')

if traditional_type:

# Разрешить все значения отображение плюс некоторые распространённые типы

allowed_types = set(self.entity_type_mapping.values())

allowed_types.update(['Объект', 'Entity', 'Concept', 'Object'])

if traditional_type not in allowed_types:

logger.warning(f"Традиционный тип объекта может быть не стандартным: {traditional_type}")

# Не возвращать False, только предупреждение

# Проверить свойства

properties = entity.get('properties', {})

for prop_name, prop_def in properties.items():

if not self._validate_property(prop_name, prop_def):

return False

# Проверить отношения

relations = entity.get('relations', {})

for rel_name, rel_def in relations.items():

if not self._validate_relation(rel_name, rel_def):

return False

return True

except Exception as e:

logger.error(f"Ошибка при проверке объекта: {e}")

return False

def _validate_property(self, prop_name: str, prop_def: Dict[str, Any]) -> bool:

"""Проверить формат свойства"""

# Проверить необходимые поля

if not prop_def.get('name'):

logger.error(f"Свойство недостает имя: {prop_name}")

return False

if not prop_def.get('type'):

logger.error(f"Свойство недостает тип: {prop_name}")

return False

# Проверить тип свойства

prop_type = prop_def['type']

valid_basic_types = ['Text', 'Integer', 'Float']

valid_std_types = ['STD.ChinaMobile', 'STD.Email', 'STD.IdCardNo', 'STD.MacAddress',

'STD.Date', 'STD.ChinaTelCode', 'STD.Timestamp']

if prop_type not in valid_basic_types and prop_type not in valid_std_types:

# Может быть ссылка на тип объекта, временно разрешить

logger.debug(f"Тип свойства может быть ссылкой на объект: {prop_type}")

# Проверить ограничения

constraint = prop_def.get('constraint', '')

if constraint:

valid_constraints = ['NotNull', 'MultiValue', 'Enum', 'Regular']

constraint_parts = [c.strip() for c in constraint.split(',')]

for part in constraint_parts:

if '=' in part:

constraint_type = part.split('=')[0].strip()

if constraint_type not in valid_constraints:

logger.warning(f"Неизвестный тип ограничения: {constraint_type}")

elif part not in valid_constraints:

logger.warning(f"Неизвестное ограничение: {part}")

# Проверить подсвойства

if prop_def.get('properties'):

for sub_prop_name, sub_prop_def in prop_def['properties'].items():

if not self._validate_property(sub_prop_name, sub_prop_def):

return False

return True

def _validate_relation(self, rel_name: str, rel_def: Dict[str, Any]) -> bool:

"""Проверить формат отношения"""

# Проверить необходимые поля

if not rel_def.get('name'):

logger.error(f"Отношение недостает имя: {rel_name}")

return False

if not rel_def.get('target'):

logger.error(f"Отношение недостает целевой тип: {rel_name}")

return False

# Проверить ограничения

constraint = rel_def.get('constraint', '')

if constraint:

valid_constraints = ['NotNull', 'MultiValue']

constraint_parts = [c.strip() for c in constraint.split(',')]

for part in constraint_parts:

if part not in valid_constraints:

logger.warning(f"Неправильное ограничение отношения: {part}")

# Проверить свойства отношения (поддерживаются только базовые типы)

if rel_def.get('properties'):

for rel_prop_name, rel_prop_def in rel_def['properties'].items():

rel_prop_type = rel_prop_def.get('type', 'Text')

if rel_prop_type not in ['Text', 'Integer', 'Float']:

logger.error(f"Тип свойства отношения {rel_prop_name} {rel_prop_type} не соответствует стандарту OpenSPG (свойства отношения поддерживают только базовые типы)")

return False

return True

def get_supported_entity_types(self) -> List[str]:

"""Получить список поддерживаемых типов объектов"""

return list(set(self.entity_type_mapping.values()))

def get_category_mapping(self) -> Dict[str, str]:

"""Получить отображение категорий"""

return self.entity_type_mapping.copy()
