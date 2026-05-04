from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Notification
from .serializers import NotificationSerializer


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def list_notifications(request):
    notifications = Notification.objects.filter(
        recipient=request.user
    ).order_by("-created_at")

    serializer = NotificationSerializer(notifications, many=True)

    unread_count = notifications.filter(is_read=False).count()

    return Response({
        "unread_count": unread_count,
        "notifications": serializer.data
    })


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def mark_notification_as_read(request, notification_id):
    try:
        notification = Notification.objects.get(
            id=notification_id,
            recipient=request.user
        )
    except Notification.DoesNotExist:
        return Response(
            {"error": "Notificarea nu există."},
            status=status.HTTP_404_NOT_FOUND
        )

    notification.is_read = True
    notification.save()

    serializer = NotificationSerializer(notification)

    return Response({
        "message": "Notificare marcată ca citită.",
        "notification": serializer.data
    })


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def mark_all_notifications_as_read(request):
    Notification.objects.filter(
        recipient=request.user,
        is_read=False
    ).update(is_read=True)

    return Response({
        "message": "Toate notificările au fost marcate ca citite."
    })