from rest_framework import serializers

from .models import Course, Lesson, Subscription
from .validators import validate_youtube_url


class LessonSerializer(serializers.ModelSerializer):
    owner = serializers.ReadOnlyField(source='owner.email')
    video_url = serializers.URLField(validators=[validate_youtube_url])

    class Meta:
        model = Lesson
        fields = (
            'id',
            'course',
            'title',
            'description',
            'preview',
            'video_url',
            'owner',
        )


class CourseSerializer(serializers.ModelSerializer):
    lessons = LessonSerializer(many=True, read_only=True)
    lessons_count = serializers.SerializerMethodField()
    is_subscribed = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = (
            'id',
            'title',
            'preview',
            'description',
            'lessons_count',
            'lessons',
            'owner',
            'is_subscribed',
        )

    def get_lessons_count(self, obj):
        return obj.lessons.count()

    def get_is_subscribed(self, obj):
        """
        Возвращаем True/False в зависимости от того,
        подписан ли текущий пользователь на курс.
        """
        request = self.context.get('request')
        user = getattr(request, 'user', None)

        if not request or not user or not user.is_authenticated:
            return False

        return Subscription.objects.filter(user=user, course=obj).exists()
