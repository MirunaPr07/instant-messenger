# Instant Messenger Academic

Aplicație web pentru comunicare instantanee între utilizatori din mediul academic: elevi, studenți și profesori.

Proiectul oferă o alternativă orientată pe educație la platformele de social media clasice, facilitând comunicarea într-un mediu controlat, bazat pe e-mailuri instituționale.

## Funcționalități principale

- Creare cont și autentificare cu e-mail instituțional
- Validare cont pe baza e-mailurilor importate prin CSV
- Profil utilizator: username, nume complet, instituție, an de studiu, rol, poză profil
- Căutare utilizatori după username, nume sau instituție
- Gestionare prieteni:
  - trimitere cerere de prietenie
  - acceptare/refuzare cerere
  - listă de prieteni
- Status utilizator:
  - available
  - away
  - last seen
- Chat direct între utilizatori
- Conversații de grup
- Trimitere mesaje text
- Trimitere fișiere în conversații
- Notificări interne pentru:
  - mesaje noi
  - cereri de prietenie
  - adăugare în grup
- Panou Admin pentru import CSV cu e-mailuri instituționale

## Tehnologii folosite

### Frontend web

- React
- Vite
- Axios
- CSS

### Backend

- Python
- Django
- Django REST Framework

### Bază de date

- Firebase Firestore

Datele principale ale aplicației sunt salvate în Firebase Firestore:

- users
- profiles
- institutions
- imported_emails
- friend_requests
- conversations
- messages
- notifications
- tokens
- files metadata

### Fișiere

Pentru demo, fișierele trimise în chat sunt salvate local de Django, iar metadatele lor sunt salvate în Firestore.

Firebase Storage nu este activat deoarece necesită planul Blaze. Arhitectura permite înlocuirea salvării locale cu Firebase Storage ulterior.

## Structura proiectului

```text
IP/
├── backend/
│   ├── accounts/
│   ├── chat/
│   ├── config/
│   ├── core/
│   ├── firebase_app/
│   ├── notifications/
│   ├── manage.py
│   └── requirements.txt
│
├── frontend-web/
│   ├── src/
│   ├── package.json
│   └── vite.config.js
│
├── mobile/
│
├── .gitignore
└── README.md