from django.urls import path

from .views import (
    register,
    login,
    me,
    profile_detail,
    search_users,
    send_friend_request,
    list_friend_requests,
    accept_friend_request,
    reject_friend_request,
    list_friends,
	user_status,
    set_available,
    set_away,
	import_institutional_emails,
)

urlpatterns = [
    path("register/", register, name="register"),
    path("login/", login, name="login"),
    path("me/", me, name="me"),
    path("profile/", profile_detail, name="profile-detail"),
    path("users/search/", search_users, name="search-users"),

	path("friends/request/", send_friend_request, name="send-friend-request"),
	path("friends/requests/", list_friend_requests, name="list-friend-requests"),
    path("friends/requests/<str:request_id>/accept/", accept_friend_request, name="accept-friend-request"),
    path("friends/requests/<str:request_id>/reject/", reject_friend_request, name="reject-friend-request"),
	path("friends/", list_friends, name="list-friends"),
	path("status/", user_status, name="user-status"),
    path("status/available/", set_available, name="set-available"),
    path("status/away/", set_away, name="set-away"),
	path("admin/import-emails/", import_institutional_emails, name="import-institutional-emails"),
]