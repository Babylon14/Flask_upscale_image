import base64
import uuid
from celery import Celery
from flask_upscale_image.upscale.upscale import upscale_from_bytes


# Создаем экземпляр Celery
celery_app = Celery('upscale_tasks')

# Конфигурация Celery
celery_app.conf.update(
    broker_url='redis://localhost:6379/0',
    result_backend='redis://localhost:6379/1',
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
)

# Словарь для хранения результатов задач (в реальном проекте лучше использовать Redis)
task_results = {}


@celery_app.task(bind=True)
def upscale_image_task(self, image_data: str):
    """
    Задача для апскейлинга изображения
    
    :param image_data: base64 закодированные данные изображения
    :return: результат задачи
    """
    try:
        # Декодируем base64 данные
        image_bytes = base64.b64decode(image_data)
        
        # Апскейлим изображение
        upscaled_bytes = upscale_from_bytes(image_bytes)
        
        # Кодируем результат в base64
        upscaled_data = base64.b64encode(upscaled_bytes).decode('utf-8')
        
        # Генерируем уникальное имя файла
        filename = f"{uuid.uuid4()}.png"
        
        # Сохраняем результат
        result = {
            'status': 'completed',
            'filename': filename,
            'data': upscaled_data
        }
        
        task_results[self.request.id] = result
        
        return result
        
    except Exception as exc:
        # Обновляем статус задачи при ошибке
        self.update_state(
            state='FAILURE',
            meta={'error': str(exc)}
        )
        raise exc


def get_task_result(task_id: str):
    """
    Получить результат задачи
    
    :param task_id: ID задачи
    :return: результат задачи или None
    """
    return task_results.get(task_id)
