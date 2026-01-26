import os

from celery import Celery

# указываем Django-настройки
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery('config')

# берём настройки Celery из Django settings.py (по префиксу CELERY_)
app.config_from_object('django.conf:settings', namespace='CELERY')

# автоматически находим задачи в tasks.py всех приложений
app.autodiscover_tasks()


@app.task(bind=True)
def debug_task(self):
    print(f'Request: {self.request!r}')
