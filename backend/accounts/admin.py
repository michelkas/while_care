from django.contrib import admin 
from django.contrib.auth.admin import UserAdmin 
from django.contrib.auth.models import User
from django.utils.html import format_html

from .models import Profiles

class ProfilesInline(admin.StackedInline):
    model= Profiles
    can_delete = False
    verbose_name_plural = 'Profiles'
    fk_name = 'user'
    
class CustomUserAdmin(UserAdmin):
    inlines = [ProfilesInline]
    list_display = ('username', 'first_name', 'last_name', 'email', 'avatar_preview')
    
    def avatar_preview(self, obj):
        if obj.profiles.avatar:
            return format_html('<img src="{}" width="30" height="30" style="object-fit: cover; border-radius: 50%;" />', obj.profiles.avatar.url)
    avatar_preview.short_description = 'avatar' # type: ignore

admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)
admin.site.site_header = "Panneau d'Administration"
admin.site.site_title = "Portail Admin"