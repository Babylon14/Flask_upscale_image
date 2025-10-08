#!/bin/bash

# Скрипт для быстрого запуска сервиса апскейлинга изображений

echo "🚀 Запуск сервиса апскейлинга изображений"
echo "========================================"

# Проверяем наличие Docker
if ! command -v docker &> /dev/null; then
    echo "❌ Docker не установлен. Пожалуйста, установите Docker."
    exit 1
fi

# Проверяем наличие Docker Compose
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose не установлен. Пожалуйста, установите Docker Compose."
    exit 1
fi

# Останавливаем существующие контейнеры
echo "🛑 Остановка существующих контейнеров..."
docker-compose down

# Собираем и запускаем сервисы
echo "🔨 Сборка и запуск сервисов..."
docker-compose up --build -d

# Ждем запуска сервисов
echo "⏳ Ожидание запуска сервисов..."
sleep 10

# Проверяем статус сервисов
echo "📊 Статус сервисов:"
docker-compose ps

# Проверяем здоровье API
echo "🏥 Проверка здоровья API..."
if curl -s http://localhost:5000/health > /dev/null; then
    echo "✅ API работает!"
    echo ""
    echo "🌐 Сервис доступен по адресу: http://localhost:5000"
    echo "📖 Документация API:"
    echo "   POST /upscale - загрузка изображения"
    echo "   GET /tasks/<task_id> - статус задачи"
    echo "   GET /processed/<filename> - скачивание файла"
    echo "   GET /health - проверка здоровья"
    echo ""
    echo "🧪 Для тестирования запустите:"
    echo "   python test_api.py"
    echo ""
    echo "📋 Логи сервисов:"
    echo "   docker-compose logs -f"
    echo ""
    echo "🛑 Для остановки сервисов:"
    echo "   docker-compose down"
else
    echo "❌ API не отвечает. Проверьте логи:"
    echo "   docker-compose logs"
    exit 1
fi
