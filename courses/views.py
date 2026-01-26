from datetime import timedelta
from django.utils import timezone
from .tasks import send_course_update_email
from django.db.models import Q
from django.shortcuts import get_object_or_404

from rest_framework import viewsets, generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import PermissionDenied

from .models import Course, Lesson, Subscription
from .serializers import CourseSerializer, LessonSerializer
from .paginators import CoursePagination, LessonPagination
from users.permissions import IsModer, IsOwner



class CourseViewSet(viewsets.ModelViewSet):
    """
    CRUD для курсов.

    - Любой авторизованный пользователь может создавать свои курсы.
    - Редактировать / удалять курс может только владелец или модератор.
    - Обычный пользователь видит:
        * свои курсы (owner = user)
        * курсы, на которые он подписан (через Subscription)
    - Модератор видит все курсы.
    """

    queryset = Course.objects.all()
    serializer_class = CourseSerializer
    pagination_class = CoursePagination
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """
        Модераторы видят все курсы.
        Обычные пользователи — только свои и те, на которые подписаны.

        ВАЖНО:
        - при генерации схемы drf-yasg подставляет "фейковый" view
          с атрибутом swagger_fake_view = True и без нормального request.user.
        - для анонимного пользователя тоже ничего не возвращаем.
        """
        qs = super().get_queryset()

        # для drf-yasg (генерация схемы)
        if getattr(self, 'swagger_fake_view', False):
            return qs.none()

        user = self.request.user

        # защита от AnonymousUser
        if not user or not user.is_authenticated:
            return qs.none()

        # модератор видит всё
        if user.groups.filter(name='moderators').exists():
            return qs

        # обычный пользователь
        return qs.filter(
            Q(owner=user) | Q(subscriptions__user=user)
        ).distinct()

    def perform_update(self, serializer):
        course = self.get_object()
        user = self.request.user

        if not (
            user.groups.filter(name='moderators').exists()
            or course.owner == user
        ):
            raise PermissionDenied(
                'Редактировать курс может только владелец или модератор.'
            )

        updated_course = serializer.save()

        # Асинхронная рассылка писем подписчикам:
        send_course_update_email.delay(updated_course.id)

    def perform_destroy(self, instance):
        user = self.request.user

        if not (
            user.groups.filter(name='moderators').exists()
            or instance.owner == user
        ):
            raise PermissionDenied(
                'Удалить курс может только владелец или модератор.'
            )

        instance.delete()


class LessonListCreateAPIView(generics.ListCreateAPIView):
    """
    Список и создание уроков.

    - Модераторы видят все уроки.
    - Обычные пользователи видят только свои (owner = user).
    """

    queryset = Lesson.objects.all()
    serializer_class = LessonSerializer
    pagination_class = LessonPagination
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()

        if getattr(self, 'swagger_fake_view', False):
            return qs.none()

        user = self.request.user
        if not user or not user.is_authenticated:
            return qs.none()

        if user.groups.filter(name='moderators').exists():
            return qs

        return qs.filter(owner=user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class LessonRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    """
    Детальный просмотр, обновление и удаление урока.

    - Модератор может всё.
    - Обычный пользователь может работать только со своими уроками.
    """

    queryset = Lesson.objects.all()
    serializer_class = LessonSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()

        if getattr(self, 'swagger_fake_view', False):
            return qs.none()

        user = self.request.user
        if not user or not user.is_authenticated:
            return qs.none()

        if user.groups.filter(name='moderators').exists():
            return qs

        return qs.filter(owner=user)

    def perform_update(self, serializer):
        lesson = self.get_object()
        user = self.request.user
        course = lesson.course

        if not (
                user.groups.filter(name='moderators').exists()
                or lesson.owner == user
        ):
            raise PermissionDenied(
                'Редактировать урок может только владелец или модератор.'
            )

        # Время последнего обновления курса до изменений
        last_course_update = course.updated_at

        updated_lesson = serializer.save()

        now = timezone.now()
        should_notify = False

        # Если курс никогда не обновлялся или прошло >= 4 часов
        if not last_course_update or now - last_course_update >= timedelta(hours=4):
            should_notify = True

        # Обновляем время последнего обновления курса,
        # чтобы считать обновления уроков как обновление курса
        course.updated_at = now
        course.save(update_fields=['updated_at'])

        if should_notify:
            # Асинхронно отправляем уведомление подписчикам курса
            send_course_update_email.delay(course.id)

    def perform_destroy(self, instance):
        user = self.request.user

        if not (
            user.groups.filter(name='moderators').exists()
            or instance.owner == user
        ):
            raise PermissionDenied(
                'Удалить урок может только владелец или модератор.'
            )

        instance.delete()


class SubscriptionToggleAPIView(APIView):
    """
    Переключение подписки на курс:
    - если подписки не было — создаём;
    - если была — удаляем.

    Ожидает в теле запроса:
    {
        "course_id": <ID курса>
    }
    """

    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        user = request.us
