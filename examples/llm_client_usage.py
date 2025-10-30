#!/usr/bin/env python3

# -*- coding: utf-8 -*-

"""

Пример использования клиента LLM

Этот файл демонстрирует, как использовать унифицированный интерфейс клиента LLM для поддержки различных поставщиков LLM.

"""

import sys

import os

# Добавить корневую папку проекта в путь Python

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.llm_client import LLMClient

def example_openai_usage():

"""Пример использования OpenAI"""

print("=== Пример использования OpenAI ===")

# Способ 1: Использование конструктора

try:

client = LLMClient(

provider="openai",

api_key="your-openai-api-key",

model_name="gpt-4"

)

# Тестирование соединения

if client.test_connection():

print("✅ Успешное подключение к OpenAI")

# Пример извлечения объектов

sample_text = "Интеллектуальный производственный цех содержит контроллеры PLC, сенсорные экраны HMI и промышленные роботы."

entities = client.extract_entities_from_text(sample_text)

print(f"Извлечено {len(entities)} объектов")

else:

print("❌ Ошибка подключения к OpenAI")

except Exception as e:

print(f"Ошибка клиента OpenAI: {e}")

# Способ 2: Использование удобного способа

try:

client2 = LLMClient.create_openai_client(

api_key="your-openai-api-key",

model_name="gpt-3.5-turbo"

)

print(f"Информация клиента: {client2.get_provider_info()}")

except Exception as e:

print(f"Ошибка удобного способа OpenAI: {e}")

def example_openai_compatible_usage():

"""Пример использования интерфейса совместимого с OpenAI"""

print("\n=== Пример использования интерфейса совместимого с OpenAI ===")

try:

# Использование пользовательского интерфейса совместимого с OpenAI

client = LLMClient(

provider="openai",

api_key="your-api-key",

model_name="gpt-3.5-turbo",

base_url="https://your-custom-api.com/v1" # Пользовательский адрес интерфейса

)

if client.test_connection():

print("✅ Успешное подключение к пользовательскому интерфейсу совместимому с OpenAI")

else:

print("❌ Ошибка подключения к пользовательскому интерфейсу совместимому с OpenAI")

except Exception as e:

print(f"Ошибка пользовательского интерфейса: {e}")

def example_ollama_usage():

"""Пример использования Ollama"""

print("\n=== Пример использования Ollama ===")

# Способ 1: Использование конструктора

try:

client = LLMClient(

provider="ollama",

model_name="llama2",

base_url="http://localhost:11434"

)

# Тестирование соединения

if client.test_connection():

print("✅ Успешное подключение к Ollama")

# Пример извлечения объектов

sample_text = "Инженерный проект содержит этап проектирования, этап строительства и этап приёмки."

entities = client.extract_entities_from_text(sample_text)

print(f"Извлечено {len(entities)} объектов")

else:

print("❌ Ошибка подключения к Ollama (убедитесь, что служба Ollama запущена)")

except Exception as e:

print(f"Ошибка клиента Ollama: {e}")

# Способ 2: Использование удобного способа

try:

client2 = LLMClient.create_ollama_client(

model_name="mistral",

base_url="http://localhost:11434"

)

print(f"Информация клиента: {client2.get_provider_info()}")

except Exception as e:

print(f"Ошибка удобного способа Ollama: {e}")

def example_entity_extraction():

"""Полный пример извлечения объектов"""

print("\n=== Полный пример извлечения объектов ===")

# Пример текста документа

sample_document = """

Проект системы автоматизации интеллектуального производственного цеха расположен в высокотехнологичном парке района Пудун города Шанхая.

Основное оборудование включает контроллер Siemens S7-1500 PLC, сенсорный экран HMI 10 дюймов,

6-осевой промышленный робот и автоматически управляемую тележку AGV. Система использует протокол связи Profinet Industrial Ethernet,

шкаф управления изготовлен из нержавеющей стали, класс защиты IP65.

Ответственный за проект инженер Чжан, ожидаемое завершение июнь 2024 года.

"""

# Попытка использовать Ollama (локальное развертывание, без необходимости API Key)

try:

client = LLMClient.create_ollama_client(model_name="llama2")

if client.test_connection():

print("Выполняется извлечение объектов с помощью Ollama...")

entities = client.extract_entities_from_text(sample_document)

print(f"\nИзвлечено {len(entities)} объектов:")

for i, entity in enumerate(entities, 1):

print(f"{i}. {entity.get('name', 'N/A')} - {entity.get('category', 'N/A')}")

print(f" Описание: {entity.get('description', 'N/A')}")

print()

else:

print("Служба Ollama не запущена, пропуск примера извлечения объектов")

except Exception as e:

print(f"Ошибка в примере извлечения объектов: {e}")

def example_provider_comparison():

"""Пример сравнения поставщиков"""

print("\n=== Сравнение поставщиков ===")

providers_config = [

{

"name": "OpenAI GPT-4",

"provider": "openai",

"model": "gpt-4",

"api_key": "your-openai-api-key",

"pros": ["Высокое качество вывода", "Мощные способности понимания", "Стабильные услуги"],

"cons": ["Требуется API Key", "Оплата по использованию", "Требуется интернет-соединение"]

},

{

"name": "Ollama Llama2",

"provider": "ollama",

"model": "llama2",

"api_key": None,

"pros": ["Локальное развертывание", "Бесплатное использование", "Приватность данных", "Возможность работы в автономном режиме"],

"cons": ["Требуется локальная установка", "Высокие требования к оборудованию", "Качество вывода может быть ниже"]

}

]

for config in providers_config:

print(f"\n{config['name']}:")

print(f" Преимущества: {', '.join(config['pros'])}")

print(f" Недостатки: {', '.join(config['cons'])}")

try:

if config['provider'] == 'openai':

client = LLMClient.create_openai_client(

api_key=config['api_key'],

model_name=config['model']

)

else:

client = LLMClient.create_ollama_client(

model_name=config['model']

)

if client.test_connection():

print(f" Статус: ✅ Доступно")

else:

print(f" Статус: ❌ Недоступно")

except Exception as e:

print(f" Статус: ❌ Ошибка - {e}")

def main():

"""Главная функция"""

print("Пример использования унифицированного интерфейса клиента LLM\n")

# Запуск различных примеров

example_openai_usage()

example_openai_compatible_usage()

example_ollama_usage()

example_entity_extraction()

example_provider_comparison()

print("\n=== Рекомендации по использованию ===")

print("1. На этапе разработки и тестирования рекомендуется использовать Ollama (бесплатная, локальная)")

print("2. В производственной среде рекомендуется использовать OpenAI GPT-4 (более высокое качество)")

print("3. Для внутреннего корпоративного развертывания рассмотрите интерфейс совместимый с OpenAI")

print("4. Для сценариев с высокими требованиями к приватности данных используйте Ollama")

if __name__ == "__main__":

main()
