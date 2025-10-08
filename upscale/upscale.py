import cv2
import numpy as np
from cv2 import dnn_superres
import os
from typing import Optional


class Upscaler:
    """Класс для апскейлинга изображений с загрузкой модели один раз"""
    
    def __init__(self, model_path: str = 'upscale/EDSR_x2.pb'):
        """
        Инициализация апскейлера с загрузкой модели
        
        :param model_path: путь к модели EDSR
        """
        self.scaler = dnn_superres.DnnSuperResImpl_create()
        self.scaler.readModel(model_path)
        self.scaler.setModel("edsr", 2)
    
    def upscale_from_bytes(self, image_bytes: bytes) -> bytes:
        """
        Апскейлинг изображения из байтов
        
        :param image_bytes: байты изображения
        :return: байты апскейленного изображения
        """
        # Декодируем изображение из байтов
        nparr = np.frombuffer(image_bytes, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if image is None:
            raise ValueError("Не удалось декодировать изображение")
        
        # Апскейлим изображение
        result = self.scaler.upsample(image)
        
        # Кодируем результат в байты
        _, encoded_img = cv2.imencode('.png', result)
        return encoded_img.tobytes()
    
    def upscale_from_path(self, input_path: str, output_path: str) -> None:
        """
        Апскейлинг изображения из файла (для обратной совместимости)
        
        :param input_path: путь к входному изображению
        :param output_path: путь к выходному файлу
        """
        image = cv2.imread(input_path)
        if image is None:
            raise ValueError(f"Не удалось загрузить изображение: {input_path}")
        
        result = self.scaler.upsample(image)
        cv2.imwrite(output_path, result)


# Глобальный экземпляр апскейлера
_upscaler: Optional[Upscaler] = None


def get_upscaler() -> Upscaler:
    """Получить глобальный экземпляр апскейлера"""
    global _upscaler
    if _upscaler is None:
        _upscaler = Upscaler()
    return _upscaler


def upscale_from_bytes(image_bytes: bytes) -> bytes:
    """
    Функция для апскейлинга изображения из байтов
    
    :param image_bytes: байты изображения
    :return: байты апскейленного изображения
    """
    upscaler = get_upscaler()
    return upscaler.upscale_from_bytes(image_bytes)


def upscale(input_path: str, output_path: str, model_path: str = 'upscale/EDSR_x2.pb') -> None:
    """
    Функция для обратной совместимости
    
    :param input_path: путь к изображению для апскейла
    :param output_path: путь к выходному файлу
    :param model_path: путь к ИИ модели (игнорируется, используется глобальный апскейлер)
    """
    upscaler = get_upscaler()
    upscaler.upscale_from_path(input_path, output_path)


def example():
    """Пример использования"""
    upscale('upscale/lama_300px.png', 'upscale/lama_600px.png')


if __name__ == '__main__':
    example()