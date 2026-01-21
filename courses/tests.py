from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Course

User = get_user_model()


class CoursePermissionsTestCase(APITestCase):
    def setUp(self):
        self.password = 'Testpass123'
        self.owner = User.objects.create_user(
            email='owner@example.com',
            password=self.password,
        )
        self.other = User.objects.create_user(
            email='other@example.com',
            password=self.password,
        )
        self.moder = User.objects.create_user(
            email='moder@example.com',
            password=self.password,
        )
        moder_group, _ = Group.objects.get_or_create(name='moderators')
        moder_group.users = moder_group.user_set  # just to be explicit
        moder_group.user_set.add(self.moder)

        self.course = Course.objects.create(
            title='Test course',
            description='Description',
            owner=self.owner,
        )

    def auth(self, user):
        url = reverse('token_obtain_pair')
        data = {'email': user.email, 'password': self.password}
        resp = self.client.post(url, data, format='json')
        token = resp.data['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')

    def test_owner_can_update_and_delete_own_course(self):
        self.auth(self.owner)
        url = reverse('course-detail', args=[self.course.pk])
        resp = self.client.patch(url, {'title': 'Updated'}, format='json')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

        resp_del = self.client.delete(url)
        self.assertEqual(resp_del.status_code, status.HTTP_204_NO_CONTENT)

    def test_other_user_cannot_see_foreign_course(self):
        self.auth(self.other)
        url = reverse('course-detail', args=[self.course.pk])
        resp = self.client.get(url)
        # т.к. в queryset только свои курсы, будет 404
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)

    def test_moderator_can_update_but_not_create_or_delete(self):
        self.auth(self.moder)
        # может получить
        url = reverse('course-detail', args=[self.course.pk])
        resp_get = self.client.get(url)
        self.assertEqual(resp_get.status_code, status.HTTP_200_OK)

        # может обновить
        resp_patch = self.client.patch(url, {'title': 'Moder updated'}, format='json')
        self.assertEqual(resp_patch.status_code, status.HTTP_200_OK)

        # не может удалить
        resp_del = self.client.delete(url)
        self.assertEqual(resp_del.status_code, status.HTTP_403_FORBIDDEN)

        # не может создать
        url_list = reverse('course-list')
        resp_create = self.client.post(url_list, {'title': 'New', 'description': 'Desc'}, format='json')
        self.assertEqual(resp_create.status_code, status.HTTP_403_FORBIDDEN)
