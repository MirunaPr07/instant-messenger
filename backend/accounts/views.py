from django.contrib.auth import authenticate
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.db.models import Q
from notifications.models import Notification
from django.utils import timezone

from .models import Profile, FriendRequest
from .serializers import (
    RegisterSerializer,
    ProfileSerializer,
    UserSearchSerializer,
    FriendRequestSerializer,
    FriendSerializer,
    StatusSerializer,
)


@api_view(["POST"])
@permission_classes([AllowAny])
def register(request):
    serializer = RegisterSerializer(data=request.data)

    if serializer.is_valid():
        user = serializer.save()
        token, created = Token.objects.get_or_create(user=user)

        return Response(
            {
                "message": "Cont creat cu succes.",
                "token": token.key,
            },
            status=status.HTTP_201_CREATED
        )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(["POST"])
@permission_classes([AllowAny])
def login(request):
    email = request.data.get("email")
    password = request.data.get("password")

    user = authenticate(username=email, password=password)

    if user is None:
        return Response(
            {"error": "Credențiale invalide."},
            status=status.HTTP_400_BAD_REQUEST
        )

    token, created = Token.objects.get_or_create(user=user)

    return Response({
        "message": "Autentificare reușită.",
        "token": token.key,
    })


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me(request):
    serializer = ProfileSerializer(request.user.profile)
    return Response(serializer.data)

@api_view(["GET", "PUT"])
@permission_classes([IsAuthenticated])
def profile_detail(request):
    profile = request.user.profile

    if request.method == "GET":
        serializer = ProfileSerializer(profile)
        return Response(serializer.data)

    if request.method == "PUT":
        serializer = ProfileSerializer(
            profile,
            data=request.data,
            partial=True,
            context={"request": request}
        )

        if serializer.is_valid():
            serializer.save()
            return Response({
                "message": "Profil actualizat cu succes.",
                "profile": serializer.data
            })

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def search_users(request):
    query = request.GET.get("q", "").strip()

    if not query:
        return Response([])

    profiles = Profile.objects.filter(
        Q(username__icontains=query) |
        Q(full_name__icontains=query) |
        Q(institution__name__icontains=query)
    ).exclude(user=request.user)

    serializer = UserSearchSerializer(profiles, many=True)
    return Response(serializer.data)

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def send_friend_request(request):
    receiver_username = request.data.get("username")

    if not receiver_username:
        return Response(
            {"error": "Username-ul destinatarului este obligatoriu."},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        receiver_profile = Profile.objects.get(username=receiver_username)
    except Profile.DoesNotExist:
        return Response(
            {"error": "Utilizatorul nu există."},
            status=status.HTTP_404_NOT_FOUND
        )

    receiver = receiver_profile.user
    sender = request.user

    if receiver == sender:
        return Response(
            {"error": "Nu îți poți trimite cerere de prietenie ție."},
            status=status.HTTP_400_BAD_REQUEST
        )

    existing_request = FriendRequest.objects.filter(
        sender=sender,
        receiver=receiver
    ).first()

    reverse_request = FriendRequest.objects.filter(
        sender=receiver,
        receiver=sender
    ).first()

    if existing_request:
        return Response(
            {"error": "Cererea de prietenie există deja."},
            status=status.HTTP_400_BAD_REQUEST
        )

    if reverse_request and reverse_request.status == "pending":
        return Response(
            {"error": "Acest utilizator ți-a trimis deja o cerere de prietenie."},
            status=status.HTTP_400_BAD_REQUEST
        )

    if reverse_request and reverse_request.status == "accepted":
        return Response(
            {"error": "Sunteți deja prieteni."},
            status=status.HTTP_400_BAD_REQUEST
        )

    friend_request = FriendRequest.objects.create(
        sender=sender,
        receiver=receiver
    )
    Notification.objects.create(
        recipient=receiver,
        actor=sender,
        type="friend_request",
        title="Cerere de prietenie nouă",
        body=f"{sender.profile.full_name} ți-a trimis o cerere de prietenie.",
        related_object_id=friend_request.id
    )

    serializer = FriendRequestSerializer(friend_request)

    return Response(
        {
            "message": "Cerere de prietenie trimisă.",
            "friend_request": serializer.data
        },
        status=status.HTTP_201_CREATED
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def list_friend_requests(request):
    requests = FriendRequest.objects.filter(
        receiver=request.user,
        status="pending"
    ).order_by("-created_at")

    serializer = FriendRequestSerializer(requests, many=True)
    return Response(serializer.data)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def accept_friend_request(request, request_id):
    try:
        friend_request = FriendRequest.objects.get(
            id=request_id,
            receiver=request.user,
            status="pending"
        )
    except FriendRequest.DoesNotExist:
        return Response(
            {"error": "Cererea de prietenie nu există."},
            status=status.HTTP_404_NOT_FOUND
        )

    friend_request.status = "accepted"
    friend_request.save()

    serializer = FriendRequestSerializer(friend_request)

    return Response({
        "message": "Cerere de prietenie acceptată.",
        "friend_request": serializer.data
    })


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def reject_friend_request(request, request_id):
    try:
        friend_request = FriendRequest.objects.get(
            id=request_id,
            receiver=request.user,
            status="pending"
        )
    except FriendRequest.DoesNotExist:
        return Response(
            {"error": "Cererea de prietenie nu există."},
            status=status.HTTP_404_NOT_FOUND
        )

    friend_request.status = "rejected"
    friend_request.save()

    serializer = FriendRequestSerializer(friend_request)

    return Response({
        "message": "Cerere de prietenie refuzată.",
        "friend_request": serializer.data
    })


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def list_friends(request):
    sent_accepted = FriendRequest.objects.filter(
        sender=request.user,
        status="accepted"
    ).values_list("receiver", flat=True)

    received_accepted = FriendRequest.objects.filter(
        receiver=request.user,
        status="accepted"
    ).values_list("sender", flat=True)

    friend_user_ids = list(sent_accepted) + list(received_accepted)

    friends = Profile.objects.filter(user_id__in=friend_user_ids)

    serializer = FriendSerializer(friends, many=True)
    return Response(serializer.data)

@api_view(["GET", "PUT"])
@permission_classes([IsAuthenticated])
def user_status(request):
    profile = request.user.profile

    if request.method == "GET":
        serializer = StatusSerializer(profile)
        return Response(serializer.data)

    if request.method == "PUT":
        serializer = StatusSerializer(
            profile,
            data=request.data,
            partial=True
        )

        if serializer.is_valid():
            serializer.save()
            return Response({
                "message": "Status actualizat cu succes.",
                "status": serializer.data
            })

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def set_available(request):
    profile = request.user.profile
    profile.status = "available"
    profile.save()

    return Response({
        "message": "Status setat la available.",
        "status": profile.status,
        "last_seen": profile.last_seen
    })


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def set_away(request):
    profile = request.user.profile
    profile.status = "away"
    profile.last_seen = timezone.now()
    profile.save()

    return Response({
        "message": "Status setat la away.",
        "status": profile.status,
        "last_seen": profile.last_seen
    })