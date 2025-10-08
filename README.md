# Flask Image Upscaling Service

Сервис для апскейлинга изображений на базе Flask, Celery и ИИ модели EDSR.

## Возможности

- Асинхронная обработка изображений с помощью Celery
- Поддержка различных форматов изображений (PNG, JPG, JPEG, GIF, BMP, TIFF)
- Обработка изображений в памяти без сохранения на диск
- Загрузка модели EDSR только один раз при запуске
- RESTful API с тремя эндпоинтами
- Docker контейнеризация
- Полное покрытие тестами

## API Эндпоинты

### POST /upscale
Загружает изображение для апскейлинга и возвращает ID задачи.

**Параметры:**
- `file`: файл изображения (multipart/form-data)

**Ответ:**
```json
{
    "task_id": "uuid-task-id",
    "status": "processing"
}
```

### GET /tasks/<task_id>
Возвращает статус задачи и ссылку на обработанный файл.

**Ответы:**

Задача в процессе:
```json
{
    "task_id": "uuid-task-id",
    "status": "processing"
}
```

Задача завершена:
```json
{
    "task_id": "uuid-task-id",
    "status": "completed",
    "download_url": "/processed/filename.png"
}
```

Задача завершилась с ошибкой:
```json
{
    "task_id": "uuid-task-id",
    "status": "failed",
    "error": "описание ошибки"
}
```

### GET /processed/<filename>
Возвращает обработанный файл изображения.

### GET /health
Проверка здоровья сервиса.

## Установка и запуск

### Локальная разработка

1. Установите зависимости:
```bash
uv sync
```

2. Запустите Redis:
```bash
docker run -d -p 6379:6379 redis:7-alpine
```

3. Запустите Celery worker:
```bash
uv run celery -A tasks worker --loglevel=info
```

4. Запустите Flask приложение:
```bash
uv run python app.py
```

### Docker Compose

1. Запустите все сервисы:
```bash
docker-compose up --build
```

Сервис будет доступен по адресу: http://localhost:5000

## Тестирование

Запустите тесты:
```bash
./run_tests.sh
```

Или вручную:
```bash
uv run pytest test_app.py -v
```

## Использование API

### Пример загрузки изображения

```bash
curl -X POST -F "file=@image.png" http://localhost:5000/upscale
```

### Пример проверки статуса задачи

```bash
curl http://localhost:5000/tasks/task-id
```

### Пример скачивания обработанного файла

```bash
curl -O http://localhost:5000/processed/filename.png
```

## Архитектура

- **Flask**: веб-фреймворк для API
- **Celery**: асинхронная обработка задач
- **Redis**: брокер сообщений и хранилище результатов
- **OpenCV**: обработка изображений и ИИ модель EDSR
- **Docker**: контейнеризация приложения

## Структура проекта

```
├── app.py              # Flask приложение
├── tasks.py            # Celery задачи
├── upscale/
│   ├── upscale.py      # Модуль апскейлинга
│   └── EDSR_x2.pb      # ИИ модель
├── test_app.py         # Тесты
├── Dockerfile          # Docker образ
├── docker-compose.yml  # Docker Compose конфигурация
└── pyproject.toml      # Зависимости Python
```

## Ограничения

- Максимальный размер файла: 16MB
- Поддерживаемые форматы: PNG, JPG, JPEG, GIF, BMP, TIFF
- Коэффициент апскейлинга: 2x (фиксированный для модели EDSR_x2)
