from rest_framework import viewsets
from .models import User
from .serializers import UserSerializer


class UserViewSet(viewsets.ModelViewSet):
    """
    Эндпоинт для просмотра/редактирования профилей пользователей.
    Сейчас без авторизации и ограничений.
    """
    queryset = User.objects.all()
    serializer_class = UserSerializer
