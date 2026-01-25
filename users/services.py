import stripe
from django.conf import settings


stripe.api_key = settings.STRIPE_SECRET_KEY


def create_stripe_product(payment):
    """
    Создаём продукт в Stripe на основе платежа.
    В качестве названия используем название курса или урока.
    """
    if payment.course:
        name = payment.course.title
        description = f'Оплата курса #{payment.course_id}'
    elif payment.lesson:
        name = payment.lesson.title
        description = f'Оплата урока #{payment.lesson_id}'
    else:
        name = f'Платёж #{payment.pk}'
        description = 'Оплата без привязки к курсу или уроку'

    product = stripe.Product.create(
        name=name,
        description=description,
    )
    return product


def create_stripe_price(payment, product):
    """
    Создаём цену в Stripe для указанного продукта.
    Stripe принимает суммы в минимальных единицах валюты (копейки/центы),
    поэтому умножаем Decimal на 100 и приводим к int.
    """
    unit_amount = int(payment.amount * 100)

    price = stripe.Price.create(
        unit_amount=unit_amount,
        currency=settings.STRIPE_CURRENCY,
        product=product.id,
    )
    return price


def create_stripe_session(payment, price):
    """
    Создаём Checkout Session и получаем ссылку на оплату.
    """
    session = stripe.checkout.Session.create(
        payment_method_types=['card'],
        mode='payment',
        line_items=[
            {
                'price': price.id,
                'quantity': 1,
            }
        ],
        success_url=settings.STRIPE_SUCCESS_URL,
        cancel_url=settings.STRIPE_CANCEL_URL,
        client_reference_id=str(payment.pk),
    )
    return session


def retrieve_stripe_session(session_id: str):
    """
    Получение данных о сессии по её идентификатору.
    Используется для проверки статуса платежа.
    """
    return stripe.checkout.Session.retrieve(session_id)
