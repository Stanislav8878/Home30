from rest_framework import serializers

from .models import User, Payment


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
        return PaymentSerializer(
            obj.payments.all().order_by('-payment_date'),
            many=True
        ).data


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
        )
