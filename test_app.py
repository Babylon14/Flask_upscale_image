"""
Тесты для API апскейлинга изображений
"""
import pytest
import io
import base64
from unittest.mock import patch, MagicMock
from PIL import Image
import json

from flask_upscale_image.app import app, allowed_file
from upscale.upscale import Upscaler, upscale_from_bytes


@pytest.fixture
def client():
    """Создает тестовый клиент Flask"""
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


@pytest.fixture
def sample_image():
    """Создает тестовое изображение"""
    img = Image.new('RGB', (100, 100), color='red')
    img_bytes = io.BytesIO()
    img.save(img_bytes, format='PNG')
    img_bytes.seek(0)
    return img_bytes.getvalue()


@pytest.fixture
def sample_image_file():
    """Создает файл тестового изображения"""
    img = Image.new('RGB', (100, 100), color='blue')
    img_bytes = io.BytesIO()
    img.save(img_bytes, format='PNG')
    img_bytes.seek(0)
    return (io.BytesIO(img_bytes.getvalue()), 'test.png')


class TestAllowedFile:
    """Тесты для функции проверки типов файлов"""
    
    def test_allowed_extensions(self):
        """Тест разрешенных расширений"""
        assert allowed_file('test.png') == True
        assert allowed_file('test.jpg') == True
        assert allowed_file('test.jpeg') == True
        assert allowed_file('test.gif') == True
        assert allowed_file('test.bmp') == True
        assert allowed_file('test.tiff') == True
    
    def test_disallowed_extensions(self):
        """Тест запрещенных расширений"""
        assert allowed_file('test.txt') == False
        assert allowed_file('test.pdf') == False
        assert allowed_file('test.doc') == False
    
    def test_case_insensitive(self):
        """Тест нечувствительности к регистру"""
        assert allowed_file('test.PNG') == True
        assert allowed_file('test.JPG') == True


class TestUpscaleAPI:
    """Тесты для API роутов"""
    
    def test_health_check(self, client):
        """Тест проверки здоровья сервиса"""
        response = client.get('/health')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'healthy'
    
    def test_upscale_no_file(self, client):
        """Тест POST /upscale без файла"""
        response = client.post('/upscale')
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
    
    def test_upscale_empty_filename(self, client):
        """Тест POST /upscale с пустым именем файла"""
        response = client.post('/upscale', data={'file': (io.BytesIO(b''), '')})
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
    
    def test_upscale_invalid_file_type(self, client):
        """Тест POST /upscale с неподдерживаемым типом файла"""
        response = client.post('/upscale', data={'file': (io.BytesIO(b'content'), 'test.txt')})
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
    
    @patch('app.upscale_image_task')
    def test_upscale_success(self, mock_task, client, sample_image_file):
        """Тест успешного POST /upscale"""
        mock_task.delay.return_value = MagicMock(id='test-task-id')
        
        response = client.post('/upscale', data={'file': sample_image_file})
        assert response.status_code == 202
        data = json.loads(response.data)
        assert data['task_id'] == 'test-task-id'
        assert data['status'] == 'processing'
    
    def test_get_task_status_not_found(self, client):
        """Тест GET /tasks/<task_id> для несуществующей задачи"""
        response = client.get('/tasks/nonexistent-task-id')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'pending'
    
    def test_get_processed_file_not_found(self, client):
        """Тест GET /processed/<filename> для несуществующего файла"""
        response = client.get('/processed/nonexistent-file.png')
        assert response.status_code == 404
        data = json.loads(response.data)
        assert 'error' in data


class TestUpscaler:
    """Тесты для класса Upscaler"""
    
    @patch('cv2.imdecode')
    @patch('cv2.imencode')
    def test_upscale_from_bytes_success(self, mock_encode, mock_decode):
        """Тест успешного апскейлинга из байтов"""
        # Мокаем OpenCV функции
        mock_decode.return_value = MagicMock()
        mock_encode.return_value = (True, MagicMock())
        mock_encode.return_value[1].tobytes.return_value = b'encoded_image_data'
        
        # Мокаем scaler
        with patch('upscale.upscale.dnn_superres.DnnSuperResImpl_create') as mock_scaler_class:
            mock_scaler = MagicMock()
            mock_scaler_class.return_value = mock_scaler
            mock_scaler.upsample.return_value = MagicMock()
            
            upscaler = Upscaler()
            result = upscaler.upscale_from_bytes(b'test_image_data')
            
            assert result == b'encoded_image_data'
            mock_decode.assert_called_once()
            mock_scaler.upsample.assert_called_once()
            mock_encode.assert_called_once()
    
    @patch('cv2.imdecode')
    def test_upscale_from_bytes_decode_error(self, mock_decode):
        """Тест ошибки декодирования изображения"""
        mock_decode.return_value = None
        
        with patch('upscale.upscale.dnn_superres.DnnSuperResImpl_create'):
            upscaler = Upscaler()
            
            with pytest.raises(ValueError, match="Не удалось декодировать изображение"):
                upscaler.upscale_from_bytes(b'invalid_image_data')


class TestUpscaleFromBytes:
    """Тесты для функции upscale_from_bytes"""
    
    @patch('upscale.upscale.get_upscaler')
    def test_upscale_from_bytes_function(self, mock_get_upscaler):
        """Тест функции upscale_from_bytes"""
        mock_upscaler = MagicMock()
        mock_upscaler.upscale_from_bytes.return_value = b'result'
        mock_get_upscaler.return_value = mock_upscaler
        
        result = upscale_from_bytes(b'test_data')
        
        assert result == b'result'
        mock_upscaler.upscale_from_bytes.assert_called_once_with(b'test_data')


if __name__ == '__main__':
    pytest.main([__file__])
