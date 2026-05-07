import secrets
import uuid
from datetime import datetime, timezone

from django.contrib.auth.hashers import check_password, make_password

from firebase_app.firebase import get_firestore_db


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def generate_id():
    return str(uuid.uuid4())


def generate_token():
    return secrets.token_hex(20)


def profile_to_response(profile):
    return {
        "email": profile.get("email", ""),
        "username": profile.get("username", ""),
        "full_name": profile.get("full_name", ""),
        "institution": profile.get("institution_name", ""),
        "study_year": profile.get("study_year", ""),
        "role": profile.get("role", ""),
        "profile_picture": profile.get("profile_picture", ""),
        "status": profile.get("status", "available"),
        "last_seen": profile.get("last_seen"),
    }


def get_current_firebase_user(request):
    auth_header = request.headers.get("Authorization", "")

    if not auth_header.startswith("Token "):
        return None

    token = auth_header.replace("Token ", "").strip()

    db = get_firestore_db()
    token_doc = db.collection("tokens").document(token).get()

    if not token_doc.exists:
        return None

    token_data = token_doc.to_dict()
    user_id = token_data.get("user_id")

    user_doc = db.collection("users").document(user_id).get()
    profile_doc = db.collection("profiles").document(user_id).get()

    if not user_doc.exists or not profile_doc.exists:
        return None

    return {
        "id": user_id,
        "token": token,
        "user": user_doc.to_dict(),
        "profile": profile_doc.to_dict(),
    }


def create_firebase_user(email, password, username, full_name, study_year, role, imported_email):
    db = get_firestore_db()

    user_id = generate_id()
    password_hash = make_password(password)

    user_data = {
        "id": user_id,
        "email": email,
        "password_hash": password_hash,
        "role": role,
        "is_staff": False,
        "created_at": now_iso(),
    }

    profile_data = {
        "user_id": user_id,
        "email": email,
        "username": username,
        "full_name": full_name,
        "institution_id": imported_email.get("institution_id"),
        "institution_name": imported_email.get("institution_name"),
        "study_year": study_year,
        "role": role,
        "profile_picture": "",
        "status": "available",
        "last_seen": None,
        "created_at": now_iso(),
    }

    db.collection("users").document(user_id).set(user_data)
    db.collection("profiles").document(user_id).set(profile_data)

    token = generate_token()

    db.collection("tokens").document(token).set({
        "token": token,
        "user_id": user_id,
        "email": email,
        "created_at": now_iso(),
    })

    return user_id, token, profile_data


def authenticate_firebase_user(email, password):
    db = get_firestore_db()

    users = db.collection("users").where("email", "==", email).limit(1).stream()
    user_docs = list(users)

    if not user_docs:
        return None

    user_doc = user_docs[0]
    user_data = user_doc.to_dict()

    if not check_password(password, user_data.get("password_hash", "")):
        return None

    token = generate_token()

    db.collection("tokens").document(token).set({
        "token": token,
        "user_id": user_data["id"],
        "email": email,
        "created_at": now_iso(),
    })

    profile_doc = db.collection("profiles").document(user_data["id"]).get()
    profile_data = profile_doc.to_dict() if profile_doc.exists else {}

    return {
        "token": token,
        "user": user_data,
        "profile": profile_data,
    }