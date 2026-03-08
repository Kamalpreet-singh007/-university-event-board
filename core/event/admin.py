from django.contrib import admin
from .models import Event, Seen


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ['title', 'status', 'created_by', 'event_date', 'created_at']
    list_filter = ['status', 'event_date']
    search_fields = ['title', 'description']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Seen)
class SeenAdmin(admin.ModelAdmin):
    list_display = ['user', 'event', 'seen_at']
    list_filter = ['seen_at']
