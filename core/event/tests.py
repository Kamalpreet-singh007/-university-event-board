from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from .models import Event, Seen

User = get_user_model()


class EventModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='student1', email='student1@college.edu', password='pass12345678', college_id='S001'
        )
        self.event = Event.objects.create(
            title='Hackathon',
            description='24-hour coding challenge',
            registration_link='https://example.com/register',
            registration_deadline=timezone.now() + timezone.timedelta(days=7),
            event_date=timezone.now() + timezone.timedelta(days=14),
            created_by=self.user,
        )

    def test_default_status_is_pending(self):
        self.assertEqual(self.event.status, Event.Status.PENDING)

    def test_str_representation(self):
        self.assertIn('Hackathon', str(self.event))


class EventAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.student = User.objects.create_user(
            username='student', email='student@college.edu', password='pass12345678', college_id='S100'
        )
        self.admin = User.objects.create_user(
            username='admin_user', email='admin@college.edu', password='pass12345678',
            college_id='A100', role='admin'
        )
        self.future = timezone.now() + timezone.timedelta(days=30)

    def _create_event(self, user=None):
        """Helper: create an event via API."""
        self.client.force_authenticate(user=user or self.student)
        return self.client.post('/api/events/', {
            'title': 'Code Sprint',
            'description': 'Quick coding contest',
            'registration_link': 'https://example.com/reg',
            'registration_deadline': self.future.isoformat(),
            'event_date': self.future.isoformat(),
        })

    def test_create_event_sets_pending(self):
        resp = self._create_event()
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        event = Event.objects.get(pk=resp.data['id'])
        self.assertEqual(event.status, Event.Status.PENDING)

    def test_list_shows_only_approved(self):
        """Newly-created (pending) event should NOT appear in the list."""
        self._create_event()
        self.client.force_authenticate(user=self.student)
        resp = self.client.get('/api/events/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data), 0)

    def test_admin_approve_flow(self):
        resp = self._create_event()
        event_id = resp.data['id']

        # Admin approves
        self.client.force_authenticate(user=self.admin)
        resp = self.client.post(f'/api/events/{event_id}/approve/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

        # Now appears in list
        self.client.force_authenticate(user=self.student)
        resp = self.client.get('/api/events/')
        self.assertEqual(len(resp.data), 1)

    def test_student_cannot_approve(self):
        resp = self._create_event()
        event_id = resp.data['id']

        self.client.force_authenticate(user=self.student)
        resp = self.client.post(f'/api/events/{event_id}/approve/')
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_reject(self):
        resp = self._create_event()
        event_id = resp.data['id']

        self.client.force_authenticate(user=self.admin)
        resp = self.client.post(f'/api/events/{event_id}/reject/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(Event.objects.get(pk=event_id).status, Event.Status.REJECTED)

    def test_add_winners(self):
        resp = self._create_event()
        event_id = resp.data['id']

        # Approve first
        self.client.force_authenticate(user=self.admin)
        self.client.post(f'/api/events/{event_id}/approve/')

        # Add winners
        resp = self.client.post(f'/api/events/{event_id}/winners/', {
            'winners': '1st: Alice, 2nd: Bob',
        })
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn('Alice', resp.data['winners'])

    def test_pending_list_admin_only(self):
        self._create_event()

        # Student cannot view pending list
        self.client.force_authenticate(user=self.student)
        resp = self.client.get('/api/events/pending/')
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

        # Admin can
        self.client.force_authenticate(user=self.admin)
        resp = self.client.get('/api/events/pending/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data), 1)


class SeenTrackingTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.student = User.objects.create_user(
            username='viewer', email='viewer@college.edu', password='pass12345678', college_id='V001'
        )
        self.admin = User.objects.create_user(
            username='approver', email='approver@college.edu', password='pass12345678',
            college_id='A001', role='admin'
        )
        future = timezone.now() + timezone.timedelta(days=30)
        self.event = Event.objects.create(
            title='Workshop',
            description='ML workshop',
            registration_link='https://example.com/ml',
            registration_deadline=future,
            event_date=future,
            created_by=self.student,
            status=Event.Status.APPROVED,
        )

    def test_mark_seen(self):
        self.client.force_authenticate(user=self.student)
        resp = self.client.post(f'/api/events/{self.event.pk}/seen/')
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            Seen.objects.filter(user=self.student, event=self.event).exists()
        )

    def test_mark_seen_idempotent(self):
        self.client.force_authenticate(user=self.student)
        self.client.post(f'/api/events/{self.event.pk}/seen/')
        resp = self.client.post(f'/api/events/{self.event.pk}/seen/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)  # already seen

    def test_unseen_events_first(self):
        """Unseen events should appear before seen events in the list."""
        future = timezone.now() + timezone.timedelta(days=30)
        event2 = Event.objects.create(
            title='Quiz',
            description='General quiz',
            registration_link='https://example.com/quiz',
            registration_deadline=future,
            event_date=future,
            created_by=self.student,
            status=Event.Status.APPROVED,
        )
        # Mark first event as seen
        Seen.objects.create(user=self.student, event=self.event)

        self.client.force_authenticate(user=self.student)
        resp = self.client.get('/api/events/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        # Unseen event (Quiz) should come first
        self.assertEqual(resp.data[0]['title'], 'Quiz')
        self.assertEqual(resp.data[1]['title'], 'Workshop')
