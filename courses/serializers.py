from rest_framework import serializers
from .models import Course, Lesson


class LessonSerializer(serializers.ModelSerializer):
    owner = serializers.ReadOnlyField(source='owner.email')

    class Meta:
        model = Lesson
        fields = ('id', 'course', 'title', 'description', 'preview', 'video_url', 'owner')


class CourseSerializer(serializers.ModelSerializer):
    # список уроков внутри курса (Задание 3)
    lessons = LessonSerializer(many=True, read_only=True)

    # количество уроков (Задание 1)
    lessons_count = serializers.SerializerMethodField()
    owner = serializers.ReadOnlyField(source='owner.email')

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
        )

    def get_lessons_count(self, obj):
        return obj.lessons.count()
