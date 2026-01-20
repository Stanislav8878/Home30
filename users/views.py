from rest_framework import viewsets
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import OrderingFilter

from .models import User, Payment
from .serializers import UserSerializer, PaymentSerializer


class UserViewSet(viewsets.ModelViewSet):
    """
    Эндпоинт для просмотра/редактирования профилей пользователей.
    Сейчас без авторизации и ограничений.
    """
    queryset = User.objects.all()
    serializer_class = UserSerializer


class PaymentViewSet(viewsets.ReadOnlyModelViewSet):
    """Список и детальный просмотр платежей."""

    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer

    filter_backends = (DjangoFilterBackend, OrderingFilter)

    # фильтрация по курсу/уроку и способу оплаты
    filterset_fields = ('course', 'lesson', 'payment_method')

    # сортировка по дате оплаты
    ordering_fields = ('payment_date',)
    ordering = ('-payment_date',)
