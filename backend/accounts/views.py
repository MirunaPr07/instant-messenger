from django.contrib.auth import authenticate
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.db.models import Q
from notifications.models import Notification
from django.utils import timezone

import csv
import io

from firebase_app.auth_helpers import (
    authenticate_firebase_user,
    create_firebase_user,
    generate_id,
    get_current_firebase_user,
    now_iso,
    profile_to_response,
)
from firebase_app.firebase import get_firestore_db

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
@authentication_classes([])
@permission_classes([AllowAny])
def register(request):
    db = get_firestore_db()

    email = request.data.get("email", "").strip().lower()
    password = request.data.get("password", "")
    username = request.data.get("username", "").strip()
    full_name = request.data.get("full_name", "").strip()
    study_year = request.data.get("study_year", "").strip()
    role = request.data.get("role", "student")

    if not email or not password or not username or not full_name:
        return Response(
            {"error": "Email, parolă, username și nume complet sunt obligatorii."},
            status=status.HTTP_400_BAD_REQUEST
        )

    if len(password) < 8:
        return Response(
            {"password": ["Parola trebuie să aibă minim 8 caractere."]},
            status=status.HTTP_400_BAD_REQUEST
        )

    if role not in ["student", "teacher"]:
        return Response(
            {"role": ["Rol invalid."]},
            status=status.HTTP_400_BAD_REQUEST
        )

    imported_email_doc = db.collection("imported_emails").document(email).get()

    if not imported_email_doc.exists:
        return Response(
            {"email": ["Email instituțional invalid."]},
            status=status.HTTP_400_BAD_REQUEST
        )

    existing_users = list(
        db.collection("users").where("email", "==", email).limit(1).stream()
    )

    if existing_users:
        return Response(
            {"email": ["Cont deja existent."]},
            status=status.HTTP_400_BAD_REQUEST
        )

    existing_usernames = list(
        db.collection("profiles").where("username", "==", username).limit(1).stream()
    )

    if existing_usernames:
        return Response(
            {"username": ["Username indisponibil."]},
            status=status.HTTP_400_BAD_REQUEST
        )

    user_id, token, profile = create_firebase_user(
        email=email,
        password=password,
        username=username,
        full_name=full_name,
        study_year=study_year,
        role=role,
        imported_email=imported_email_doc.to_dict(),
    )

    return Response(
        {
            "message": "Cont creat cu succes.",
            "token": token,
            "profile": profile_to_response(profile),
        },
        status=status.HTTP_201_CREATED
    )


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def login(request):
    email = request.data.get("email", "").strip().lower()
    password = request.data.get("password", "")

    auth_result = authenticate_firebase_user(email, password)

    if auth_result is None:
        return Response(
            {"error": "Credențiale invalide."},
            status=status.HTTP_400_BAD_REQUEST
        )

    return Response({
        "message": "Autentificare reușită.",
        "token": auth_result["token"],
        "profile": profile_to_response(auth_result["profile"]),
    })


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def me(request):
    current_user = get_current_firebase_user(request)

    if current_user is None:
        return Response(
            {"error": "Autentificare necesară."},
            status=status.HTTP_401_UNAUTHORIZED
        )

    return Response(profile_to_response(current_user["profile"]))


@api_view(["GET", "PUT"])
@authentication_classes([])
@permission_classes([AllowAny])
def profile_detail(request):
    current_user = get_current_firebase_user(request)

    if current_user is None:
        return Response(
            {"error": "Autentificare necesară."},
            status=status.HTTP_401_UNAUTHORIZED
        )

    db = get_firestore_db()
    user_id = current_user["id"]
    profile = current_user["profile"]

    if request.method == "GET":
        return Response(profile_to_response(profile))

    username = request.data.get("username", profile.get("username", "")).strip()
    full_name = request.data.get("full_name", profile.get("full_name", "")).strip()
    study_year = request.data.get("study_year", profile.get("study_year", "")).strip()
    profile_picture = request.data.get(
        "profile_picture",
        profile.get("profile_picture", "")
    ).strip()

    if username != profile.get("username"):
        existing_usernames = list(
            db.collection("profiles").where("username", "==", username).limit(1).stream()
        )

        if existing_usernames:
            return Response(
                {"username": ["Username indisponibil."]},
                status=status.HTTP_400_BAD_REQUEST
            )

    updates = {
        "username": username,
        "full_name": full_name,
        "study_year": study_year,
        "profile_picture": profile_picture,
    }

    db.collection("profiles").document(user_id).update(updates)

    profile.update(updates)

    return Response({
        "message": "Profil actualizat cu succes.",
        "profile": profile_to_response(profile),
    })
    

@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def search_users(request):
    current_user = get_current_firebase_user(request)

    if current_user is None:
        return Response(
            {"error": "Autentificare necesară."},
            status=status.HTTP_401_UNAUTHORIZED
        )

    query = request.GET.get("q", "").strip().lower()

    if not query:
        return Response([])

    db = get_firestore_db()
    profiles = db.collection("profiles").stream()

    results = []

    for profile_doc in profiles:
        profile = profile_doc.to_dict()

        if profile.get("user_id") == current_user["id"]:
            continue

        searchable_text = " ".join([
            profile.get("username", ""),
            profile.get("full_name", ""),
            profile.get("institution_name", ""),
        ]).lower()

        if query in searchable_text:
            results.append(profile_to_response(profile))

    return Response(results)


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def send_friend_request(request):
    current_user = get_current_firebase_user(request)

    if current_user is None:
        return Response(
            {"error": "Autentificare necesară."},
            status=status.HTTP_401_UNAUTHORIZED
        )

    db = get_firestore_db()

    receiver_username = request.data.get("username", "").strip()

    if not receiver_username:
        return Response(
            {"error": "Username-ul destinatarului este obligatoriu."},
            status=status.HTTP_400_BAD_REQUEST
        )

    receiver_profiles = list(
        db.collection("profiles")
        .where("username", "==", receiver_username)
        .limit(1)
        .stream()
    )

    if not receiver_profiles:
        return Response(
            {"error": "Utilizatorul nu există."},
            status=status.HTTP_404_NOT_FOUND
        )

    receiver_profile = receiver_profiles[0].to_dict()
    receiver_id = receiver_profile["user_id"]
    sender_id = current_user["id"]

    if receiver_id == sender_id:
        return Response(
            {"error": "Nu îți poți trimite cerere de prietenie ție."},
            status=status.HTTP_400_BAD_REQUEST
        )

    existing_requests = list(
        db.collection("friend_requests")
        .where("sender_id", "==", sender_id)
        .where("receiver_id", "==", receiver_id)
        .limit(1)
        .stream()
    )

    if existing_requests:
        return Response(
            {"error": "Cererea de prietenie există deja."},
            status=status.HTTP_400_BAD_REQUEST
        )

    reverse_requests = list(
        db.collection("friend_requests")
        .where("sender_id", "==", receiver_id)
        .where("receiver_id", "==", sender_id)
        .limit(1)
        .stream()
    )

    if reverse_requests:
        reverse_data = reverse_requests[0].to_dict()

        if reverse_data.get("status") == "pending":
            return Response(
                {"error": "Acest utilizator ți-a trimis deja o cerere de prietenie."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if reverse_data.get("status") == "accepted":
            return Response(
                {"error": "Sunteți deja prieteni."},
                status=status.HTTP_400_BAD_REQUEST
            )

    request_id = generate_id()

    friend_request = {
        "id": request_id,
        "sender_id": sender_id,
        "receiver_id": receiver_id,
        "sender": profile_to_response(current_user["profile"]),
        "receiver": profile_to_response(receiver_profile),
        "status": "pending",
        "created_at": now_iso(),
    }

    db.collection("friend_requests").document(request_id).set(friend_request)

    db.collection("notifications").document(generate_id()).set({
        "id": generate_id(),
        "recipient_id": receiver_id,
        "actor_id": sender_id,
        "actor": profile_to_response(current_user["profile"]),
        "type": "friend_request",
        "title": "Cerere de prietenie nouă",
        "body": f"{current_user['profile'].get('full_name')} ți-a trimis o cerere de prietenie.",
        "is_read": False,
        "related_object_id": request_id,
        "created_at": now_iso(),
    })

    return Response(
        {
            "message": "Cerere de prietenie trimisă.",
            "friend_request": friend_request,
        },
        status=status.HTTP_201_CREATED
    )


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def list_friend_requests(request):
    current_user = get_current_firebase_user(request)

    if current_user is None:
        return Response(
            {"error": "Autentificare necesară."},
            status=status.HTTP_401_UNAUTHORIZED
        )

    db = get_firestore_db()

    docs = (
        db.collection("friend_requests")
        .where("receiver_id", "==", current_user["id"])
        .where("status", "==", "pending")
        .stream()
    )

    requests = [doc.to_dict() for doc in docs]

    requests.sort(key=lambda item: item.get("created_at", ""), reverse=True)

    return Response(requests)


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def accept_friend_request(request, request_id):
    current_user = get_current_firebase_user(request)

    if current_user is None:
        return Response(
            {"error": "Autentificare necesară."},
            status=status.HTTP_401_UNAUTHORIZED
        )

    db = get_firestore_db()

    doc_ref = db.collection("friend_requests").document(str(request_id))
    doc = doc_ref.get()

    if not doc.exists:
        return Response(
            {"error": "Cererea de prietenie nu există."},
            status=status.HTTP_404_NOT_FOUND
        )

    friend_request = doc.to_dict()

    if friend_request.get("receiver_id") != current_user["id"]:
        return Response(
            {"error": "Nu ai acces la această cerere."},
            status=status.HTTP_403_FORBIDDEN
        )

    if friend_request.get("status") != "pending":
        return Response(
            {"error": "Cererea nu mai este pending."},
            status=status.HTTP_400_BAD_REQUEST
        )

    doc_ref.update({
        "status": "accepted",
        "updated_at": now_iso(),
    })

    friend_request["status"] = "accepted"
    friend_request["updated_at"] = now_iso()

    return Response({
        "message": "Cerere de prietenie acceptată.",
        "friend_request": friend_request,
    })


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def reject_friend_request(request, request_id):
    current_user = get_current_firebase_user(request)

    if current_user is None:
        return Response(
            {"error": "Autentificare necesară."},
            status=status.HTTP_401_UNAUTHORIZED
        )

    db = get_firestore_db()

    doc_ref = db.collection("friend_requests").document(str(request_id))
    doc = doc_ref.get()

    if not doc.exists:
        return Response(
            {"error": "Cererea de prietenie nu există."},
            status=status.HTTP_404_NOT_FOUND
        )

    friend_request = doc.to_dict()

    if friend_request.get("receiver_id") != current_user["id"]:
        return Response(
            {"error": "Nu ai acces la această cerere."},
            status=status.HTTP_403_FORBIDDEN
        )

    if friend_request.get("status") != "pending":
        return Response(
            {"error": "Cererea nu mai este pending."},
            status=status.HTTP_400_BAD_REQUEST
        )

    doc_ref.update({
        "status": "rejected",
        "updated_at": now_iso(),
    })

    friend_request["status"] = "rejected"
    friend_request["updated_at"] = now_iso()

    return Response({
        "message": "Cerere de prietenie refuzată.",
        "friend_request": friend_request,
    })


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def list_friends(request):
    current_user = get_current_firebase_user(request)

    if current_user is None:
        return Response(
            {"error": "Autentificare necesară."},
            status=status.HTTP_401_UNAUTHORIZED
        )

    db = get_firestore_db()
    user_id = current_user["id"]

    sent = (
        db.collection("friend_requests")
        .where("sender_id", "==", user_id)
        .where("status", "==", "accepted")
        .stream()
    )

    received = (
        db.collection("friend_requests")
        .where("receiver_id", "==", user_id)
        .where("status", "==", "accepted")
        .stream()
    )

    friend_ids = set()

    for doc in sent:
        data = doc.to_dict()
        friend_ids.add(data["receiver_id"])

    for doc in received:
        data = doc.to_dict()
        friend_ids.add(data["sender_id"])

    friends = []

    for friend_id in friend_ids:
        profile_doc = db.collection("profiles").document(friend_id).get()

        if profile_doc.exists:
            friends.append(profile_to_response(profile_doc.to_dict()))

    return Response(friends)


@api_view(["GET", "PUT"])
@authentication_classes([])
@permission_classes([AllowAny])
def user_status(request):
    current_user = get_current_firebase_user(request)

    if current_user is None:
        return Response(
            {"error": "Autentificare necesară."},
            status=status.HTTP_401_UNAUTHORIZED
        )

    profile = current_user["profile"]

    if request.method == "GET":
        return Response({
            "status": profile.get("status", "available"),
            "last_seen": profile.get("last_seen"),
        })

    new_status = request.data.get("status", "")

    if new_status not in ["available", "away"]:
        return Response(
            {"status": ["Status invalid. Valorile permise sunt: available, away."]},
            status=status.HTTP_400_BAD_REQUEST
        )

    updates = {
        "status": new_status,
    }

    if new_status == "away":
        updates["last_seen"] = now_iso()

    db = get_firestore_db()
    db.collection("profiles").document(current_user["id"]).update(updates)

    profile.update(updates)

    return Response({
        "message": "Status actualizat cu succes.",
        "status": {
            "status": profile.get("status"),
            "last_seen": profile.get("last_seen"),
        }
    })


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def set_available(request):
    current_user = get_current_firebase_user(request)

    if current_user is None:
        return Response(
            {"error": "Autentificare necesară."},
            status=status.HTTP_401_UNAUTHORIZED
        )

    db = get_firestore_db()

    db.collection("profiles").document(current_user["id"]).update({
        "status": "available",
    })

    return Response({
        "message": "Status setat la available.",
        "status": "available",
        "last_seen": current_user["profile"].get("last_seen"),
    })


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def set_away(request):
    current_user = get_current_firebase_user(request)

    if current_user is None:
        return Response(
            {"error": "Autentificare necesară."},
            status=status.HTTP_401_UNAUTHORIZED
        )

    last_seen = now_iso()

    db = get_firestore_db()

    db.collection("profiles").document(current_user["id"]).update({
        "status": "away",
        "last_seen": last_seen,
    })

    return Response({
        "message": "Status setat la away.",
        "status": "away",
        "last_seen": last_seen,
    })

@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def import_institutional_emails(request):
    current_user = get_current_firebase_user(request)

    if current_user is None:
        return Response(
            {"error": "Autentificare necesară."},
            status=status.HTTP_401_UNAUTHORIZED
        )

    user_data = current_user.get("user", {})
    profile_data = current_user.get("profile", {})

    is_admin = (
        user_data.get("is_staff") is True
        or user_data.get("role") == "admin"
        or profile_data.get("role") == "admin"
    )

    if not is_admin:
        return Response(
            {"error": "Nu ai permisiunea de a importa e-mailuri."},
            status=status.HTTP_403_FORBIDDEN
        )

    csv_file = request.FILES.get("file")

    if not csv_file:
        return Response(
            {"error": "Fișierul CSV este obligatoriu."},
            status=status.HTTP_400_BAD_REQUEST
        )

    if not csv_file.name.endswith(".csv"):
        return Response(
            {"error": "Fișierul trebuie să fie de tip CSV."},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        decoded_file = csv_file.read().decode("utf-8")
    except UnicodeDecodeError:
        return Response(
            {"error": "Fișierul CSV trebuie să fie encoded UTF-8."},
            status=status.HTTP_400_BAD_REQUEST
        )

    io_string = io.StringIO(decoded_file)
    reader = csv.DictReader(io_string)

    required_columns = {"email", "institution_name", "email_domain"}

    if not required_columns.issubset(reader.fieldnames or []):
        return Response(
            {
                "error": "CSV invalid. Coloanele necesare sunt: email, institution_name, email_domain."
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    db = get_firestore_db()

    imported_count = 0
    skipped_count = 0
    errors = []

    for index, row in enumerate(reader, start=2):
        email = row.get("email", "").strip().lower()
        institution_name = row.get("institution_name", "").strip()
        email_domain = row.get("email_domain", "").strip().lower()

        if not email or not institution_name or not email_domain:
            skipped_count += 1
            errors.append(f"Rândul {index}: date incomplete.")
            continue

        if "@" not in email:
            skipped_count += 1
            errors.append(f"Rândul {index}: e-mail invalid.")
            continue

        if not email.endswith(f"@{email_domain}"):
            skipped_count += 1
            errors.append(
                f"Rândul {index}: emailul nu aparține domeniului {email_domain}."
            )
            continue

        institution_id = email_domain

        db.collection("institutions").document(institution_id).set({
            "name": institution_name,
            "email_domain": email_domain,
        }, merge=True)

        imported_email_ref = db.collection("imported_emails").document(email)
        imported_email_doc = imported_email_ref.get()

        if imported_email_doc.exists:
            skipped_count += 1
            continue

        imported_email_ref.set({
            "email": email,
            "institution_id": institution_id,
            "institution_name": institution_name,
            "email_domain": email_domain,
            "created_at": now_iso(),
            "created_by": current_user["id"],
        })

        imported_count += 1

    return Response({
        "message": "Import CSV finalizat.",
        "imported_count": imported_count,
        "skipped_count": skipped_count,
        "errors": errors,
    })