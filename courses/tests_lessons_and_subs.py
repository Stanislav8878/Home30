from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

from .models import Course, Lesson, Subscription
from .paginators import CourseLessonPagination

User = get_user_model()


class BaseTestCase(APITestCase):
    password = 'Testpass123'

    def create_user(self, email, is_moder=False):
        user = User.objects.create_user(email=email, password=self.password)
        if is_moder:
            moder_group, _ = Group.objects.get_or_create(name='moderators')
            moder_group.user_set.add(user)
        return user

    def authenticate(self, user):
        self.client.force_authenticate(user=user)


class LessonCRUDTestCase(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.owner = self.create_user('owner@example.com')
        self.moder = self.create_user('moder@example.com', is_moder=True)
        self.other = self.create_user('other@example.com')

        self.course = Course.objects.create(
            title='Test Course',
            description='Desc',
            owner=self.owner,
        )

        self.lesson = Lesson.objects.create(
            course=self.course,
            title='Lesson 1',
            description='L1',
            preview=None,
            video_url='https://www.youtube.com/watch?v=abc123',
            owner=self.owner,
        )

    def test_owner_can_create_lesson(self):
        self.authenticate(self.owner)
        url = reverse('courses:lesson-list')

        data = {
            'course': self.course.pk,
            'title': 'New Lesson',
            'description': 'New desc',
            'video_url': 'https://youtu.be/xyz123',
        }
        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['owner'], self.owner.email)
        self.assertEqual(response.data['course'], self.course.pk)

    def test_invalid_video_url_rejected(self):
        """
        Проверяем, что валидатор не пропускает не-youtube ссылку.
        """
        self.authenticate(self.owner)
        url = reverse('courses:lesson-list')

        data = {
            'course': self.course.pk,
            'title': 'Bad link',
            'description': 'Bad',
            'video_url': 'https://example.com/video',
        }
        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('video_url', response.data)

    def test_owner_can_update_and_delete_lesson(self):
        self.authenticate(self.owner)
        url = reverse('courses:lesson-detail', args=[self.lesson.pk])

        # PATCH
        resp_patch = self.client.patch(url, {'title': 'Updated Title'}, format='json')
        self.assertEqual(resp_patch.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_patch.data['title'], 'Updated Title')

        # DELETE
        resp_delete = self.client.delete(url)
        self.assertEqual(resp_delete.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Lesson.objects.filter(pk=self.lesson.pk).exists())

    def test_moder_can_view_and_update_but_not_delete(self):
        self.authenticate(self.moder)
        url = reverse('courses:lesson-detail', args=[self.lesson.pk])

        resp_get = self.client.get(url)
        self.assertEqual(resp_get.status_code, status.HTTP_200_OK)

        resp_patch = self.client.patch(url, {'title': 'Moder title'}, format='json')
        self.assertEqual(resp_patch.status_code, status.HTTP_200_OK)

        resp_delete = self.client.delete(url)
        self.assertEqual(resp_delete.status_code, status.HTTP_403_FORBIDDEN)

    def test_other_user_cannot_update_or_delete(self):
        self.authenticate(self.other)
        url = reverse('courses:lesson-detail', args=[self.lesson.pk])

        resp_patch = self.client.patch(url, {'title': 'Hack title'}, format='json')
        self.assertEqual(resp_patch.status_code, status.HTTP_403_FORBIDDEN)

        resp_delete = self.client.delete(url)
        self.assertEqual(resp_delete.status_code, status.HTTP_403_FORBIDDEN)

    def test_pagination_on_lesson_list(self):
        """
        Проверяем, что листинг уроков пагинируется.
        """
        # создадим больше уроков, чем page_size
        for i in range(CourseLessonPagination.page_size + 2):
            Lesson.objects.create(
                course=self.course,
                title=f'Extra {i}',
                description='...',
                preview=None,
                video_url='https://www.youtube.com/watch?v=zzz',
                owner=self.owner,
            )

        self.authenticate(self.owner)
        url = reverse('courses:lesson-list')
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # структура ответа PageNumberPagination
        self.assertIn('count', response.data)
        self.assertIn('results', response.data)

        # по умолчанию на странице не больше page_size объектов
        self.assertLessEqual(
            len(response.data['results']),
            CourseLessonPagination.page_size,
        )


class SubscriptionTestCase(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.user = self.create_user('user@example.com')
        self.other_user = self.create_user('other@example.com')

        self.course = Course.objects.create(
            title='Sub Course',
            description='Desc',
            owner=self.user,
        )

    def test_toggle_subscription_add_and_remove(self):
        self.authenticate(self.user)
        url = reverse('courses:course-subscription')

        # подписка создаётся
        resp_add = self.client.post(url, {'course_id': self.course.pk}, format='json')
        self.assertEqual(resp_add.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_add.data['message'], 'подписка добавлена')
        self.assertTrue(
            Subscription.objects.filter(user=self.user, course=self.course).exists()
        )

        # повторный вызов — подписка удаляется
        resp_del = self.client.post(url, {'course_id': self.course.pk}, format='json')
        self.assertEqual(resp_del.status_code, status.HTTP_200_OK)
        self.assertEqual(resp_del.data['message'], 'подписка удалена')
        self.assertFalse(
            Subscription.objects.filter(user=self.user, course=self.course).exists()
        )

    def test_course_detail_contains_is_subscribed_flag(self):
        """
        Проверяем поле is_subscribed в сериализаторе курса.
        """
        # подпишем пользователя
        Subscription.objects.create(user=self.user, course=self.course)

        self.authenticate(self.user)
        url = reverse('courses:course-detail', args=[self.course.pk])
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('is_subscribed', response.data)
        self.assertTrue(response.data['is_subscribed'])

        # другой пользователь, не подписан
        self.authenticate(self.other_user)
        response2 = self.client.get(url)
        self.assertEqual(response2.status_code, status.HTTP_200_OK)
        self.assertIn('is_subscribed', response2.data)
        self.assertFalse(response2.data['is_subscribed'])

    def test_pagination_on_course_list(self):
        """
        Проверяем пагинацию на списке курсов.
        """
        # создадим несколько курсов другого пользователя
        for i in range(CourseLessonPagination.page_size + 3):
            Course.objects.create(
                title=f'Extra Course {i}',
                description='...',
                owner=self.other_user,
            )

        # сделаем текущего пользователя модератором,
        # чтобы он видел все курсы
        moder_group, _ = Group.objects.get_or_create(name='moderators')
        moder_group.user_set.add(self.user)

        self.authenticate(self.user)
        url = reverse('courses:course-list')
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('count', response.data)
        self.assertIn('results', response.data)
        self.assertLessEqual(
            len(response.data['results']),
            CourseLessonPagination.page_size,
        )