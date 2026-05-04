from django.contrib.auth.models import User
from rest_framework import serializers

from .models import ImportedEmail, Profile, FriendRequest


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    username = serializers.CharField(max_length=100)
    full_name = serializers.CharField(max_length=255)
    study_year = serializers.CharField(max_length=50, required=False, allow_blank=True)
    role = serializers.ChoiceField(
        choices=["student", "teacher"],
        default="student"
    )

    def validate_email(self, value):
        email = value.lower()

        if User.objects.filter(email=email).exists():
            raise serializers.ValidationError("Cont deja existent.")

        if not ImportedEmail.objects.filter(email=email).exists():
            raise serializers.ValidationError("Email instituțional invalid.")

        return email

    def validate_username(self, value):
        if Profile.objects.filter(username=value).exists():
            raise serializers.ValidationError("Username indisponibil.")
        return value

    def create(self, validated_data):
        email = validated_data["email"]
        password = validated_data["password"]

        imported_email = ImportedEmail.objects.get(email=email)

        user = User.objects.create_user(
            username=email,
            email=email,
            password=password
        )

        Profile.objects.create(
            user=user,
            username=validated_data["username"],
            full_name=validated_data["full_name"],
            institution=imported_email.institution,
            study_year=validated_data.get("study_year", ""),
            role=validated_data.get("role", "student"),
        )

        return user


class ProfileSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)
    institution = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Profile
        fields = [
            "email",
            "username",
            "full_name",
            "institution",
            "study_year",
            "role",
            "profile_picture",
            "status",
            "last_seen",
        ]
        read_only_fields = [
            "email",
            "institution",
            "role",
            "status",
            "last_seen",
        ]

    def validate_username(self, value):
        user = self.context["request"].user

        if Profile.objects.exclude(user=user).filter(username=value).exists():
            raise serializers.ValidationError("Username indisponibil.")

        return value
    
class UserSearchSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)
    institution = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Profile
        fields = [
            "email",
            "username",
            "full_name",
            "institution",
            "study_year",
            "role",
            "profile_picture",
            "status",
            "last_seen",
        ]
        
class FriendRequestSerializer(serializers.ModelSerializer):
    sender = UserSearchSerializer(source="sender.profile", read_only=True)
    receiver = UserSearchSerializer(source="receiver.profile", read_only=True)

    class Meta:
        model = FriendRequest
        fields = [
            "id",
            "sender",
            "receiver",
            "status",
            "created_at",
        ]


class FriendSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)
    institution = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Profile
        fields = [
            "email",
            "username",
            "full_name",
            "institution",
            "study_year",
            "role",
            "profile_picture",
            "status",
            "last_seen",
        ]

class StatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profile
        fields = [
            "status",
            "last_seen",
        ]
        read_only_fields = [
            "last_seen",
        ]

    def validate_status(self, value):
        allowed_statuses = ["available", "away"]

        if value not in allowed_statuses:
            raise serializers.ValidationError(
                "Status invalid. Valorile permise sunt: available, away."
            )

        return value