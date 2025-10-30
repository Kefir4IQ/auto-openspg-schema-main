# Файл конфигурации приложения

# Конфигурация OpenSPG Schema

DEFAULT_NAMESPACE = "Engineering"

# Конфигурация обработки документов

DEFAULT_CHUNK_SIZE = 1500

DEFAULT_CHUNK_OVERLAP = 200

MAX_FILE_SIZE = 50 * 1024 * 1024 # 50MB

# Конфигурация LLM

DEFAULT_PROVIDER = "openai"

DEFAULT_MODEL = "gpt-4"

# Поддерживаемые поставщики LLM

SUPPORTED_PROVIDERS = ["openai", "ollama"]

# Модели OpenAI

OPENAI_MODELS = [

"gpt-4",

"gpt-3.5-turbo",

"gpt-4-turbo-preview",

"gpt-4o"

]

# Распространённые модели Ollama

OLLAMA_MODELS = [

"llama2",

"mistral",

"codellama",

"vicuna",

"alpaca"

]

# URL по умолчанию

DEFAULT_OPENAI_URL = "https://api.openai.com/v1"

DEFAULT_OLLAMA_URL = "http://localhost:11434"

# Поддерживаемые форматы файлов

SUPPORTED_FILE_TYPES = ["pdf", "docx", "txt"]

# Отображение типов объектов OpenSPG

ENTITY_TYPE_MAPPING = {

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

# Стандартные типы объектов OpenSPG

OPENSPG_ENTITY_TYPES = [

'NaturalScience',

'Building',

'GeographicLocation',

'Medicine',

'Works',

'Event',

'Person',

'Transport',

'Organization',

'Date',

'ArtificialObject',

'Creature',

'Keyword',

'Astronomy',

'SemanticConcept',

'Concept',

'Others'

]

# Определение стандартных свойств

STANDARD_PROPERTIES = {

'description': {

'name': 'description(Описание)',

'type': 'Text'

},

'name': {

'name': 'name(Имя)',

'type': 'Text'

},

'semanticType': {

'name': 'semanticType(семантический_тип)',

'type': 'Text',

'index': 'Text'

}

}

# Конфигурация пользовательского интерфейса

APP_TITLE = "Автоматический генератор OpenSPG Schema"

APP_ICON = "🔗"

PAGE_LAYOUT = "wide"

# Ограничения на обработку

MAX_CONCURRENT_FILES = 10

MAX_CHUNKS_PER_FILE = 100

MAX_ENTITIES_PER_CHUNK = 20

# Сообщения об ошибках

ERROR_MESSAGES = {

'no_api_key': 'Пожалуйста, предоставьте OpenAI API Key',

'no_files': 'Пожалуйста, загрузите как минимум один документ',

'file_too_large': f'Размер файла превышает лимит ({MAX_FILE_SIZE // (1024*1024)}MB)',

'unsupported_format': 'Неподдерживаемый формат файла',

'processing_error': 'Ошибка при обработке документа',

'llm_error': 'Ошибка при вызове LLM',

'schema_error': 'Ошибка при создании Schema'

}

# Успешные сообщения

SUCCESS_MESSAGES = {

'files_uploaded': 'Файлы успешно загружены',

'processing_complete': 'Обработка документов завершена',

'schema_generated': 'Schema успешно создана',

'schema_exported': 'Schema успешно экспортирована'

}
