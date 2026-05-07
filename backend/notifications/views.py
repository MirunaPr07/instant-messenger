from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from firebase_app.auth_helpers import get_current_firebase_user
from firebase_app.firebase import get_firestore_db


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def list_notifications(request):
    current_user = get_current_firebase_user(request)

    if current_user is None:
        return Response(
            {"error": "Autentificare necesară."},
            status=status.HTTP_401_UNAUTHORIZED
        )

    db = get_firestore_db()

    docs = (
        db.collection("notifications")
        .where("recipient_id", "==", current_user["id"])
        .stream()
    )

    notifications = [doc.to_dict() for doc in docs]
    notifications.sort(key=lambda item: item.get("created_at", ""), reverse=True)

    unread_count = sum(
        1 for notification in notifications
        if notification.get("is_read") is False
    )

    return Response({
        "unread_count": unread_count,
        "notifications": notifications
    })


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def mark_notification_as_read(request, notification_id):
    current_user = get_current_firebase_user(request)

    if current_user is None:
        return Response(
            {"error": "Autentificare necesară."},
            status=status.HTTP_401_UNAUTHORIZED
        )

    db = get_firestore_db()

    notification_ref = db.collection("notifications").document(notification_id)
    notification_doc = notification_ref.get()

    if not notification_doc.exists:
        return Response(
            {"error": "Notificarea nu există."},
            status=status.HTTP_404_NOT_FOUND
        )

    notification = notification_doc.to_dict()

    if notification.get("recipient_id") != current_user["id"]:
        return Response(
            {"error": "Nu ai acces la această notificare."},
            status=status.HTTP_403_FORBIDDEN
        )

    notification_ref.update({
        "is_read": True
    })

    notification["is_read"] = True

    return Response({
        "message": "Notificare marcată ca citită.",
        "notification": notification
    })


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def mark_all_notifications_as_read(request):
    current_user = get_current_firebase_user(request)

    if current_user is None:
        return Response(
            {"error": "Autentificare necesară."},
            status=status.HTTP_401_UNAUTHORIZED
        )

    db = get_firestore_db()

    docs = (
        db.collection("notifications")
        .where("recipient_id", "==", current_user["id"])
        .where("is_read", "==", False)
        .stream()
    )

    updated_count = 0

    for doc in docs:
        doc.reference.update({
            "is_read": True
        })
        updated_count += 1

    return Response({
        "message": "Toate notificările au fost marcate ca citite.",
        "updated_count": updated_count
    })