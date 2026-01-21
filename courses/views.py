from rest_framework import viewsets, generics
from rest_framework.permissions import IsAuthenticated

from .models import Course, Lesson
from .serializers import CourseSerializer, LessonSerializer
from users.permissions import IsModer, IsOwner


class CourseViewSet(viewsets.ModelViewSet):
    """
    CRUD для курса:
    - list (GET /courses/courses/)
    - retrieve (GET /courses/courses/{id}/)
    - create (POST /courses/courses/)
    - update/partial_update (PUT/PATCH /courses/courses/{id}/)
    - destroy (DELETE /courses/courses/{id}/)
    """
    queryset = Course.objects.all()
    serializer_class = CourseSerializer

    def get_queryset(self):
        """
        Модераторы видят все курсы.
        Обычные пользователи видят только свои.
        """
        user = self.request.user
        qs = super().get_queryset()
        if user.is_authenticated and user.groups.filter(name='moderators').exists():
            return qs
        return qs.filter(owner=user)

    def get_permissions(self):
        """
        Разграничение прав:
        - create: только авторизованные НЕ модераторы (модератор не может создавать)
        - update/partial_update: владелец ИЛИ модератор
        - destroy: владелец, который НЕ модератор
        - list/retrieve: авторизованные, но по queryset видны только свои, либо все для модераторов
        """
        if self.action == 'create':
            permission_classes = [IsAuthenticated, ~IsModer]
        elif self.action in ['update', 'partial_update']:
            permission_classes = [IsAuthenticated, IsOwner | IsModer]
        elif self.action == 'destroy':
            permission_classes = [IsAuthenticated, ~IsModer, IsOwner]
        else:  # list, retrieve
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]

    def perform_create(self, serializer):
        """
        Автоматически привязываем курс к текущему пользователю.
        """
        serializer.save(owner=self.request.user)


class LessonListCreateAPIView(generics.ListCreateAPIView):
    """
    GET /courses/lessons/ - список уроков
    POST /courses/lessons/ - создание урока
    """
    queryset = Lesson.objects.all()
    serializer_class = LessonSerializer

    def get_queryset(self):
        user = self.request.user
        qs = super().get_queryset()
        if user.is_authenticated and user.groups.filter(name='moderators').exists():
            return qs
        return qs.filter(owner=user)

    def get_permissions(self):
        """
        - GET: любой авторизованный
        - POST: авторизованный НЕ модератор
        """
        if self.request.method == 'POST':
            permission_classes = [IsAuthenticated, ~IsModer]
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class LessonRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET /courses/lessons/{id}/ - один урок
    PUT/PATCH /courses/lessons/{id}/ - обновление
    DELETE /courses/lessons/{id}/ - удаление
    """
    queryset = Lesson.objects.all()
    serializer_class = LessonSerializer

    def get_queryset(self):
        user = self.request.user
        qs = super().get_queryset()
        if user.is_authenticated and user.groups.filter(name='moderators').exists():
            return qs
        return qs.filter(owner=user)

    def get_permissions(self):
        """
        - GET: владелец или модератор
        - PUT/PATCH: владелец или модератор
        - DELETE: только владелец и только если он НЕ модератор
        """
        if self.request.method == 'DELETE':
            permission_classes = [IsAuthenticated, ~IsModer, IsOwner]
        elif self.request.method in ['PUT', 'PATCH']:
            permission_classes = [IsAuthenticated, IsOwner | IsModer]
        else:  # GET
            permission_classes = [IsAuthenticated, IsOwner | IsModer]
        return [permission() for permission in permission_classes]
