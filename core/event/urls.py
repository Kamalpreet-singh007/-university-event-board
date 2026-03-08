from django.urls import path
from . import views

app_name = 'event'

urlpatterns = [
    # Public (authenticated) endpoints
    path('', views.EventListCreateView.as_view(), name='event-list-create'),
    path('<int:pk>/', views.EventDetailView.as_view(), name='event-detail'),
    path('<int:pk>/seen/', views.MarkSeenView.as_view(), name='event-seen'),

    # Admin-only endpoints
    path('pending/', views.PendingEventsView.as_view(), name='event-pending'),
    path('<int:pk>/approve/', views.ApproveEventView.as_view(), name='event-approve'),
    path('<int:pk>/reject/', views.RejectEventView.as_view(), name='event-reject'),
    path('<int:pk>/winners/', views.AddWinnersView.as_view(), name='event-winners'),
]
