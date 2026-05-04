from django.contrib import admin

from .models import ImportedEmail, Institution, Profile, FriendRequest


admin.site.register(Institution)
admin.site.register(ImportedEmail)
admin.site.register(Profile)
admin.site.register(FriendRequest)