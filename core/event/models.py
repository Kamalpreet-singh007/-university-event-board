from django.conf import settings
from django.db import models


class Event(models.Model):
    """An event submitted by a student, subject to admin approval."""

    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        APPROVED = 'approved', 'Approved'
        REJECTED = 'rejected', 'Rejected'

    title = models.CharField(max_length=255)
    description = models.TextField()
    registration_link = models.URLField()
    registration_deadline = models.DateTimeField()
    event_date = models.DateTimeField()
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_events',
    )
    image = models.ImageField(
        upload_to='event_images/',
        default='event_images/default.png',
        blank=True,
        help_text='Event banner/poster image',
    )
    winners = models.TextField(
        blank=True,
        default='',
        help_text='Winner details, filled after the event concludes',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} ({self.get_status_display()})"


class Seen(models.Model):
    """Tracks which users have viewed which events."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='seen_events',
    )
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name='seen_by',
    )
    seen_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'event'],
                name='unique_user_event_seen',
            ),
        ]

    def __str__(self):
        return f"{self.user.username} saw {self.event.title}"
