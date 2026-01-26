from datetime import timedelta

from celery import shared_task
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.utils import timezone


@shared_task
def deactivate_inactive_users() -> str:
    """
    Периодическая задача: если пользователь не заходил больше месяца,
    блокируем его (is_active = False).

    Берём поле last_login и сравниваем с текущим временем.
    """
    User = get_user_model()
    cutoff = timezone.now() - timedelta(days=30)

    # Пользователи, которые активны, но давно не логинились
    inactive_qs = User.objects.filter(
        is_active=True
    ).filter(
        Q(last_login__lt=cutoff) | Q(last_login__isnull=True)
    )

    count = inactive_qs.update(is_active=False)

    return f'Deactivated {count} inactive users'
