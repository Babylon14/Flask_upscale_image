#!/usr/bin/env python3
"""
Демонстрационный скрипт для тестирования API апскейлинга изображений
"""
import requests
import time
import sys
import os
from pathlib import Path


def test_api():
    """Тестирует все эндпоинты API"""
    base_url = "http://localhost:5000"
    
    print("🚀 Тестирование API апскейлинга изображений")
    print("=" * 50)
    
    # 1. Проверка здоровья сервиса
    print("\n1. Проверка здоровья сервиса...")
    try:
        response = requests.get(f"{base_url}/health")
        if response.status_code == 200:
            print("✅ Сервис работает")
            print(f"   Ответ: {response.json()}")
        else:
            print(f"❌ Ошибка: {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ Не удается подключиться к сервису. Убедитесь, что он запущен.")
        return False
    
    # 2. Проверка наличия тестового изображения
    test_image_path = Path("upscale/lama_300px.png")
    if not test_image_path.exists():
        print(f"❌ Тестовое изображение не найдено: {test_image_path}")
        print("   Создайте тестовое изображение или укажите путь к существующему")
        return False
    
    # 3. Загрузка изображения
    print(f"\n2. Загрузка изображения: {test_image_path}")
    try:
        with open(test_image_path, 'rb') as f:
            files = {'file': f}
            response = requests.post(f"{base_url}/upscale", files=files)
        
        if response.status_code == 202:
            task_data = response.json()
            task_id = task_data['task_id']
            print(f"✅ Изображение загружено")
            print(f"   Task ID: {task_id}")
            print(f"   Статус: {task_data['status']}")
        else:
            print(f"❌ Ошибка загрузки: {response.status_code}")
            print(f"   Ответ: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Ошибка при загрузке файла: {e}")
        return False
    
    # 4. Мониторинг статуса задачи
    print(f"\n3. Мониторинг статуса задачи...")
    max_attempts = 30  # Максимум 30 попыток (30 секунд)
    attempt = 0
    
    while attempt < max_attempts:
        try:
            response = requests.get(f"{base_url}/tasks/{task_id}")
            if response.status_code == 200:
                task_status = response.json()
                status = task_status['status']
                
                print(f"   Попытка {attempt + 1}: {status}")
                
                if status == 'completed':
                    print("✅ Задача завершена!")
                    download_url = task_status.get('download_url')
                    if download_url:
                        print(f"   Ссылка для скачивания: {base_url}{download_url}")
                    
                    # 5. Скачивание обработанного файла
                    print(f"\n4. Скачивание обработанного файла...")
                    try:
                        filename = download_url.split('/')[-1]
                        response = requests.get(f"{base_url}{download_url}")
                        
                        if response.status_code == 200:
                            output_path = f"upscaled_{filename}"
                            with open(output_path, 'wb') as f:
                                f.write(response.content)
                            print(f"✅ Файл сохранен: {output_path}")
                            print(f"   Размер файла: {len(response.content)} байт")
                        else:
                            print(f"❌ Ошибка скачивания: {response.status_code}")
                    except Exception as e:
                        print(f"❌ Ошибка при скачивании файла: {e}")
                    
                    break
                elif status == 'failed':
                    print(f"❌ Задача завершилась с ошибкой")
                    error = task_status.get('error', 'Неизвестная ошибка')
                    print(f"   Ошибка: {error}")
                    return False
                else:
                    time.sleep(1)
                    attempt += 1
            else:
                print(f"❌ Ошибка проверки статуса: {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Ошибка при проверке статуса: {e}")
            return False
    
    if attempt >= max_attempts:
        print("❌ Превышено время ожидания выполнения задачи")
        return False
    
    print("\n🎉 Все тесты пройдены успешно!")
    return True


if __name__ == "__main__":
    success = test_api()
    sys.exit(0 if success else 1)
