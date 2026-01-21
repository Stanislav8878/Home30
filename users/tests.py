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

    def test_registration(self):
        url = reverse('user_register')
        data = {
            'email': 'newuser@example.com',
            'password': 'NewPass1234',
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(email='newuser@example.com').exists())

    def test_jwt_login(self):
        url = reverse('token_obtain_pair')
        data = {
            'email': self.user.email,
            'password': self.password,
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)


class ProfilePermissionsTestCase(APITestCase):
    def setUp(self):
        self.password = 'Testpass123'
        self.user1 = User.objects.create_user(
            email='user1@example.com',
            password=self.password,
        )
        self.user2 = User.objects.create_user(
            email='user2@example.com',
            password=self.password,
        )

    def authenticate(self, user):
        url = reverse('token_obtain_pair')
        data = {'email': user.email, 'password': self.password}
        response = self.client.post(url, data, format='json')
        token = response.data['access']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')

    def test_user_can_see_other_profile_but_without_payments(self):
        self.authenticate(self.user1)
        url = reverse('user-detail', args=[self.user2.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('payments', response.data)
        self.assertEqual(response.data['payments'], [])  # нет истории платежей

    def test_user_can_update_only_own_profile(self):
        self.authenticate(self.user1)
        url = reverse('user-detail', args=[self.user2.pk])
        response = self.client.patch(url, {'city': 'New City'}, format='json')
        # нет прав на изменение чужого профиля
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
