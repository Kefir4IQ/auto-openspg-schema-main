from typing import Dict, List, Any, Optional

import json

import yaml

from datetime import datetime

class SchemaManager:

"""Менеджер Schema, используется для управления и поддержки OpenSPG Schema"""

def __init__(self, namespace: str = "Engineering"):

self.namespace = namespace

self.entities = {} # Хранит все объекты

self.creation_time = datetime.now()

self.last_modified = datetime.now()

# Статистическая информация

self.stats = {

'total_entities': 0,

'total_properties': 0,

'entity_types': {},

'modifications': []

}

def add_or_update_entity(self, entity_name: str, description: str, properties: Dict[str, Any] = None, chinese_name: str = None, relations: Dict[str, Any] = None, openspg_type: str = None, entity_type: str = None) -> Dict[str, str]:

"""Добавить или обновить объект (поддержка стандарта OpenSPG)"""

properties = properties or {}

relations = relations or {}

# Проверить, существует ли объект

if entity_name in self.entities:

# Обновить существующий объект

old_entity = self.entities[entity_name].copy()

# Объединить свойства - если переданные properties уже содержат полное определение свойств, использовать напрямую; в противном случае объединить

if properties and any(isinstance(v, dict) and 'name' in v for v in properties.values()):

# Передано полное определение свойств, использовать напрямую

merged_properties = properties

else:

# Переданы простые свойства, необходимо объединить и стандартизировать

merged_properties = old_entity.get('properties', {}).copy()

merged_properties.update(self._build_standard_properties(properties))

# Объединить отношения

merged_relations = old_entity.get('relations', {}).copy()

merged_relations.update(relations)

# Обновить объект

update_data = {

'description': description,

'properties': merged_properties,

'relations': merged_relations,

'last_modified': datetime.now().isoformat()

}

# Если предоставлено китайское имя, обновить

if chinese_name:

update_data['chinese_name'] = chinese_name

# Если предоставлен тип OpenSPG, обновить

if openspg_type:

update_data['openspg_type'] = openspg_type

# Если предоставлен тип объекта, обновить

if entity_type:

update_data['type'] = entity_type

self.entities[entity_name].update(update_data)

# Записать изменение

self._record_modification('updated', entity_name, old_entity, self.entities[entity_name])

return {'action': 'updated', 'entity': entity_name}

else:

# Создать новый объект

# Определить тип OpenSPG

final_openspg_type = openspg_type or entity_type or 'EntityType'

# Обработать свойства - ConceptType использует упрощенный формат, не добавляет стандартные свойства

if final_openspg_type == 'ConceptType':

# ConceptType использует упрощенный формат, только сохраняет переданные пользовательские свойства (если есть)

final_properties = properties or {}

else:

# EntityType и EventType требуют стандартизации свойств

if properties and any(isinstance(v, dict) and 'name' in v for v in properties.values()):

# Передано полное определение свойств, использовать напрямую

final_properties = properties

else:

# Переданы простые свойства, необходимо стандартизировать

final_properties = self._build_standard_properties(properties)

new_entity = {

'name': entity_name,

'chinese_name': chinese_name or entity_name,

'description': description,

'type': entity_type or self._determine_entity_type(entity_name, description),

'openspg_type': final_openspg_type, # Стандартный тип OpenSPG

'properties': final_properties,

'relations': relations,

'created': datetime.now().isoformat(),

'last_modified': datetime.now().isoformat()

}

self.entities[entity_name] = new_entity

# Записать создание

self._record_modification('created', entity_name, None, new_entity)

return {'action': 'created', 'entity': entity_name}

def remove_entity(self, entity_name: str) -> bool:

"""Удалить объект"""

if entity_name in self.entities:

old_entity = self.entities[entity_name].copy()

del self.entities[entity_name]

# Записать удаление

self._record_modification('deleted', entity_name, old_entity, None)

return True

return False

def merge_and_remove_duplicate_entities(self) -> Dict[str, Any]:

"""Автоматически идентифицировать и удалять дублирующиеся объекты, объединять properties и relations перед удалением"""

import logging

logger = logging.getLogger(__name__)

result = {

'merged_entities': [],

'removed_entities': [],

'total_removed': 0

}

# Построить отображение сходства объектов

entity_groups = self._group_similar_entities()

for group in entity_groups:

if len(group) > 1:

# Выбрать основной объект (обычно с кратчайшим или наиболее стандартным именем)

primary_entity = self._select_primary_entity(group)

duplicates = [e for e in group if e != primary_entity]

logger.info(f"Обнаружена группа дублирующихся объектов, основной объект: {primary_entity}, дублирующиеся объекты: {[e for e in duplicates]}")

# Объединить properties и relations в основной объект

merged_properties, merged_relations = self._merge_entity_data(primary_entity, duplicates)

# Обновить основной объект

if primary_entity in self.entities:

self.entities[primary_entity]['properties'].update(merged_properties)

self.entities[primary_entity]['relations'].update(merged_relations)

self.entities[primary_entity]['last_modified'] = datetime.now().isoformat()

# Удалить дублирующиеся объекты

for duplicate in duplicates:

if duplicate in self.entities:

old_entity = self.entities[duplicate].copy()

del self.entities[duplicate]

# Записать удаление

self._record_modification('deleted', duplicate, old_entity, None)

result['removed_entities'].append(duplicate)

result['total_removed'] += 1

logger.info(f"Удален дублирующийся объект: {duplicate}")

result['merged_entities'].append({

'primary': primary_entity,

'merged_from': duplicates,

'merged_properties_count': len(merged_properties),

'merged_relations_count': len(merged_relations)

})

logger.info(f"Очистка дублирующихся объектов завершена, удалено {result['total_removed']} дублирующихся объектов")

return result

def _group_similar_entities(self) -> List[List[str]]:

"""Сгруппировать сходные объекты"""

groups = []

processed = set()

for entity_name in self.entities.keys():

if entity_name in processed:

continue

similar_group = [entity_name]

processed.add(entity_name)

# Найти сходные объекты

for other_name in self.entities.keys():

if other_name != entity_name and other_name not in processed:

if self._are_entities_similar(entity_name, other_name):

similar_group.append(other_name)

processed.add(other_name)

if len(similar_group) > 1:

groups.append(similar_group)

return groups

def _are_entities_similar(self, entity1: str, entity2: str) -> bool:

"""Определить, похожи ли два объекта (возможно дубликаты)"""

e1 = self.entities.get(entity1, {})

e2 = self.entities.get(entity2, {})

# Проверить сходство английского имени

name1 = entity1.lower().replace('_', '').replace('-', '')

name2 = entity2.lower().replace('_', '').replace('-', '')

# Полностью совпадающие имена (игнорируя регистр и разделители)

if name1 == name2:

return True

# Проверить, совпадают ли китайские имена

chinese1 = e1.get('chinese_name', '').strip()

chinese2 = e2.get('chinese_name', '').strip()

if chinese1 and chinese2 and chinese1 == chinese2:

return True

# Проверить, является ли одна подстрокой другой (возможно, сокращение)

if (len(name1) > 3 and len(name2) > 3 and

(name1 in name2 or name2 in name1)):

return True

# Проверить сходство описания (простое совпадение ключевых слов)

desc1 = e1.get('description', '').lower()

desc2 = e2.get('description', '').lower()

if desc1 and desc2 and len(desc1) > 10 and len(desc2) > 10:

# Вычислить сходство описания (простое перекрытие слов)

words1 = set(desc1.split())

words2 = set(desc2.split())

if len(words1) > 0 and len(words2) > 0:

overlap = len(words1.intersection(words2))

total = len(words1.union(words2))

similarity = overlap / total if total > 0 else 0

if similarity > 0.7: # 70% перекрытие слов

return True

return False

def _select_primary_entity(self, entity_group: List[str]) -> str:

"""Выбрать основной объект из группы объектов (сохраняемый объект)"""

# Приоритетно выбрать объект с кратчайшим и наиболее стандартным именем

# Оценка стандартности: содержит полные слова, без специальных символов, имеет полное описание и т. д.

scored_entities = []

for entity_name in entity_group:

entity = self.entities.get(entity_name, {})

score = 0

# Оценка длины имени (более короткие имена обычно более стандартны)

score += max(0, 50 - len(entity_name))

# Оценка полноты описания

desc = entity.get('description', '')

if len(desc) > 20:

score += 20

elif len(desc) > 10:

score += 10

# Оценка наличия китайского имени

if entity.get('chinese_name'):

score += 15

# Оценка количества свойств

props_count = len(entity.get('properties', {}))

score += min(props_count * 5, 25)

# Оценка количества отношений

relations_count = len(entity.get('relations', {}))

score += min(relations_count * 3, 15)

# Оценка стандартности имени (имя в camelCase, без специальных символов)

if entity_name.replace('_', '').replace('-', '').isalnum():

score += 10

scored_entities.append((entity_name, score))

# Вернуть объект с наивысшей оценкой

scored_entities.sort(key=lambda x: x[1], reverse=True)

return scored_entities[0][0]

def _merge_entity_data(self, primary_entity: str, duplicate_entities: List[str]) -> tuple:

"""Объединить properties и relations дублирующихся объектов в основной объект"""

merged_properties = {}

merged_relations = {}

# Собрать данные всех дублирующихся объектов

all_entities = [primary_entity] + duplicate_entities

for entity_name in all_entities:

entity = self.entities.get(entity_name, {})

# Объединить properties

entity_props = entity.get('properties', {})

for prop_key, prop_value in entity_props.items():

if prop_key not in merged_properties:

merged_properties[prop_key] = prop_value

else:

# Если свойство уже существует, сохранить более полное определение

existing = merged_properties[prop_key]

if isinstance(prop_value, dict) and isinstance(existing, dict):

# Объединить определение свойства типа словарь

for k, v in prop_value.items():

if k not in existing or not existing[k]:

existing[k] = v

# Объединить relations

entity_relations = entity.get('relations', {})

for rel_key, rel_value in entity_relations.items():

if rel_key not in merged_relations:

merged_relations[rel_key] = rel_value

else:

# Если отношение уже существует, сохранить более полное определение

existing = merged_relations[rel_key]

if isinstance(rel_value, dict) and isinstance(existing, dict):

for k, v in rel_value.items():

if k not in existing or not existing[k]:

existing[k] = v

# Удалить исходные properties и relations основного объекта (избежать дублирования расчетов)

primary_props = self.entities.get(primary_entity, {}).get('properties', {})

primary_relations = self.entities.get(primary_entity, {}).get('relations', {})

# Возвращать только новые properties и relations

new_properties = {k: v for k, v in merged_properties.items() if k not in primary_props}

new_relations = {k: v for k, v in merged_relations.items() if k not in primary_relations}

return new_properties, new_relations

def get_entity(self, entity_name: str) -> Optional[Dict[str, Any]]:

"""Получить указанный объект"""

return self.entities.get(entity_name)

def get_all_entities(self) -> List[Dict[str, Any]]:

"""Получить все объекты"""

return list(self.entities.values())

def get_entities_by_type(self, entity_type: str) -> List[Dict[str, Any]]:

"""Получить объекты по типу"""

return [entity for entity in self.entities.values() if entity.get('type') == entity_type]

def search_entities(self, keyword: str) -> List[Dict[str, Any]]:

"""Поиск объектов"""

keyword = keyword.lower()

results = []

for entity in self.entities.values():

# Поиск в имени и описании

if (keyword in entity.get('name', '').lower() or

keyword in entity.get('description', '').lower() or

keyword in entity.get('chinese_name', '').lower()):

results.append(entity)

return results

def generate_schema_string(self) -> str:

"""Сгенерировать полную строку OpenSPG Schema"""

lines = []

# Пространство имен

lines.append(f"namespace {self.namespace}")

lines.append("")

# Сгруппировать объекты по типам

entities_by_type = {}

for entity in self.entities.values():

entity_type = entity.get('type', 'Others')

if entity_type not in entities_by_type:

entities_by_type[entity_type] = []

entities_by_type[entity_type].append(entity)

# Сгенерировать определение для каждого объекта

for entity_type in sorted(entities_by_type.keys()):

for entity in sorted(entities_by_type[entity_type], key=lambda x: x['name']):

entity_schema = self._generate_entity_schema_string(entity)

lines.append(entity_schema)

lines.append("")

return '\n'.join(lines).strip()

def _generate_entity_schema_string(self, entity: Dict[str, Any]) -> str:

"""Сгенерировать строку Schema для одного объекта (соответствовать стандарту OpenSPG)"""

lines = []

# Строка определения объекта (использовать стандартный тип OpenSPG)

openspg_type = entity.get('openspg_type', 'EntityType')

entity_line = f"{entity['name']}({entity['chinese_name']}): {openspg_type}"

lines.append(entity_line)

# Для ConceptType добавить hypernymPredicate и использовать упрощенный формат

if openspg_type == 'ConceptType':

lines.append("\thypernymPredicate: isA")

# ConceptType использует упрощенный формат, не содержит properties и relations

return '\n'.join(lines)

# Раздел свойств (соответствовать стандарту OpenSPG) - только для EntityType и EventType

properties = entity.get('properties', {})

if properties:

lines.append("\tproperties:")

# Расположить свойства по стандартному порядку OpenSPG: desc, name, затем остальные свойства

standard_order = ['desc', 'name']

# Сначала добавить стандартные свойства

for prop_key in standard_order:

if prop_key in properties:

prop_def = properties[prop_key]

prop_line = f"\t\t{prop_def['name']}: {prop_def['type']}"

lines.append(prop_line)

# Добавить условие ограничения (стандарт OpenSPG)

if 'constraint' in prop_def and prop_def['constraint']:

constraint_line = f"\t\t\tconstraint: {prop_def['constraint']}"

lines.append(constraint_line)

# Добавить информацию индекса (обратная совместимость)

if 'index' in prop_def:

index_line = f"\t\t\tindex: {prop_def['index']}"

lines.append(index_line)

# Затем добавить пользовательские свойства

for prop_key, prop_def in properties.items():

if prop_key not in standard_order:

prop_line = f"\t\t{prop_def['name']}: {prop_def['type']}"

lines.append(prop_line)

# Добавить условие ограничения (стандарт OpenSPG)

if 'constraint' in prop_def and prop_def['constraint']:

constraint_line = f"\t\t\tconstraint: {prop_def['constraint']}"

lines.append(constraint_line)

# Добавить информацию индекса (обратная совместимость)

if 'index' in prop_def:

index_line = f"\t\t\tindex: {prop_def['index']}"

lines.append(index_line)

# Раздел отношений (соответствовать стандарту OpenSPG) - только для EntityType и EventType

relations = entity.get('relations', {})

if relations:

lines.append("\trelations:")

for relation_key, relation_def in relations.items():

if isinstance(relation_def, dict) and 'name' in relation_def and 'target' in relation_def:

relation_line = f"\t\t{relation_def['name']}: {relation_def['target']}"

lines.append(relation_line)

# Добавить условие ограничения отношения (стандарт OpenSPG)

if 'constraint' in relation_def and relation_def['constraint']:

constraint_line = f"\t\t\tconstraint: {relation_def['constraint']}"

lines.append(constraint_line)

else:

# Совместимость со старым форматом

relation_line = f"\t\t{relation_key}: {relation_def}"

lines.append(relation_line)

return '\n'.join(lines)

def validate_and_update_relations(self) -> Dict[str, Any]:

"""Проверить и обновить все отношения объектов, заменить китайские имена объектов на английские, автоматически создать недостающие объекты, объединить повторяющиеся отношения"""

from src.logger import logger

logger.info(f"Начало проверки и обновления отношений, всего {len(self.entities)} объектов")

validation_result = {

'updated_entities': [],

'invalid_relations': [],

'created_entities': [],

'merged_relations': [],

'warnings': []

}

# Построить таблицу отображения имен объектов (китайское имя -> английское имя)

chinese_to_english = {}

english_names = set()

for entity in self.entities.values():

chinese_name = entity.get('chinese_name', '')

english_name = entity.get('name', '')

if chinese_name and english_name:

chinese_to_english[chinese_name] = english_name

english_names.add(english_name)

# Перебрать все объекты, проверить и обновить отношения (использовать список, избежать проблемы изменения размера словаря)

entities_to_process = list(self.entities.items())

for entity_key, entity in entities_to_process:

from src.logger import logger

logger.debug(f"Начало обработки объекта: {entity_key} ({entity.get('chinese_name', 'N/A')})")

relations = entity.get('relations', {})

if not relations:

logger.debug(f"Объект {entity_key} не имеет определение отношений, пропуск")

continue

logger.debug(f"Объект {entity_key} имеет {len(relations)} отношений для проверки: {list(relations.keys())}")

updated_relations = {}

entity_updated = False

# Словарь для обнаружения повторяющихся отношений: target -> [relation_keys]

target_to_relations = {}

for relation_key, relation_def in relations.items():

logger.debug(f"Обработка отношения объекта {entity_key}: {relation_key} -> {relation_def}")

if isinstance(relation_def, dict) and 'target' in relation_def:

target = relation_def['target']

original_target = target

logger.debug(f"Цель отношения {entity_key}.{relation_key}: {target} (тип: {type(target)})")

# Проверить, является ли target действительным значением

if target is None or not isinstance(target, str) or not target.strip():

logger.warning(f"Пропуск недействительного отношения объекта {entity_key} {relation_key}: target={target} (тип: {type(target)})")

continue # Пропустить недействительное определение отношения

# Проверить, является ли target названием китайского объекта, требуется ли преобразование в английское имя

if target in chinese_to_english:

# Найти соответствующее английское имя

english_target = chinese_to_english[target]

relation_def['target'] = english_target

target = english_target

entity_updated = True

validation_result['updated_entities'].append({

'entity': entity.get('name', entity_key),

'relation': relation_key,

'old_target': original_target,

'new_target': english_target

})

# Проверить, является ли target действительным названием объекта

elif target not in english_names and target not in chinese_to_english:

# Автоматически создать недостающий целевой объект

self._create_missing_entity(target)

english_names.add(target)

entity_updated = True

validation_result['created_entities'].append({

'entity': target,

'reason': f'Автоматически создан для отношения {entity.get("name", entity_key)}.{relation_key}'

})

# Обнаружить повторяющиеся отношения (одинаковый target, разные имена отношений)

if target in target_to_relations:

target_to_relations[target].append(relation_key)

else:

target_to_relations[target] = [relation_key]

updated_relations[relation_key] = relation_def

else:

# Совместимость со старым форматом: relation_key: target_value

target = relation_def

original_target = target

logger.debug(f"Обработка отношения старого формата {entity_key}.{relation_key}: {target} (тип: {type(target)})")

# Проверить, является ли target действительным значением

if target is None or not isinstance(target, str) or not target.strip():

logger.warning(f"Пропуск недействительного отношения объекта {entity_key} старого формата {relation_key}: target={target} (тип: {type(target)})")

continue # Пропустить недействительное определение отношения

if target in chinese_to_english:

# Преобразовать в новый формат и обновить target

english_target = chinese_to_english[target]

target = english_target

updated_relations[relation_key] = {

'name': relation_key,

'target': english_target

}

entity_updated = True

validation_result['updated_entities'].append({

'entity': entity.get('name', entity_key),

'relation': relation_key,

'old_target': original_target,

'new_target': english_target

})

elif target not in english_names and target not in chinese_to_english:

# Автоматически создать недостающий целевой объект

self._create_missing_entity(target)

english_names.add(target)

entity_updated = True

validation_result['created_entities'].append({

'entity': target,

'reason': f'Автоматически создан для отношения {entity.get("name", entity_key)}.{relation_key}'

})

# Преобразовать в новый формат

updated_relations[relation_key] = {

'name': relation_key,

'target': target

}

else:

# target уже является английским именем, преобразовать в новый формат

updated_relations[relation_key] = {

'name': relation_key,

'target': target

}

# Обнаружить повторяющиеся отношения (одинаковый target, разные имена отношений)

if target in target_to_relations:

target_to_relations[target].append(relation_key)

else:

target_to_relations[target] = [relation_key]

# Обработать повторяющиеся отношения: объединить разные имена отношений с одинаковым target

for target, relation_keys in target_to_relations.items():

if len(relation_keys) > 1:

# Выбрать первое отношение как основное, другие имена отношений как альтернативные

primary_relation = relation_keys[0]

merged_names = [updated_relations[key].get('name', key) for key in relation_keys]

# Обновить основное отношение, добавить альтернативные имена

if 'aliases' not in updated_relations[primary_relation]:

updated_relations[primary_relation]['aliases'] = []

for i, key in enumerate(relation_keys[1:], 1):

updated_relations[primary_relation]['aliases'].append(merged_names[i])

# Удалить повторяющиеся отношения

del updated_relations[key]

validation_result['merged_relations'].append({

'entity': entity.get('name', entity_key),

'target': target,

'primary_relation': primary_relation,

'merged_relations': relation_keys[1:],

'all_names': merged_names

})

entity_updated = True

# Если есть обновления, сохранить в объект

if entity_updated or updated_relations != relations:

self.entities[entity_key]['relations'] = updated_relations

self.last_modified = datetime.now()

logger.info(f"Отношения объекта {entity_key} обновлены, окончательное количество отношений: {len(updated_relations)}")

else:

logger.debug(f"Отношения объекта {entity_key} не требуют обновления")

logger.info(f"Проверка отношений завершена - Обновлено: {len(validation_result['updated_entities'])}, Создано: {len(validation_result['created_entities'])}, Объединено: {len(validation_result['merged_relations'])}, Недействительно: {len(validation_result['invalid_relations'])}")

return validation_result

def _create_missing_entity(self, entity_name: str) -> None:

"""Автоматически создать недостающий целевой объект (простейшая форма)"""

from src.logger import logger

# Сгенерировать китайское имя (если имя объекта содержит китайские символы, использовать исходное имя, иначе использовать английское имя)

chinese_name = entity_name

if not any('\u4e00' <= char <= '\u9fff' for char in entity_name):

# Если это чисто английское имя, попробовать сгенерировать простое китайское имя

chinese_name = entity_name

# Создать простейшую структуру объекта

new_entity = {

'name': entity_name,

'english_name': entity_name,

'chinese_name': chinese_name,

'description': f'Автоматически созданный объект: {chinese_name}',

'openspg_type': 'EntityType',

'entity_type': 'Concept',

'properties': self._build_standard_properties(),

'relations': {},

'created_at': datetime.now().isoformat(),

'auto_created': True

}

# Добавить в набор объектов

self.entities[entity_name] = new_entity

self.last_modified = datetime.now()

logger.info(f"Автоматически создан объект: {entity_name} ({chinese_name})")

def get_entity_by_chinese_name(self, chinese_name: str) -> Optional[Dict[str, Any]]:

"""Найти объект по китайскому имени"""

for entity in self.entities.values():

if entity.get('chinese_name') == chinese_name:

return entity

return None

def get_entity_by_english_name(self, english_name: str) -> Optional[Dict[str, Any]]:

"""Найти объект по английскому имени"""

return self.entities.get(english_name)

def _build_standard_properties(self, custom_properties: Dict[str, Any] = None) -> Dict[str, Any]:

"""Построить стандартные свойства (соответствовать стандарту OpenSPG)"""

properties = {}

# Проверить, содержат ли пользовательские свойства уже стандартные свойства

has_desc = False

has_name = False

if custom_properties:

for prop_name in custom_properties.keys():

prop_lower = prop_name.lower().replace(' ', '').replace('(', '').replace(')', '')

if 'desc' in prop_lower or 'description' in prop_lower or '描述' in prop_name:

has_desc = True

elif 'name' in prop_lower or '名称' in prop_name:

has_name = True

# Только добавить отсутствующие стандартные свойства (соответствовать стандарту OpenSPG)

if not has_desc:

properties['desc'] = {

'name': 'desc(描述)',

'type': 'Text',

'constraint': 'NotNull'

}

if not has_name:

properties['name'] = {

'name': 'name(名称)',

'type': 'Text',

'constraint': 'NotNull'

}

# Добавить пользовательские свойства

if custom_properties:

for prop_name, prop_value in custom_properties.items():

# Пропустить уже обработанные стандартные свойства

prop_lower = prop_name.lower().replace(' ', '').replace('(', '').replace(')', '')

if ('desc' in prop_lower or 'description' in prop_lower or '描述' in prop_name or

'name' in prop_lower or '名称' in prop_name):

continue

# Проверить, является ли это новым форматом OpenSPG (содержит поля name, type, constraint)

if isinstance(prop_value, dict) and 'name' in prop_value and 'type' in prop_value:

# Новый формат OpenSPG, использовать напрямую

properties[prop_name] = {

'name': prop_value.get('name', f"{prop_name}({prop_name})"),

'type': prop_value.get('type', 'Text'),

'constraint': prop_value.get('constraint', 'NotNull')

}

else:

# Проверить, включает ли имя свойства уже китайское объяснение

if '(' in prop_name and ')' in prop_name:

# Уже правильный формат (например: "property(属性)"), использовать напрямую

properties[prop_name] = {

'name': prop_name,

'type': 'Text',

'constraint': 'NotNull'

}

else:

# Старый формат, добавить китайское объяснение

properties[prop_name] = {

'name': f"{prop_name}({prop_name})",

'type': 'Text',

'constraint': 'NotNull'

}

return properties

def _determine_entity_type(self, entity_name: str, description: str) -> str:

"""Определить тип объекта на основе имени и описания"""

# Простая логика вывода типа

text = (entity_name + " " + description).lower()

type_keywords = {

'Person': ['人员', '人物', '工程师', '设计师', '专家', '负责人'],

'Organization': ['公司', '组织', '机构', '部门', '团队', '单位'],

'Building': ['建筑', '房屋', '厂房', '车间', '办公楼', '结构'],

'ArtificialObject': ['设备', '机器', '工具', '仪器', '装置', '系统', '组件'],

'GeographicLocation': ['地点', '位置', '区域', '场所', '地址', '坐标'],

'Date': ['时间', '日期', '期限', '周期', '阶段'],

'Event': ['事件', '活动', '会议', '检查', '测试', '验收'],

'Works': ['文档', '图纸', '标准', '规范', '手册', '报告'],

'Concept': ['概念', '理论', '方法', '技术', '工艺', '流程']

}

for entity_type, keywords in type_keywords.items():

for keyword in keywords:

if keyword in text:

return entity_type

return 'Others'

def _record_modification(self, action: str, entity_name: str, old_entity: Optional[Dict], new_entity: Optional[Dict]):

"""Записать историю изменений"""

modification = {

'timestamp': datetime.now().isoformat(),

'action': action,

'entity_name': entity_name,

'old_entity': old_entity,

'new_entity': new_entity

}

self.stats['modifications'].append(modification)

self.last_modified = datetime.now()

def get_statistics(self) -> Dict[str, Any]:

"""Получить статистическую информацию"""

# Вычислить статистику в реальном времени

entity_count = len(self.entities)

property_count = sum(len(entity.get('properties', {})) for entity in self.entities.values())

# Статистика по типам объектов

type_counts = {}

for entity in self.entities.values():

entity_type = entity.get('type', 'Others')

type_counts[entity_type] = type_counts.get(entity_type, 0) + 1

# Статистика последних изменений

recent_modifications = self.stats['modifications'][-10:] # Последние 10 изменений

return {

'entity_count': entity_count,

'property_count': property_count,

'entity_types': type_counts,

'creation_time': self.creation_time.isoformat(),

'last_modified': self.last_modified.isoformat(),

'total_modifications': len(self.stats['modifications']),

'recent_modifications': recent_modifications

}

def export_to_json(self) -> str:

"""Экспортировать в формат JSON"""

export_data = {

'namespace': self.namespace,

'entities': self.entities,

'statistics': self.get_statistics(),

'export_time': datetime.now().isoformat()

}

return json.dumps(export_data, ensure_ascii=False, indent=2)

def import_from_json(self, json_data: str) -> bool:

"""Импортировать из данных JSON"""

try:

data = json.loads(json_data)

if 'entities' in data:

self.entities = data['entities']

if 'namespace' in data:

self.namespace = data['namespace']

self.last_modified = datetime.now()

return True

except Exception as e:

print(f"Ошибка импорта: {str(e)}")

return False

def export_to_yaml(self) -> str:

"""Экспортировать в формат YAML, используя отступ tab"""

export_data = {

'namespace': self.namespace,

'entities': self.entities,

'statistics': self.get_statistics(),

'export_time': datetime.now().isoformat()

}

# Используя YAML вывод с отступом tab

yaml_str = yaml.dump(

export_data,

default_flow_style=False,

allow_unicode=True,

indent=1, # Базовый отступ

width=float('inf') # Избежать автоматического перехода строки

)

# Заменить отступ пробелов на отступ tab

lines = yaml_str.split('\n')

tab_lines = []

for line in lines:

if line.strip(): # Непустая строка

# Вычислить количество передних пробелов

leading_spaces = len(line) - len(line.lstrip())

# Преобразовать пробелы в tab (каждый уровень отступа использует один tab)

tab_count = leading_spaces // 2 # YAML использует по умолчанию 2 пробела на уровень отступа

tab_lines.append('\t' * tab_count + line.lstrip())

else:

tab_lines.append(line)

return '\n'.join(tab_lines)

def import_from_yaml(self, yaml_data: str) -> bool:

"""Импортировать из данных YAML"""

try:

# Преобразовать отступ tab в отступ пробелов для анализа YAML

lines = yaml_data.split('\n')

space_lines = []

for line in lines:

if line.strip(): # Непустая строка

# Вычислить количество передних tab

leading_tabs = len(line) - len(line.lstrip('\t'))

# Преобразовать tab в пробелы (каждый tab преобразуется в 2 пробела)

space_lines.append(' ' * leading_tabs + line.lstrip('\t'))

else:

space_lines.append(line)

space_yaml = '\n'.join(space_lines)

data = yaml.safe_load(space_yaml)

if 'entities' in data:

self.entities = data['entities']

if 'namespace' in data:

self.namespace = data['namespace']

self.last_modified = datetime.now()

return True

except Exception as e:

print(f"Ошибка импорта YAML: {str(e)}")

return False

def save_to_file(self, file_path: str, format_type: str = 'yaml') -> bool:

"""Сохранить Schema в файл"""

try:

if format_type.lower() == 'yaml':

content = self.export_to_yaml()

elif format_type.lower() == 'json':

content = self.export_to_json()

else:

raise ValueError(f"Неподдерживаемый формат: {format_type}")

with open(file_path, 'w', encoding='utf-8') as f:

f.write(content)

return True

except Exception as e:

print(f"Ошибка сохранения файла: {str(e)}")

return False

def load_from_file(self, file_path: str) -> bool:

"""Загрузить Schema из файла"""

try:

with open(file_path, 'r', encoding='utf-8') as f:

content = f.read()

# Определить формат по расширению файла

if file_path.lower().endswith('.yaml') or file_path.lower().endswith('.yml'):

return self.import_from_yaml(content)

elif file_path.lower().endswith('.json'):

return self.import_from_json(content)

else:

# Попытаться автоматически определить формат

try:

# Сначала попробовать YAML

return self.import_from_yaml(content)

except:

# Затем попробовать JSON

return self.import_from_json(content)

except Exception as e:

print(f"Ошибка загрузки файла: {str(e)}")

return False

def clear_all(self):

"""Очистить все данные"""

self.entities = {}

self.stats = {

'total_entities': 0,

'total_properties': 0,

'entity_types': {},

'modifications': []

}

self.last_modified = datetime.now()
