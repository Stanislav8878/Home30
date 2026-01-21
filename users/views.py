from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import viewsets, generics, permissions
from rest_framework.filters import OrderingFilter

from .models import User, Payment
from .serializers import UserSerializer, PaymentSerializer, UserRegisterSerializer
from .permissions import IsOwner, IsModer


class UserViewSet(viewsets.ModelViewSet):
    """
    Эндпоинт для просмотра/редактирования профилей пользователей.
    - list: только авторизованные (список пользователей, без чужих платежей)
    - retrieve: любой авторизованный может смотреть чужой профиль,
      но история платежей будет пустой.
    - update/partial_update: владелец или модератор
    - destroy: владелец или модератор (можно ужесточить до только модератора/админа)
    """
    queryset = User.objects.all()
    serializer_class = UserSerializer

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            permission_classes = [permissions.IsAuthenticated]
        elif self.action in ['update', 'partial_update', 'destroy']:
            permission_classes = [permissions.IsAuthenticated, IsOwner | IsModer]
        else:  # create через ViewSet — оставим только модераторам/админам
            permission_classes = [permissions.IsAuthenticated, IsModer]
        return [permission() for permission in permission_classes]


class UserRegistrationAPIView(generics.CreateAPIView):
    """
    Регистрация нового пользователя.
    Доступна всем (AllowAny).
    """
    serializer_class = UserRegisterSerializer
    permission_classes = [permissions.AllowAny]
    queryset = User.objects.all()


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

    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """
        Модераторы видят все платежи.
        Обычные пользователи видят только свои.
        """
        qs = super().get_queryset()
        user = self.request.user
        if user.groups.filter(name='moderators').exists():
            return qs
        return qs.filter(user=user)
