from rest_framework import serializers

from accounts.serializers import UserSearchSerializer
from .models import ChatFile, Conversation, Message

class ChatFileSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    class Meta:
        model = ChatFile
        fields = [
            "id",
            "original_name",
            "url",
            "content_type",
            "size",
            "uploaded_at",
        ]

    def get_url(self, obj):
        request = self.context.get("request")

        if obj.file and request:
            return request.build_absolute_uri(obj.file.url)

        if obj.file:
            return obj.file.url

        return None


class MessageSerializer(serializers.ModelSerializer):
    sender = UserSearchSerializer(source="sender.profile", read_only=True)
    file = ChatFileSerializer(read_only=True)

    class Meta:
        model = Message
        fields = [
            "id",
            "conversation",
            "sender",
            "content",
            "type",
            "file",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "conversation",
            "sender",
            "type",
            "file",
            "created_at",
        ]


class ConversationSerializer(serializers.ModelSerializer):
    participants = UserSearchSerializer(
        source="participants.profile",
        many=True,
        read_only=True
    )
    owner = UserSearchSerializer(source="owner.profile", read_only=True)
    last_message = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = [
            "id",
            "type",
            "name",
            "participants",
            "owner",
            "created_at",
            "last_message",
        ]

    def get_last_message(self, obj):
        message = obj.messages.order_by("-created_at").first()

        if not message:
            return None

        return {
            "id": message.id,
            "content": message.content,
            "sender": message.sender.email,
            "created_at": message.created_at,
        }