from rest_framework import serializers

from .models import User, Payment


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = (
            'id',
            'user',
            'payment_date',
            'course',
            'lesson',
            'amount',
            'payment_method',
            'payment_url',
            'status',
            'stripe_product_id',
            'stripe_price_id',
            'stripe_session_id',
        )
        read_only_fields = (
            'id',
            'user',
            'payment_date',
            'payment_url',
            'status',
            'stripe_product_id',
            'stripe_price_id',
            'stripe_session_id',
        )



class UserSerializer(serializers.ModelSerializer):
    payments = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            'id',
            'email',
            'phone',
            'city',
            'avatar',
            'is_active',
            'is_staff',
            'payments',
        )

    def get_payments(self, obj):
        """
        История платежей видна только владельцу профиля.
        Для чужих профилей возвращаем пустой список.
        """
        request = self.context.get('request')
        if not request or request.user != obj:
            return []
        return PaymentSerializer(
            obj.payments.all().order_by('-payment_date'),
            many=True
        ).data


class UserRegisterSerializer(serializers.ModelSerializer):
    """
    Сериализатор для регистрации пользователя.
    """
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = (
            'id',
            'email',
            'password',
            'phone',
            'city',
            'avatar',
        )

    def create(self, validated_data):
        password = validated_data.pop('password')
        # Используем кастомный менеджер create_user
        user = User.objects.create_user(
            password=password,
            **validated_data,
        )
        return user
