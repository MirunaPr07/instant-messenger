from django.contrib.auth.models import User
from django.db import models


class Institution(models.Model):
    name = models.CharField(max_length=255)
    email_domain = models.CharField(max_length=255, unique=True)

    def __str__(self):
        return self.name


class ImportedEmail(models.Model):
    email = models.EmailField(unique=True)
    institution = models.ForeignKey(
        Institution,
        on_delete=models.CASCADE,
        related_name="imported_emails"
    )

    def __str__(self):
        return self.email


class Profile(models.Model):
    ROLE_CHOICES = [
        ("student", "Elev/Student"),
        ("teacher", "Profesor"),
        ("admin", "Administrator"),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile"
    )
    username = models.CharField(max_length=100, unique=True)
    full_name = models.CharField(max_length=255)
    institution = models.ForeignKey(
        Institution,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="profiles"
    )
    study_year = models.CharField(max_length=50, blank=True)
    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default="student"
    )
    profile_picture = models.URLField(blank=True)
    status = models.CharField(max_length=20, default="available")
    last_seen = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.username
    
class FriendRequest(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("accepted", "Accepted"),
        ("rejected", "Rejected"),
    ]

    sender = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="sent_friend_requests"
    )
    receiver = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="received_friend_requests"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("sender", "receiver")

    def __str__(self):
        return f"{self.sender.email} -> {self.receiver.email} ({self.status})"