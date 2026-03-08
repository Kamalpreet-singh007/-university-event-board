from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

User = get_user_model()


class UserRegistrationTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_register_success(self):
        resp = self.client.post('/api/users/register/', {
            'username': 'alice',
            'password': 'securepass123',
            'college_id': 'COL001',
            'email': 'alice@college.edu',
        })
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertIn('token', resp.data)
        self.assertEqual(resp.data['user']['username'], 'alice')
        self.assertEqual(resp.data['user']['role'], 'student')

    def test_register_duplicate_college_id(self):
        User.objects.create_user(
            username='bob', email='bob@college.edu', password='pass12345678', college_id='COL002'
        )
        resp = self.client.post('/api/users/register/', {
            'username': 'bob2',
            'password': 'securepass123',
            'college_id': 'COL002',
            'email': 'bob2@college.edu',
        })
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)


class UserAuthTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='charlie', password='testpass123',
            college_id='COL003', email='charlie@college.edu'
        )

    def test_login_success(self):
        resp = self.client.post('/api/users/login/', {
            'email': 'charlie@college.edu', 'password': 'testpass123',
        })
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn('token', resp.data)

    def test_login_wrong_password(self):
        resp = self.client.post('/api/users/login/', {
            'email': 'charlie@college.edu', 'password': 'wrongpass',
        })
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_profile_authenticated(self):
        self.client.force_authenticate(user=self.user)
        resp = self.client.get('/api/users/me/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data['username'], 'charlie')

    def test_profile_unauthenticated(self):
        resp = self.client.get('/api/users/me/')
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)
