from django.contrib.auth import get_user_model
from rest_framework.permissions import BasePermission

User = get_user_model()


class IsModer(BasePermission):
    """
    Пользователь является модератором (состоит в группе 'moderators').
    """

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and user.groups.filter(name='moderators').exists()
        )


class IsOwner(BasePermission):
    """
    Владелец объекта:
    - User: сам пользователь
    - Course / Lesson: поле owner
    - Payment: поле user
    """

    def has_object_permission(self, request, view, obj):
        user = request.user
        if not (user and user.is_authenticated):
            return False

        # Профиль пользователя
        if isinstance(obj, User):
            return obj == user

        # Объекты с owner
        owner = getattr(obj, 'owner', None)
        if owner is not None:
            return owner == user

        # Объекты с user (например Payment)
        obj_user = getattr(obj, 'user', None)
        if obj_user is not None:
            return obj_user == user

        return False
