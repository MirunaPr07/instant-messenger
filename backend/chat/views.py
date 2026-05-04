import os
from django.conf import settings

from django.contrib.auth.models import User
from django.db.models import Q

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.models import FriendRequest, Profile
from .models import ChatFile, Conversation, Message
from .serializers import ConversationSerializer, MessageSerializer
from notifications.models import Notification


def are_friends(user1, user2):
    return FriendRequest.objects.filter(
        Q(sender=user1, receiver=user2, status="accepted") |
        Q(sender=user2, receiver=user1, status="accepted")
    ).exists()


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def create_direct_conversation(request):
    username = request.data.get("username")

    if not username:
        return Response(
            {"error": "Username-ul destinatarului este obligatoriu."},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        receiver_profile = Profile.objects.get(username=username)
    except Profile.DoesNotExist:
        return Response(
            {"error": "Utilizatorul nu există."},
            status=status.HTTP_404_NOT_FOUND
        )

    receiver = receiver_profile.user
    sender = request.user

    if receiver == sender:
        return Response(
            {"error": "Nu poți crea conversație cu tine."},
            status=status.HTTP_400_BAD_REQUEST
        )

    if not are_friends(sender, receiver):
        return Response(
            {"error": "Poți crea conversații directe doar cu utilizatori din lista de prieteni."},
            status=status.HTTP_400_BAD_REQUEST
        )

    existing_conversations = Conversation.objects.filter(
        type="direct",
        participants=sender
    ).filter(
        participants=receiver
    )

    if existing_conversations.exists():
        conversation = existing_conversations.first()
        serializer = ConversationSerializer(conversation)
        return Response({
            "message": "Conversația există deja.",
            "conversation": serializer.data
        })

    conversation = Conversation.objects.create(type="direct")
    conversation.participants.add(sender, receiver)

    serializer = ConversationSerializer(conversation)

    return Response(
        {
            "message": "Conversație creată.",
            "conversation": serializer.data
        },
        status=status.HTTP_201_CREATED
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def list_conversations(request):
    conversations = Conversation.objects.filter(
        participants=request.user
    ).order_by("-created_at")

    serializer = ConversationSerializer(conversations, many=True)
    return Response(serializer.data)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def list_messages(request, conversation_id):
    try:
        conversation = Conversation.objects.get(
            id=conversation_id,
            participants=request.user
        )
    except Conversation.DoesNotExist:
        return Response(
            {"error": "Conversația nu există."},
            status=status.HTTP_404_NOT_FOUND
        )

    messages = conversation.messages.order_by("created_at")
    serializer = MessageSerializer(messages, many=True)

    return Response(serializer.data)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def send_message(request, conversation_id):
    content = request.data.get("content", "").strip()

    if not content:
        return Response(
            {"error": "Mesajul nu poate fi gol."},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        conversation = Conversation.objects.get(
            id=conversation_id,
            participants=request.user
        )
    except Conversation.DoesNotExist:
        return Response(
            {"error": "Conversația nu există."},
            status=status.HTTP_404_NOT_FOUND
        )

    message = Message.objects.create(
        conversation=conversation,
        sender=request.user,
        content=content,
        type="text"
    )
    
    for participant in conversation.participants.exclude(id=request.user.id):
        Notification.objects.create(
			recipient=participant,
			actor=request.user,
			type="message",
			title="Mesaj nou",
			body=f"{request.user.profile.full_name}: {content[:80]}",
			related_object_id=conversation.id
		)

    serializer = MessageSerializer(message)

    return Response(
        {
            "message": "Mesaj trimis.",
            "data": serializer.data
        },
        status=status.HTTP_201_CREATED
    )

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def create_group(request):
    name = request.data.get("name", "").strip()
    member_usernames = request.data.get("members", [])

    if not name:
        return Response(
            {"error": "Numele grupului este obligatoriu."},
            status=status.HTTP_400_BAD_REQUEST
        )

    if not isinstance(member_usernames, list):
        return Response(
            {"error": "Lista de membri trebuie să fie un array."},
            status=status.HTTP_400_BAD_REQUEST
        )

    if len(member_usernames) == 0:
        return Response(
            {"error": "Selectați cel puțin un membru."},
            status=status.HTTP_400_BAD_REQUEST
        )

    members = []

    for username in member_usernames:
        try:
            profile = Profile.objects.get(username=username)
        except Profile.DoesNotExist:
            return Response(
                {"error": f"Utilizatorul {username} nu există."},
                status=status.HTTP_404_NOT_FOUND
            )

        member = profile.user

        if member == request.user:
            continue

        if not are_friends(request.user, member):
            return Response(
                {"error": f"Utilizatorul {username} nu este în lista ta de prieteni."},
                status=status.HTTP_400_BAD_REQUEST
            )

        members.append(member)

    if len(members) == 0:
        return Response(
            {"error": "Grupul trebuie să conțină cel puțin un alt membru."},
            status=status.HTTP_400_BAD_REQUEST
        )

    group = Conversation.objects.create(
        type="group",
        name=name,
        owner=request.user
    )

    group.participants.add(request.user)
    group.participants.add(*members)
    
    for member in members:
        Notification.objects.create(
			recipient=member,
			actor=request.user,
			type="group_invite",
			title="Ai fost adăugat într-un grup",
			body=f"{request.user.profile.full_name} te-a adăugat în grupul {group.name}.",
			related_object_id=group.id
		)

    serializer = ConversationSerializer(group)

    return Response(
        {
            "message": "Grup creat cu succes.",
            "group": serializer.data
        },
        status=status.HTTP_201_CREATED
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def list_groups(request):
    groups = Conversation.objects.filter(
        type="group",
        participants=request.user
    ).order_by("-created_at")

    serializer = ConversationSerializer(groups, many=True)
    return Response(serializer.data)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def add_group_member(request, group_id):
    username = request.data.get("username", "").strip()

    if not username:
        return Response(
            {"error": "Username-ul membrului este obligatoriu."},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        group = Conversation.objects.get(
            id=group_id,
            type="group",
            participants=request.user
        )
    except Conversation.DoesNotExist:
        return Response(
            {"error": "Grupul nu există sau nu ai acces la el."},
            status=status.HTTP_404_NOT_FOUND
        )

    if group.owner != request.user:
        return Response(
            {"error": "Doar proprietarul grupului poate adăuga membri."},
            status=status.HTTP_403_FORBIDDEN
        )

    try:
        profile = Profile.objects.get(username=username)
    except Profile.DoesNotExist:
        return Response(
            {"error": "Utilizatorul nu există."},
            status=status.HTTP_404_NOT_FOUND
        )

    new_member = profile.user

    if group.participants.filter(id=new_member.id).exists():
        return Response(
            {"error": "Utilizatorul este deja membru al grupului."},
            status=status.HTTP_400_BAD_REQUEST
        )

    if not are_friends(request.user, new_member):
        return Response(
            {"error": "Poți adăuga doar utilizatori din lista ta de prieteni."},
            status=status.HTTP_400_BAD_REQUEST
        )

    group.participants.add(new_member)
    
    Notification.objects.create(
		recipient=new_member,
		actor=request.user,
		type="group_invite",
		title="Ai fost adăugat într-un grup",
		body=f"{request.user.profile.full_name} te-a adăugat în grupul {group.name}.",
		related_object_id=group.id
	)

    serializer = ConversationSerializer(group)

    return Response({
        "message": "Membru adăugat în grup.",
        "group": serializer.data
    })


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def leave_group(request, group_id):
    try:
        group = Conversation.objects.get(
            id=group_id,
            type="group",
            participants=request.user
        )
    except Conversation.DoesNotExist:
        return Response(
            {"error": "Grupul nu există sau nu ești membru."},
            status=status.HTTP_404_NOT_FOUND
        )

    if group.owner == request.user:
        return Response(
            {"error": "Proprietarul nu poate părăsi grupul momentan."},
            status=status.HTTP_400_BAD_REQUEST
        )

    group.participants.remove(request.user)

    return Response({
        "message": "Ai părăsit grupul."
    })


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def send_file_message(request, conversation_id):
    uploaded_file = request.FILES.get("file")

    if not uploaded_file:
        return Response(
            {"error": "Fișierul este obligatoriu."},
            status=status.HTTP_400_BAD_REQUEST
        )

    if uploaded_file.size > settings.MAX_UPLOAD_SIZE:
        return Response(
            {"error": "Fișierul depășește dimensiunea maximă."},
            status=status.HTTP_400_BAD_REQUEST
        )

    extension = os.path.splitext(uploaded_file.name)[1].lower()

    if extension not in settings.ALLOWED_UPLOAD_EXTENSIONS:
        return Response(
            {"error": "Format de fișier neacceptat."},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        conversation = Conversation.objects.get(
            id=conversation_id,
            participants=request.user
        )
    except Conversation.DoesNotExist:
        return Response(
            {"error": "Conversația nu există."},
            status=status.HTTP_404_NOT_FOUND
        )

    message = Message.objects.create(
        conversation=conversation,
        sender=request.user,
        content=uploaded_file.name,
        type="file"
    )

    ChatFile.objects.create(
        message=message,
        original_name=uploaded_file.name,
        file=uploaded_file,
        content_type=uploaded_file.content_type,
        size=uploaded_file.size
    )
    
    for participant in conversation.participants.exclude(id=request.user.id):
        Notification.objects.create(
			recipient=participant,
			actor=request.user,
			type="file",
			title="Fișier nou",
			body=f"{request.user.profile.full_name} a trimis fișierul {uploaded_file.name}.",
			related_object_id=conversation.id
		)

    serializer = MessageSerializer(
        message,
        context={"request": request}
    )

    return Response(
        {
            "message": "Fișier trimis.",
            "data": serializer.data
        },
        status=status.HTTP_201_CREATED
    )