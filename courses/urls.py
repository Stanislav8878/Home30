from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    CourseViewSet,
    LessonListCreateAPIView,
    LessonRetrieveUpdateDestroyAPIView,
    SubscriptionToggleAPIView,
)

app_name = 'courses'  # namespace

router = DefaultRouter()
router.register(r'courses', CourseViewSet, basename='course')

urlpatterns = [
    # ВАЖНО: сначала нестандартный URL для подписки, чтобы его не перехватил router
    path('courses/subscribe/', SubscriptionToggleAPIView.as_view(), name='course-subscription'),

    # Стандартные маршруты ViewSet'а
    path('', include(router.urls)),

    # CRUD для уроков
    path('lessons/', LessonListCreateAPIView.as_view(), name='lesson-list'),
    path('lessons/<int:pk>/', LessonRetrieveUpdateDestroyAPIView.as_view(), name='lesson-detail'),
]
