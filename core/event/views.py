from django.db.models import Exists, OuterRef
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Event, Seen
from .serializers import (
    EventCreateSerializer,
    EventDetailSerializer,
    EventListSerializer,
    SeenSerializer,
    WinnersSerializer,
)


# ──────────────────────────────────────────────
# Permission helpers
# ──────────────────────────────────────────────

class IsAdminUser(permissions.BasePermission):
    """Allow access only to users with admin role."""

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_admin_user


# ──────────────────────────────────────────────
# Event CRUD
# ──────────────────────────────────────────────

class EventListCreateView(generics.ListCreateAPIView):
    """
    GET  – list approved events (unseen first for the requesting user).
    POST – submit a new event (status defaults to 'pending').
    """

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return EventCreateSerializer
        return EventListSerializer

    def get_queryset(self):
        user = self.request.user
        qs = Event.objects.filter(status=Event.Status.APPROVED)

        # Annotate whether the current user has seen each event
        qs = qs.annotate(
            is_seen=Exists(
                Seen.objects.filter(user=user, event=OuterRef('pk'))
            )
        )
        # Unseen events first, then newest first
        return qs.order_by('is_seen', '-created_at')

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class EventDetailView(generics.RetrieveUpdateAPIView):
    """
    GET   – event detail (any authenticated user).
    PATCH – update own pending event.
    """

    def get_serializer_class(self):
        if self.request.method in ('PATCH', 'PUT'):
            return EventCreateSerializer
        return EventDetailSerializer

    def get_queryset(self):
        return Event.objects.all()

    def perform_update(self, serializer):
        event = self.get_object()
        if event.created_by != self.request.user:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied('You can only edit your own events.')
        if event.status != Event.Status.PENDING:
            from rest_framework.exceptions import ValidationError
            raise ValidationError('Only pending events can be edited.')
        serializer.save()


# ──────────────────────────────────────────────
# Admin-only actions
# ──────────────────────────────────────────────

class PendingEventsView(generics.ListAPIView):
    """List all pending events (admin only)."""

    serializer_class = EventListSerializer
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        user = self.request.user
        qs = Event.objects.filter(status=Event.Status.PENDING)
        qs = qs.annotate(
            is_seen=Exists(
                Seen.objects.filter(user=user, event=OuterRef('pk'))
            )
        )
        return qs.order_by('-created_at')


class ApproveEventView(APIView):
    """Admin approves a pending event."""

    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        try:
            event = Event.objects.get(pk=pk)
        except Event.DoesNotExist:
            return Response(
                {'error': 'Event not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        if event.status != Event.Status.PENDING:
            return Response(
                {'error': 'Only pending events can be approved.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        event.status = Event.Status.APPROVED
        event.save(update_fields=['status', 'updated_at'])
        return Response({'status': 'approved'})


class RejectEventView(APIView):
    """Admin rejects a pending event."""

    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        try:
            event = Event.objects.get(pk=pk)
        except Event.DoesNotExist:
            return Response(
                {'error': 'Event not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        if event.status != Event.Status.PENDING:
            return Response(
                {'error': 'Only pending events can be rejected.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        event.status = Event.Status.REJECTED
        event.save(update_fields=['status', 'updated_at'])
        return Response({'status': 'rejected'})


class AddWinnersView(APIView):
    """Admin adds winners to a completed event."""

    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        try:
            event = Event.objects.get(pk=pk)
        except Event.DoesNotExist:
            return Response(
                {'error': 'Event not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = WinnersSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        event.winners = serializer.validated_data['winners']
        event.save(update_fields=['winners', 'updated_at'])
        return Response(EventDetailSerializer(event).data)


# ──────────────────────────────────────────────
# Seen tracking
# ──────────────────────────────────────────────

class MarkSeenView(APIView):
    """Mark an event as seen by the current user."""

    def post(self, request, pk):
        try:
            event = Event.objects.get(pk=pk)
        except Event.DoesNotExist:
            return Response(
                {'error': 'Event not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        _, created = Seen.objects.get_or_create(user=request.user, event=event)
        if created:
            return Response({'status': 'marked as seen'}, status=status.HTTP_201_CREATED)
        return Response({'status': 'already seen'})
