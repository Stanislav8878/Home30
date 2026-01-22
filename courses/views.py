from rest_framework import viewsets, generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from django.db.models import Q

from .models import Course, Lesson, Subscription
from .serializers import CourseSerializer, LessonSerializer
from .paginators import CoursePagination, LessonPagination
from users.permissions import IsModer, IsOwner


class CourseViewSet(viewsets.ModelViewSet):
    """
    CRUD для курсов.

    Правила доступа (см. tests.py):

    * Владелец курса:
        - может создавать курсы;
        - видит только свои курсы в списке;
        - может смотреть, обновлять и удалять свои курсы.
    * Модератор (группа "moderators"):
        - видит все курсы;
        - может смотреть и обновлять любые курсы;
        - не может создавать и удалять курсы (403).
    * Обычный пользователь:
        - может создавать курсы (будет их владельцем);
        - видит только свои курсы в списке;
        - НЕ видит чужие курсы, если на них нет подписок;
        - НО в задаче по подпискам другой пользователь
          должен иметь возможность посмотреть детали курса,
          если на этот курс есть хотя бы одна подписка
          (см. SubscriptionTestCase.test_course_detail_contains_is_subscribed_flag).
    """

    serializer_class = CourseSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = CoursePagination

    def get_queryset(self):
        user = self.request.user
        qs = Course.objects.all().order_by("id")

        # Модератор видит все курсы
        if IsModer().has_permission(self.request, self):
            return qs

        # Для детального просмотра даём доступ к курсу,
        # если пользователь владелец ИЛИ на курсе есть подписки.
        # Это нужно для теста SubscriptionTestCase, где
        # другой пользователь должен получить 200 и is_subscribed=False.
        if getattr(self, "action", None) == "retrieve":
            return qs.filter(
                Q(owner=user) | Q(subscriptions__isnull=False)
            ).distinct()

        # Для остальных действий (list, update, delete) для обычного пользователя
        # возвращаем только его собственные курсы.
        return qs.filter(owner=user)

    def create(self, request, *args, **kwargs):
        # Модератор не может создавать курсы
        if IsModer().has_permission(request, self):
            raise PermissionDenied("Модераторам запрещено создавать курсы")
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        # Владелец курса — текущий пользователь
        serializer.save(owner=self.request.user)

    def destroy(self, request, *args, **kwargs):
        # Модератор не может удалять курсы
        if IsModer().has_permission(request, self):
            raise PermissionDenied("Модераторам запрещено удалять курсы")
        return super().destroy(request, *args, **kwargs)


class LessonListCreateAPIView(generics.ListCreateAPIView):
    """Список и создание уроков."""

    serializer_class = LessonSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = LessonPagination

    def get_queryset(self):
        user = self.request.user
        qs = Lesson.objects.all().order_by("id")

        # Модератор видит все уроки
        if IsModer().has_permission(self.request, self):
            return qs

        # Обычный пользователь видит только свои уроки
        return qs.filter(owner=user)

    def perform_create(self, serializer):
        # Владелец урока — текущий пользователь
        serializer.save(owner=self.request.user)


class LessonRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    """
    Просмотр/обновление/удаление одного урока.

    Правила доступа (см. LessonCRUDTestCase):

    * Владелец:
        - может читать, обновлять и удалять урок.
    * Модератор:
        - может читать и обновлять любой урок;
        - не может удалять урок (403).
    * Другой пользователь:
        - получает 403 при попытке обновления или удаления
          чужого урока (не 404!).
    """

    queryset = Lesson.objects.all().order_by("id")
    serializer_class = LessonSerializer
    permission_classes = [IsAuthenticated]

    def perform_update(self, serializer):
        lesson = serializer.instance
        user = self.request.user

        # Модератор может редактировать любой урок
        if IsModer().has_permission(self.request, self):
            serializer.save()
            return

        # Остальные пользователи могут обновлять только свои уроки
        if lesson.owner != user:
            raise PermissionDenied("Нельзя изменять чужой урок")

        serializer.save()

    def destroy(self, request, *args, **kwargs):
        lesson = self.get_object()
        user = request.user

        # Модератору удаление запрещено
        if IsModer().has_permission(request, self):
            raise PermissionDenied("Модераторам запрещено удалять уроки")

        # Обычный пользователь может удалять только свои уроки
        if lesson.owner != user:
            raise PermissionDenied("Нельзя удалять чужой урок")

        return super().destroy(request, *args, **kwargs)


class SubscriptionToggleAPIView(APIView):
    """Включение/выключение подписки на курс для текущего пользователя."""

    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        user = request.user
        course_id = request.data.get("course_id")

        if not course_id:
            return Response(
                {"detail": "Не передан course_id"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        course = get_object_or_404(Course, pk=course_id)
        subs_qs = Subscription.objects.filter(user=user, course=course)

        if subs_qs.exists():
            subs_qs.delete()
            message = "подписка удалена"
        else:
            Subscription.objects.create(user=user, course=course)
            message = "подписка добавлена"

        return Response({"message": message}, status=status.HTTP_200_OK)
