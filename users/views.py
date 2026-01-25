from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import viewsets, generics, permissions, status
from rest_framework.filters import OrderingFilter
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied

from .models import User, Payment
from .serializers import UserSerializer, PaymentSerializer, UserRegisterSerializer
from .permissions import IsOwner, IsModer
from .services import (
    create_stripe_product,
    create_stripe_price,
    create_stripe_session,
    retrieve_stripe_session,
)


class UserViewSet(viewsets.ModelViewSet):
    """
    Эндпоинт для просмотра/редактирования профилей пользователей.

    - list / retrieve: только авторизованные.
    - update / partial_update / destroy: владелец или модератор.
    """

    queryset = User.objects.all()
    serializer_class = UserSerializer
    filter_backends = (OrderingFilter,)
    ordering_fields = ('email', 'id')
    ordering = ('id',)

    permission_classes = [permissions.IsAuthenticated]

    def perform_update(self, serializer):
        user = self.request.user
        instance = self.get_object()

        # модератор может редактировать любого, обычный пользователь — только себя
        if not (
            user.groups.filter(name='moderators').exists()
            or instance == user
        ):
            raise PermissionDenied(
                'Вы можете редактировать только свой профиль (или быть модератором).'
            )

        serializer.save()

    def perform_destroy(self, instance):
        user = self.request.user

        if not (
            user.groups.filter(name='moderators').exists()
            or instance == user
        ):
            raise PermissionDenied(
                'Вы можете удалить только свой профиль (или быть модератором).'
            )

        instance.delete()


class PaymentViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Список и детальный просмотр платежей.

    - Модераторы видят все платежи.
    - Обычные пользователи видят только свои платежи.
    """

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

        При генерации схемы и для анонима — возвращаем пустой queryset.
        """
        qs = super().get_queryset()

        if getattr(self, 'swagger_fake_view', False):
            return qs.none()

        user = self.request.user
        if not user or not user.is_authenticated:
            return qs.none()

        if user.groups.filter(name='moderators').exists():
            return qs

        return qs.filter(user=user)


class PaymentCreateAPIView(generics.CreateAPIView):
    """
    Создание платежа в нашей системе и сессии оплаты в Stripe.

    В ответ возвращаются данные платежа, включая ссылку на оплату (payment_url).
    """

    serializer_class = PaymentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        payment = serializer.save(user=self.request.user)

        # создаём сущности в Stripe
        product = create_stripe_product(payment)
        price = create_stripe_price(payment, product)
        session = create_stripe_session(payment, price)

        # сохраняем нужные поля в нашей модели
        payment.stripe_product_id = product.id
        payment.stripe_price_id = price.id
        payment.stripe_session_id = session.id
        payment.payment_url = session.url
        payment.status = session.get('payment_status', '')
        payment.save()


class PaymentStatusAPIView(generics.RetrieveAPIView):
    """
    Дополнительный эндпоинт для проверки статуса платежа в Stripe.

    GET /api/payments/<id>/status/
    """

    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """
        Ограничиваем платежи:
        - модератор видит все,
        - обычный пользователь — только свои.

        При генерации схемы и для анонима возвращаем пустой queryset.
        """
        qs = super().get_queryset()

        if getattr(self, 'swagger_fake_view', False):
            return qs.none()

        user = self.request.user
        if not user or not user.is_authenticated:
            return qs.none()

        if user.groups.filter(name='moderators').exists():
            return qs

        return qs.filter(user=user)

    def retrieve(self, request, *args, **kwargs):
        payment = self.get_object()
        if not payment.stripe_session_id:
            return Response(
                {'detail': 'Для этого платежа не создана Stripe-сессия.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        session = retrieve_stripe_session(payment.stripe_session_id)
        # payment_status: 'unpaid', 'paid', 'no_payment_required'
        payment.status = session.get('payment_status', '')
        payment.save(update_fields=['status'])

        return Response(
            {
                'id': payment.id,
                'status': payment.status,
                'payment_url': payment.payment_url,
            },
            status=status.HTTP_200_OK,
        )


class UserRegistrationAPIView(generics.CreateAPIView):
    """
    Регистрация нового пользователя.
    """

    serializer_class = UserRegisterSerializer
    permission_classes = [permissions.AllowAny]
