#!/bin/bash

# Скрипт для запуска тестов

echo "Запуск тестов для Flask API апскейлинга изображений..."

# Проверяем, установлен ли pytest
if ! command -v pytest &> /dev/null; then
    echo "Устанавливаем pytest..."
    uv add pytest pytest-flask pillow --dev
fi

# Запускаем тесты
echo "Запускаем тесты..."
uv run pytest test_app.py -v

echo "Тесты завершены!"
