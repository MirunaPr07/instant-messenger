from django.contrib.auth.models import User
from django.db import models


class Conversation(models.Model):
    CONVERSATION_TYPES = [
        ("direct", "Direct"),
        ("group", "Group"),
    ]

    type = models.CharField(
        max_length=20,
        choices=CONVERSATION_TYPES,
        default="direct"
    )
    name = models.CharField(max_length=255, blank=True)
    participants = models.ManyToManyField(
        User,
        related_name="conversations"
    )
    owner = models.ForeignKey(
		User,
		on_delete=models.SET_NULL,
		null=True,
		blank=True,
		related_name="owned_conversations"
	)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        if self.type == "group" and self.name:
            return self.name
        return f"Conversation {self.id}"


class Message(models.Model):
    MESSAGE_TYPES = [
        ("text", "Text"),
        ("file", "File"),
    ]

    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name="messages"
    )
    sender = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="sent_messages"
    )
    content = models.TextField()
    type = models.CharField(
        max_length=20,
        choices=MESSAGE_TYPES,
        default="text"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.sender.email}: {self.content[:30]}"
    
class ChatFile(models.Model):
    message = models.OneToOneField(
        Message,
        on_delete=models.CASCADE,
        related_name="file"
    )
    original_name = models.CharField(max_length=255)
    file = models.FileField(upload_to="chat_files/")
    content_type = models.CharField(max_length=100, blank=True)
    size = models.PositiveIntegerField()
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.original_name