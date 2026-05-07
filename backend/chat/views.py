import os

from django.conf import settings
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from firebase_app.auth_helpers import (
    generate_id,
    get_current_firebase_user,
    now_iso,
    profile_to_response,
)
from firebase_app.firebase import get_firestore_db


def get_profile_by_username(username):
    db = get_firestore_db()

    docs = (
        db.collection("profiles")
        .where("username", "==", username)
        .limit(1)
        .stream()
    )

    docs = list(docs)

    if not docs:
        return None

    return docs[0].to_dict()


def get_profile_by_user_id(user_id):
    db = get_firestore_db()
    doc = db.collection("profiles").document(user_id).get()

    if not doc.exists:
        return None

    return doc.to_dict()


def are_friends(user1_id, user2_id):
    db = get_firestore_db()

    sent = list(
        db.collection("friend_requests")
        .where("sender_id", "==", user1_id)
        .where("receiver_id", "==", user2_id)
        .where("status", "==", "accepted")
        .limit(1)
        .stream()
    )

    if sent:
        return True

    received = list(
        db.collection("friend_requests")
        .where("sender_id", "==", user2_id)
        .where("receiver_id", "==", user1_id)
        .where("status", "==", "accepted")
        .limit(1)
        .stream()
    )

    return bool(received)


def conversation_to_response(conversation):
    db = get_firestore_db()

    participants = []

    for user_id in conversation.get("participant_ids", []):
        profile = get_profile_by_user_id(user_id)

        if profile:
            participants.append(profile_to_response(profile))

    owner = None

    if conversation.get("owner_id"):
        owner_profile = get_profile_by_user_id(conversation.get("owner_id"))
        if owner_profile:
            owner = profile_to_response(owner_profile)

    messages = list(
        db.collection("messages")
        .where("conversation_id", "==", conversation["id"])
        .stream()
    )

    messages_data = [message.to_dict() for message in messages]
    messages_data.sort(key=lambda item: item.get("created_at", ""), reverse=True)

    last_message = None

    if messages_data:
        message = messages_data[0]
        last_message = {
            "id": message.get("id"),
            "content": message.get("content"),
            "sender": message.get("sender", {}).get("email", ""),
            "created_at": message.get("created_at"),
        }

    return {
        "id": conversation.get("id"),
        "type": conversation.get("type"),
        "name": conversation.get("name", ""),
        "participants": participants,
        "owner": owner,
        "created_at": conversation.get("created_at"),
        "last_message": last_message,
    }


def message_to_response(message):
    return {
        "id": message.get("id"),
        "conversation": message.get("conversation_id"),
        "sender": message.get("sender"),
        "content": message.get("content", ""),
        "type": message.get("type", "text"),
        "file": message.get("file"),
        "created_at": message.get("created_at"),
    }


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def create_direct_conversation(request):
    current_user = get_current_firebase_user(request)

    if current_user is None:
        return Response(
            {"error": "Autentificare necesară."},
            status=status.HTTP_401_UNAUTHORIZED
        )

    username = request.data.get("username", "").strip()

    if not username:
        return Response(
            {"error": "Username-ul destinatarului este obligatoriu."},
            status=status.HTTP_400_BAD_REQUEST
        )

    receiver_profile = get_profile_by_username(username)

    if receiver_profile is None:
        return Response(
            {"error": "Utilizatorul nu există."},
            status=status.HTTP_404_NOT_FOUND
        )

    sender_id = current_user["id"]
    receiver_id = receiver_profile["user_id"]

    if sender_id == receiver_id:
        return Response(
            {"error": "Nu poți crea conversație cu tine."},
            status=status.HTTP_400_BAD_REQUEST
        )

    if not are_friends(sender_id, receiver_id):
        return Response(
            {"error": "Poți crea conversații directe doar cu utilizatori din lista de prieteni."},
            status=status.HTTP_400_BAD_REQUEST
        )

    db = get_firestore_db()

    conversations = db.collection("conversations").where("type", "==", "direct").stream()

    for doc in conversations:
        conversation = doc.to_dict()
        participant_ids = set(conversation.get("participant_ids", []))

        if participant_ids == {sender_id, receiver_id}:
            return Response({
                "message": "Conversația există deja.",
                "conversation": conversation_to_response(conversation),
            })

    conversation_id = generate_id()

    conversation = {
        "id": conversation_id,
        "type": "direct",
        "name": "",
        "participant_ids": [sender_id, receiver_id],
        "owner_id": None,
        "created_at": now_iso(),
    }

    db.collection("conversations").document(conversation_id).set(conversation)

    return Response(
        {
            "message": "Conversație creată.",
            "conversation": conversation_to_response(conversation),
        },
        status=status.HTTP_201_CREATED
    )


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def list_conversations(request):
    current_user = get_current_firebase_user(request)

    if current_user is None:
        return Response(
            {"error": "Autentificare necesară."},
            status=status.HTTP_401_UNAUTHORIZED
        )

    db = get_firestore_db()

    docs = db.collection("conversations").stream()

    conversations = []

    for doc in docs:
        conversation = doc.to_dict()

        if current_user["id"] in conversation.get("participant_ids", []):
            conversations.append(conversation_to_response(conversation))

    conversations.sort(key=lambda item: item.get("created_at", ""), reverse=True)

    return Response(conversations)


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def list_messages(request, conversation_id):
    current_user = get_current_firebase_user(request)

    if current_user is None:
        return Response(
            {"error": "Autentificare necesară."},
            status=status.HTTP_401_UNAUTHORIZED
        )

    db = get_firestore_db()

    conversation_doc = db.collection("conversations").document(conversation_id).get()

    if not conversation_doc.exists:
        return Response(
            {"error": "Conversația nu există."},
            status=status.HTTP_404_NOT_FOUND
        )

    conversation = conversation_doc.to_dict()

    if current_user["id"] not in conversation.get("participant_ids", []):
        return Response(
            {"error": "Nu ai acces la această conversație."},
            status=status.HTTP_403_FORBIDDEN
        )

    docs = (
        db.collection("messages")
        .where("conversation_id", "==", conversation_id)
        .stream()
    )

    messages = [doc.to_dict() for doc in docs]
    messages.sort(key=lambda item: item.get("created_at", ""))

    return Response([message_to_response(message) for message in messages])


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def send_message(request, conversation_id):
    current_user = get_current_firebase_user(request)

    if current_user is None:
        return Response(
            {"error": "Autentificare necesară."},
            status=status.HTTP_401_UNAUTHORIZED
        )

    content = request.data.get("content", "").strip()

    if not content:
        return Response(
            {"error": "Mesajul nu poate fi gol."},
            status=status.HTTP_400_BAD_REQUEST
        )

    db = get_firestore_db()

    conversation_doc = db.collection("conversations").document(conversation_id).get()

    if not conversation_doc.exists:
        return Response(
            {"error": "Conversația nu există."},
            status=status.HTTP_404_NOT_FOUND
        )

    conversation = conversation_doc.to_dict()

    if current_user["id"] not in conversation.get("participant_ids", []):
        return Response(
            {"error": "Nu ai acces la această conversație."},
            status=status.HTTP_403_FORBIDDEN
        )

    message_id = generate_id()

    message = {
        "id": message_id,
        "conversation_id": conversation_id,
        "sender_id": current_user["id"],
        "sender": profile_to_response(current_user["profile"]),
        "content": content,
        "type": "text",
        "file": None,
        "created_at": now_iso(),
    }

    db.collection("messages").document(message_id).set(message)

    for participant_id in conversation.get("participant_ids", []):
        if participant_id == current_user["id"]:
            continue

        notification_id = generate_id()

        db.collection("notifications").document(notification_id).set({
            "id": notification_id,
            "recipient_id": participant_id,
            "actor_id": current_user["id"],
            "actor": profile_to_response(current_user["profile"]),
            "type": "message",
            "title": "Mesaj nou",
            "body": f"{current_user['profile'].get('full_name')}: {content[:80]}",
            "is_read": False,
            "related_object_id": conversation_id,
            "created_at": now_iso(),
        })

    return Response(
        {
            "message": "Mesaj trimis.",
            "data": message_to_response(message),
        },
        status=status.HTTP_201_CREATED
    )


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def create_group(request):
    current_user = get_current_firebase_user(request)

    if current_user is None:
        return Response(
            {"error": "Autentificare necesară."},
            status=status.HTTP_401_UNAUTHORIZED
        )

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

    member_ids = []
    members_profiles = []

    for username in member_usernames:
        profile = get_profile_by_username(username)

        if profile is None:
            return Response(
                {"error": f"Utilizatorul {username} nu există."},
                status=status.HTTP_404_NOT_FOUND
            )

        member_id = profile["user_id"]

        if member_id == current_user["id"]:
            continue

        if not are_friends(current_user["id"], member_id):
            return Response(
                {"error": f"Utilizatorul {username} nu este în lista ta de prieteni."},
                status=status.HTTP_400_BAD_REQUEST
            )

        member_ids.append(member_id)
        members_profiles.append(profile)

    if len(member_ids) == 0:
        return Response(
            {"error": "Grupul trebuie să conțină cel puțin un alt membru."},
            status=status.HTTP_400_BAD_REQUEST
        )

    db = get_firestore_db()

    group_id = generate_id()

    participant_ids = [current_user["id"]] + member_ids

    group = {
        "id": group_id,
        "type": "group",
        "name": name,
        "participant_ids": participant_ids,
        "owner_id": current_user["id"],
        "created_at": now_iso(),
    }

    db.collection("conversations").document(group_id).set(group)

    for profile in members_profiles:
        notification_id = generate_id()

        db.collection("notifications").document(notification_id).set({
            "id": notification_id,
            "recipient_id": profile["user_id"],
            "actor_id": current_user["id"],
            "actor": profile_to_response(current_user["profile"]),
            "type": "group_invite",
            "title": "Ai fost adăugat într-un grup",
            "body": f"{current_user['profile'].get('full_name')} te-a adăugat în grupul {name}.",
            "is_read": False,
            "related_object_id": group_id,
            "created_at": now_iso(),
        })

    return Response(
        {
            "message": "Grup creat cu succes.",
            "group": conversation_to_response(group),
        },
        status=status.HTTP_201_CREATED
    )


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def list_groups(request):
    current_user = get_current_firebase_user(request)

    if current_user is None:
        return Response(
            {"error": "Autentificare necesară."},
            status=status.HTTP_401_UNAUTHORIZED
        )

    db = get_firestore_db()

    docs = db.collection("conversations").where("type", "==", "group").stream()

    groups = []

    for doc in docs:
        group = doc.to_dict()

        if current_user["id"] in group.get("participant_ids", []):
            groups.append(conversation_to_response(group))

    groups.sort(key=lambda item: item.get("created_at", ""), reverse=True)

    return Response(groups)


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def add_group_member(request, group_id):
    current_user = get_current_firebase_user(request)

    if current_user is None:
        return Response(
            {"error": "Autentificare necesară."},
            status=status.HTTP_401_UNAUTHORIZED
        )

    username = request.data.get("username", "").strip()

    if not username:
        return Response(
            {"error": "Username-ul membrului este obligatoriu."},
            status=status.HTTP_400_BAD_REQUEST
        )

    db = get_firestore_db()

    group_ref = db.collection("conversations").document(group_id)
    group_doc = group_ref.get()

    if not group_doc.exists:
        return Response(
            {"error": "Grupul nu există."},
            status=status.HTTP_404_NOT_FOUND
        )

    group = group_doc.to_dict()

    if group.get("type") != "group":
        return Response(
            {"error": "Conversația nu este grup."},
            status=status.HTTP_400_BAD_REQUEST
        )

    if current_user["id"] not in group.get("participant_ids", []):
        return Response(
            {"error": "Nu ai acces la acest grup."},
            status=status.HTTP_403_FORBIDDEN
        )

    if group.get("owner_id") != current_user["id"]:
        return Response(
            {"error": "Doar proprietarul grupului poate adăuga membri."},
            status=status.HTTP_403_FORBIDDEN
        )

    profile = get_profile_by_username(username)

    if profile is None:
        return Response(
            {"error": "Utilizatorul nu există."},
            status=status.HTTP_404_NOT_FOUND
        )

    new_member_id = profile["user_id"]

    if new_member_id in group.get("participant_ids", []):
        return Response(
            {"error": "Utilizatorul este deja membru al grupului."},
            status=status.HTTP_400_BAD_REQUEST
        )

    if not are_friends(current_user["id"], new_member_id):
        return Response(
            {"error": "Poți adăuga doar utilizatori din lista ta de prieteni."},
            status=status.HTTP_400_BAD_REQUEST
        )

    participant_ids = group.get("participant_ids", [])
    participant_ids.append(new_member_id)

    group_ref.update({
        "participant_ids": participant_ids,
        "updated_at": now_iso(),
    })

    group["participant_ids"] = participant_ids

    notification_id = generate_id()

    db.collection("notifications").document(notification_id).set({
        "id": notification_id,
        "recipient_id": new_member_id,
        "actor_id": current_user["id"],
        "actor": profile_to_response(current_user["profile"]),
        "type": "group_invite",
        "title": "Ai fost adăugat într-un grup",
        "body": f"{current_user['profile'].get('full_name')} te-a adăugat în grupul {group.get('name')}.",
        "is_read": False,
        "related_object_id": group_id,
        "created_at": now_iso(),
    })

    return Response({
        "message": "Membru adăugat în grup.",
        "group": conversation_to_response(group),
    })


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def leave_group(request, group_id):
    current_user = get_current_firebase_user(request)

    if current_user is None:
        return Response(
            {"error": "Autentificare necesară."},
            status=status.HTTP_401_UNAUTHORIZED
        )

    db = get_firestore_db()

    group_ref = db.collection("conversations").document(group_id)
    group_doc = group_ref.get()

    if not group_doc.exists:
        return Response(
            {"error": "Grupul nu există."},
            status=status.HTTP_404_NOT_FOUND
        )

    group = group_doc.to_dict()

    if group.get("type") != "group":
        return Response(
            {"error": "Conversația nu este grup."},
            status=status.HTTP_400_BAD_REQUEST
        )

    if current_user["id"] not in group.get("participant_ids", []):
        return Response(
            {"error": "Nu ești membru al grupului."},
            status=status.HTTP_404_NOT_FOUND
        )

    if group.get("owner_id") == current_user["id"]:
        return Response(
            {"error": "Proprietarul nu poate părăsi grupul momentan."},
            status=status.HTTP_400_BAD_REQUEST
        )

    participant_ids = [
        user_id for user_id in group.get("participant_ids", [])
        if user_id != current_user["id"]
    ]

    group_ref.update({
        "participant_ids": participant_ids,
        "updated_at": now_iso(),
    })

    return Response({
        "message": "Ai părăsit grupul."
    })


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def send_file_message(request, conversation_id):
    current_user = get_current_firebase_user(request)

    if current_user is None:
        return Response(
            {"error": "Autentificare necesară."},
            status=status.HTTP_401_UNAUTHORIZED
        )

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

    db = get_firestore_db()

    conversation_doc = db.collection("conversations").document(conversation_id).get()

    if not conversation_doc.exists:
        return Response(
            {"error": "Conversația nu există."},
            status=status.HTTP_404_NOT_FOUND
        )

    conversation = conversation_doc.to_dict()

    if current_user["id"] not in conversation.get("participant_ids", []):
        return Response(
            {"error": "Nu ai acces la această conversație."},
            status=status.HTTP_403_FORBIDDEN
        )

    # Demo fără Firebase Storage: păstrăm fișierul local în Django.
    # Metadatele mesajului sunt salvate în Firestore.
    from django.core.files.storage import default_storage

    path = default_storage.save(f"chat_files/{uploaded_file.name}", uploaded_file)
    file_url = settings.MEDIA_URL + path

    message_id = generate_id()
    file_id = generate_id()

    file_data = {
        "id": file_id,
        "original_name": uploaded_file.name,
        "url": file_url,
        "content_type": uploaded_file.content_type,
        "size": uploaded_file.size,
        "uploaded_at": now_iso(),
    }

    message = {
        "id": message_id,
        "conversation_id": conversation_id,
        "sender_id": current_user["id"],
        "sender": profile_to_response(current_user["profile"]),
        "content": uploaded_file.name,
        "type": "file",
        "file": file_data,
        "created_at": now_iso(),
    }

    db.collection("messages").document(message_id).set(message)

    db.collection("files").document(file_id).set({
        **file_data,
        "message_id": message_id,
        "conversation_id": conversation_id,
        "sender_id": current_user["id"],
    })

    for participant_id in conversation.get("participant_ids", []):
        if participant_id == current_user["id"]:
            continue

        notification_id = generate_id()

        db.collection("notifications").document(notification_id).set({
            "id": notification_id,
            "recipient_id": participant_id,
            "actor_id": current_user["id"],
            "actor": profile_to_response(current_user["profile"]),
            "type": "file",
            "title": "Fișier nou",
            "body": f"{current_user['profile'].get('full_name')} a trimis fișierul {uploaded_file.name}.",
            "is_read": False,
            "related_object_id": conversation_id,
            "created_at": now_iso(),
        })

    return Response(
        {
            "message": "Fișier trimis.",
            "data": message_to_response(message),
        },
        status=status.HTTP_201_CREATED
    )