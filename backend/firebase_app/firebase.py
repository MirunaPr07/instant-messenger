import os

import firebase_admin
from django.conf import settings
from firebase_admin import credentials, firestore


def initialize_firebase():
    if firebase_admin._apps:
        return firebase_admin.get_app()

    service_account_path = os.path.join(
        settings.BASE_DIR,
        "firebase_credentials",
        "serviceAccountKey.json",
    )

    cred = credentials.Certificate(service_account_path)

    return firebase_admin.initialize_app(cred)


def get_firestore_db():
    initialize_firebase()
    return firestore.client()