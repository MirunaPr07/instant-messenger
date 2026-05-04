from rest_framework import serializers

from accounts.serializers import UserSearchSerializer
from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    actor = UserSearchSerializer(source="actor.profile", read_only=True)

    class Meta:
        model = Notification
        fields = [
            "id",
            "recipient",
            "actor",
            "type",
            "title",
            "body",
            "is_read",
            "related_object_id",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "recipient",
            "actor",
            "type",
            "title",
            "body",
            "is_read",
            "related_object_id",
            "created_at",
        ]