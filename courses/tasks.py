from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail

from .models import Course, Subscription


@shared_task
def send_course_update_email(course_id: int) -> str:
    """
    Асинхронная задача для рассылки уведомлений об обновлении материалов курса.
    Отправляет письмо всем пользователям, подписанным на этот курс.
    """
    try:
        course = Course.objects.get(pk=course_id)
    except Course.DoesNotExist:
        return f'Course {course_id} does not exist'

    subscriptions = Subscription.objects.filter(course=course).select_related('user')

    recipient_list = [
        sub.user.email
        for sub in subscriptions
        if sub.user.email
    ]

    if not recipient_list:
        return f'No subscribers for course {course_id}'

    subject = f'Обновление курса: {course.title}'
    message = (
        f'Материалы курса "{course.title}" были обновлены.\n\n'
        f'Зайдите на сайт, чтобы посмотреть новые материалы.'
    )

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=recipient_list,
        fail_silently=False,
    )

    return f'Sent course update email for course {course_id} to {len(recipient_list)} users'
