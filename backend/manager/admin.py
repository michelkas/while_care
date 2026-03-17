from django.contrib import admin
from .models import Staff

@admin.register(Staff)
class StaffAdmin(admin.ModelAdmin):
    model = Staff
    list_display = ('first_name', 'last_name', 'email', 'sexe', 'contact')
    exclude = ['user']
