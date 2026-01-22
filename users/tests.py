from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.contrib.auth.models import Group

User = get_user_model()


class AuthTestCase(APITestCase):
    def setUp(self):
        self.password = 'Testpass123'
        self.user = User.objects.create_user(
            email='user@example.com',
            password=self.password,
        )

    def test_login_with_valid_credentials(self):
        url = reverse('token_obtain_pair')
        response = self.client.post(
            url,
            {'email': self.user.email, 'password': self.password},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)

    def test_login_with_invalid_credentials(self):
        url = reverse('token_obtain_pair')
        response = self.client.post(
            url,
            {'email': self.user.email, 'password': 'wrong'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class ProfilePermissionsTestCase(APITestCase):
    def setUp(self):
        self.password = 'Testpass123'
        self.user1 = User.objects.create_user(
            email='user1@example.com',
            password=self.password,
            city='City1',
        )
        self.user2 = User.objects.create_user(
            email='user2@example.com',
            password=self.password,
            city='City2',
        )

    def authenticate(self, user):
        self.client.force_authenticate(user=user)

    def test_user_can_see_own_profile_with_payments(self):
        self.authenticate(self.user1)
        url = reverse('users:user-detail', args=[self.user1.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('payments', response.data)

    def test_user_can_see_other_profile_but_without_payments(self):
        self.authenticate(self.user1)
        url = reverse('users:user-detail', args=[self.user2.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('payments', response.data)
        self.assertEqual(response.data['payments'], [])

    def test_user_can_update_only_own_profile(self):
        self.authenticate(self.user1)
        url = reverse('users:user-detail', args=[self.user2.pk])
        response = self.client.patch(url, {'city': 'New City'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
