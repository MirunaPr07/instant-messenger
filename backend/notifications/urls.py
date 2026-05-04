from django.urls import path

from .views import (
    list_notifications,
    mark_notification_as_read,
    mark_all_notifications_as_read,
)

urlpatterns = [
    path("", list_notifications, name="list-notifications"),
    path("<int:notification_id>/read/", mark_notification_as_read, name="mark-notification-as-read"),
    path("read-all/", mark_all_notifications_as_read, name="mark-all-notifications-as-read"),
]