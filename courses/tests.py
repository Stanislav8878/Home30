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
        self.other_user = User.objects.create_user(
            email='other@example.com',
            password=self.password,
        )
        self.moderator = User.objects.create_user(
            email='moder@example.com',
            password=self.password,
        )

        # группа модераторов
        moder_group, _ = Group.objects.get_or_create(name='moderators')
        moder_group.user_set.add(self.moderator)

        # курс, который принадлежит owner
        self.course = Course.objects.create(
            title='Test course',
            description='Description',
            owner=self.owner,
        )

    def authenticate(self, user):
        self.client.force_authenticate(user=user)

    def test_owner_can_update_and_delete_own_course(self):
        self.authenticate(self.owner)
        url = reverse('courses:course-detail', args=[self.course.pk])

        # owner видит курс
        resp_get = self.client.get(url)
        self.assertEqual(resp_get.status_code, status.HTTP_200_OK)

        # owner может изменить
        resp_patch = self.client.patch(url, {'title': 'Updated'}, format='json')
        self.assertEqual(resp_patch.status_code, status.HTTP_200_OK)

        # owner может удалить
        resp_del = self.client.delete(url)
        self.assertEqual(resp_del.status_code, status.HTTP_204_NO_CONTENT)

    def test_other_user_cannot_see_foreign_course(self):
        self.authenticate(self.other_user)
        url = reverse('courses:course-detail', args=[self.course.pk])

        resp_get = self.client.get(url)
        # вьюха ограничивает доступ только владельцу и модератору
        self.assertEqual(resp_get.status_code, status.HTTP_404_NOT_FOUND)

    def test_moderator_can_update_but_not_create_or_delete(self):
        self.authenticate(self.moderator)
        url = reverse('courses:course-detail', args=[self.course.pk])

        # модератор видит курс
        resp_get = self.client.get(url)
        self.assertEqual(resp_get.status_code, status.HTTP_200_OK)

        # может обновить
        resp_patch = self.client.patch(url, {'title': 'Moder updated'}, format='json')
        self.assertEqual(resp_patch.status_code, status.HTTP_200_OK)

        # не может удалить
        resp_del = self.client.delete(url)
        self.assertEqual(resp_del.status_code, status.HTTP_403_FORBIDDEN)

        # не может создать
        url_list = reverse('courses:course-list')
        resp_create = self.client.post(
            url_list,
            {'title': 'New', 'description': 'Desc'},
            format='json',
        )
        self.assertEqual(resp_create.status_code, status.HTTP_403_FORBIDDEN)