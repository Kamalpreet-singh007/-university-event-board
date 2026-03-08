from rest_framework import serializers
from .models import Event, Seen


class EventCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating / updating events."""

    class Meta:
        model = Event
        fields = [
            'id', 'title', 'description', 'registration_link',
            'registration_deadline', 'event_date', 'image',
        ]
        read_only_fields = ['id']


class EventListSerializer(serializers.ModelSerializer):
    """Serializer for listing events (includes is_seen annotation)."""

    created_by_username = serializers.CharField(
        source='created_by.username', read_only=True
    )
    is_seen = serializers.BooleanField(read_only=True, default=False)

    class Meta:
        model = Event
        fields = [
            'id', 'title', 'description', 'registration_link',
            'registration_deadline', 'event_date', 'status',
            'created_by_username', 'is_seen', 'image', 'created_at',
        ]


class EventDetailSerializer(serializers.ModelSerializer):
    """Full event detail including winners."""

    created_by_username = serializers.CharField(
        source='created_by.username', read_only=True
    )

    class Meta:
        model = Event
        fields = [
            'id', 'title', 'description', 'registration_link',
            'registration_deadline', 'event_date', 'status',
            'created_by', 'created_by_username', 'winners',
            'image', 'created_at', 'updated_at',
        ]
        read_only_fields = [
            'id', 'status', 'created_by', 'created_by_username',
            'created_at', 'updated_at',
        ]


class WinnersSerializer(serializers.Serializer):
    """Serializer for adding winners to an event."""

    winners = serializers.CharField()


class SeenSerializer(serializers.ModelSerializer):
    """Serializer for the Seen model."""

    class Meta:
        model = Seen
        fields = ['id', 'user', 'event', 'seen_at']
        read_only_fields = ['id', 'user', 'seen_at']
