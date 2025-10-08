from flask import Flask, request, jsonify
from flask.views import MethodView

import celery
from celery import Celery
from celery.result import AsyncResult


app_name = "app"
app = Flask(app_name)

celery_app = Celery(
    app_name,
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/1",
)
celery_app.conf.update(app.config)


class ContextTask(celery.Task):
    def __call__(self, *args, **kwargs):
        with app.app_context():
            return self.run(*args, **kwargs)

celery_app.Task = ContextTask


class Upscale(MethodView):
    """Класс Увеличение размера изображения"""
    
    def post(self):
        pass

    
    def get(self, task_id):
        pass


    def get_2(file):
        pass


upscale_view = Upscale("upscale")
app.add_url_rule("/upscale", view_func=upscale_view, methods=["POST"])
app.add_url_rule("/tasks/<string:task_id>", view_func=upscale_view, methods=["GET"])
app.add_url_rule("/processed/{file}", view_func=upscale_view, methods=["GET"])

