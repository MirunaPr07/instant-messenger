from django.urls import path

from .views import (
    create_direct_conversation,
    list_conversations,
    list_messages,
    send_message,
    create_group,
    list_groups,
    add_group_member,
    leave_group,
    send_file_message,
)

urlpatterns = [
    path("conversations/direct/", create_direct_conversation, name="create-direct-conversation"),
    path("conversations/", list_conversations, name="list-conversations"),
    path("conversations/<str:conversation_id>/messages/", list_messages, name="list-messages"),
    path("conversations/<str:conversation_id>/messages/send/", send_message, name="send-message"),
	path("groups/", create_group, name="create-group"),
	path("groups/list/", list_groups, name="list-groups"),
	path("groups/<str:group_id>/members/", add_group_member, name="add-group-member"),
    path("groups/<str:group_id>/leave/", leave_group, name="leave-group"),
	path("conversations/<str:conversation_id>/files/send/", send_file_message, name="send-file-message"),
]