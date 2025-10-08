import base64
import os
from flask import Flask, request, jsonify, send_file
from flask.views import MethodView
from werkzeug.utils import secure_filename
from flask_upscale_image.tasks import upscale_image_task, get_task_result, task_results
import io
import uuid

app = Flask(__name__)

# Конфигурация
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB максимальный размер файла
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'tiff'}



def allowed_file(filename):
    """Проверяет, разрешен ли тип файла"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


class UpscaleView(MethodView):
    """Класс для обработки запросов апскейлинга"""
    
    def post(self):
        """
        POST /upscale
        Принимает файл с изображением и возвращает id задачи
        """
        # Проверяем, есть ли файл в запросе
        if 'file' not in request.files:
            return jsonify({'error': 'Файл не найден в запросе'}), 400
        
        file = request.files['file']
        
        # Проверяем, что файл выбран
        if file.filename == '':
            return jsonify({'error': 'Файл не выбран'}), 400
        
        # Проверяем тип файла
        if not allowed_file(file.filename):
            return jsonify({'error': 'Неподдерживаемый тип файла'}), 400
        
        try:
            # Читаем файл в байты
            file_data = file.read()
            
            # Кодируем в base64 для передачи в Celery
            image_data = base64.b64encode(file_data).decode('utf-8')
            
            # Запускаем задачу апскейлинга
            task = upscale_image_task.delay(image_data)
            
            return jsonify({
                'task_id': task.id,
                'status': 'processing'
            }), 202
            
        except Exception as e:
            return jsonify({'error': f'Ошибка при обработке файла: {str(e)}'}), 500
    
    def get(self, task_id):
        """
        GET /tasks/<task_id>
        Возвращает статус задачи и ссылку на обработанный файл, если задача выполнена
        """
        if not task_id:
            return jsonify({'error': 'ID задачи не указан'}), 400
        
        # Получаем результат задачи
        result = get_task_result(task_id)
        
        if result is None:
            # Проверяем статус задачи в Celery
            task = upscale_image_task.AsyncResult(task_id)
            
            if task.state == 'PENDING':
                response = {
                    'task_id': task_id,
                    'status': 'pending'
                }
            elif task.state == 'PROGRESS':
                response = {
                    'task_id': task_id,
                    'status': 'processing',
                    'progress': task.info.get('progress', 0)
                }
            elif task.state == 'FAILURE':
                response = {
                    'task_id': task_id,
                    'status': 'failed',
                    'error': str(task.info)
                }
            else:
                response = {
                    'task_id': task_id,
                    'status': 'unknown'
                }
        else:
            # Задача завершена
            response = {
                'task_id': task_id,
                'status': 'completed',
                'download_url': f'/processed/{result["filename"]}'
            }
        
        return jsonify(response)


def get_processed_file(filename):
    """
    GET /processed/{file}
    Возвращает обработанный файл
    """
    if not filename:
        return jsonify({'error': 'Имя файла не указано'}), 400
    
    # Ищем файл в результатах задач
    for task_id, result in task_results.items():
        if result.get('filename') == filename:
            try:
                # Декодируем base64 данные
                file_data = base64.b64decode(result['data'])
                
                # Создаем BytesIO объект для отправки файла
                file_obj = io.BytesIO(file_data)
                
                return send_file(
                    file_obj,
                    mimetype='image/png',
                    as_attachment=True,
                    download_name=filename
                )
            except Exception as e:
                return jsonify({'error': f'Ошибка при получении файла: {str(e)}'}), 500
    
    return jsonify({'error': 'Файл не найден'}), 404


# Регистрируем роуты
upscale_view = UpscaleView.as_view('upscale')
app.add_url_rule('/upscale', view_func=upscale_view, methods=['POST'])
app.add_url_rule('/tasks/<string:task_id>', view_func=upscale_view, methods=['GET'])
app.add_url_rule('/processed/<string:filename>', view_func=get_processed_file, methods=['GET'])


@app.route('/health', methods=['GET'])
def health_check():
    """Проверка здоровья сервиса"""
    return jsonify({'status': 'healthy'}), 200


@app.errorhandler(413)
def too_large(e):
    """Обработчик ошибки слишком большого файла"""
    return jsonify({'error': 'Файл слишком большой'}), 413


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

