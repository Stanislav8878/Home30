from urllib.parse import urlparse

from rest_framework import serializers


ALLOWED_VIDEO_HOSTS = (
    'youtube.com',
    'www.youtube.com',
    'youtu.be',
    'www.youtu.be',
)


def validate_youtube_url(value: str):
    """
    Разрешаем только ссылки на YouTube.
    Любые другие домены запрещены.
    """
    if not value:
        return value

    parsed = urlparse(value)
    domain = parsed.netloc.lower()

    if not any(domain.endswith(allowed) for allowed in ALLOWED_VIDEO_HOSTS):
        raise serializers.ValidationError('Разрешены только ссылки на видео с youtube.com.')

    return value
