from rest_framework import viewsets, generics
from .models import Course, Lesson
from .serializers import CourseSerializer, LessonSerializer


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


class LessonListCreateAPIView(generics.ListCreateAPIView):
    """
    GET /courses/lessons/ - список уроков
    POST /courses/lessons/ - создание урока
    """
    queryset = Lesson.objects.all()
    serializer_class = LessonSerializer


class LessonRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET /courses/lessons/{id}/ - один урок
    PUT/PATCH /courses/lessons/{id}/ - обновление
    DELETE /courses/lessons/{id}/ - удаление
    """
    queryset = Lesson.objects.all()
    serializer_class = LessonSerializer
